using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using APIShared;
using APIShared.Economy;
using APIShared.Goods;
using APIShared.Savegames;
using APIShared.Simulation;
using APIShared.WorldMutations;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineArmorerUI
{
    // The same protocol consumed by the existing 13D9DC emitter.
#if !BYZ_PROTECTED_CARRIER_BINDING
    internal enum MediumDeliveryOutcome : ulong { Native = 0, VirtualCommitted = 1, Retry = 2 }
#endif

    internal static partial class MediumSharedBoot
    {
        // Separate startup composition called on initialized Unity outside the engine monitor.
        // The host reserves the Medium worker path and leaves Armory capacity to NativeStorage.
        // The ordinary satellite and Start do not call this entry.
        internal static MediumSharedStore.Retirement RegisterProtectedRetirement(ModApiClient client,
            MediumSharedStore.IRetirementHost host)
        {
            if (client == null) throw new ArgumentNullException(nameof(client));
            if (!StringComparer.Ordinal.Equals(client.OwnerGuid, MediumArchive.OwnerGuid))
                throw new ArgumentException("The exact Medium mod client is required.", nameof(client));
            // Verify all available read-only prerequisites before creating any
            // process-lived callbacks, consumer records or enrollment.
            if (!client.TryGetMissionLifecycle(out IMissionLifecycleCapability missions, out var diagnostic))
                throw new InvalidOperationException("Medium protected archive lifecycle unavailable: " + diagnostic);
            if (!TryCheckProtectedStartup(client.State, VersionedSaveData.IsAtomicWriteAvailable,
                missions.Current != null || WorldMutationEvents.TryGetCurrentWorld(out _, out _),
                WorldMutationEvents.AvailableSources, out string preflightReason))
                throw new InvalidOperationException("Medium protected startup refused. " + preflightReason);

            var store = new MediumSharedStore.Retirement(host);
            store.RequireStartupOwnership();
            try
            {
                if (!store.TryRegisterLifetime(missions, out diagnostic))
                    throw new InvalidOperationException("Medium protected archive lifecycle unavailable: " + diagnostic);
                if (!store.TryRegisterActorRemovals(out string removalReason))
                    throw new InvalidOperationException("Medium protected actor removal unavailable: " + removalReason);

                // Preserve the version-2 cohort floor and identities. Raising the enrolled floor
                // would change the shared archive marker. Only retired captures choose 3/3.
                var registration = new VersionedSaveDataRegistration(MediumArchive.OwnerGuid, MediumArchive.RecordId,
                    MediumSharedStore.Retirement.RecordVersion, MediumArchive.RecordVersion,
                    new[] { MediumArchive.SharedEntry, MediumArchive.LegacyEntry, MediumArchive.Marker, MediumSharedStore.Retirement.Entry },
                    store.Capture, store.Loaded)
                {
                    Prepared = store.Prepared, LegacyReader = MediumSharedStore.ReadLegacy,
                    Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true
                };
                if (!VersionedSaveData.TryRegister(registration, out var handle, out string reason))
                    throw new InvalidOperationException("Medium retirement record refused. " + reason);
                var options = new CriticalSaveOptions(MediumArchive.Marker, MediumArchive.RecordVersion, store.PrepareSave, store.ReleaseSave)
                    { RequiresNativeStorage = true };
                if (!client.CriticalSaves.TryEnroll(handle, options, out var participant, out reason))
                    throw new InvalidOperationException("Medium retirement enrollment refused. " + reason);
                if (!client.NativeStorage.TryRegisterRetirement(GoodId, out var retirement, out reason))
                    throw new InvalidOperationException("Medium saved-good retirement refused. " + reason);
                store.Bind(participant, retirement);
                if (!client.NativeStorage.TryRegisterPrivateArmoryCapacity(retirement, participant, out var capacity, out reason))
                    throw new InvalidOperationException("Medium private Armory election refused. " + reason);
                store.PublishCapacityBinding(capacity);
                return store;
            }
            catch
            {
                // Already accepted registry callbacks are process-lived. Leave them
                // passive and unable to write fresh records after any partial startup.
                store.Dispose();
                throw;
            }
        }

        internal static bool TryCheckProtectedStartup(NativeApiState providerState, bool atomicWriter,
            bool activeWorld, WorldMutationSource removalSources, out string reason)
        {
            if (providerState != NativeApiState.Ready || !atomicWriter)
            { reason = "A ready provider with the protected map and savegame writer is required."; return false; }
            if (activeWorld)
            { reason = "Register the protected route before the first native world."; return false; }
            if (!MediumSharedStore.Retirement.SupportsActorRemoval(removalSources))
            { reason = "Both terminal actor-removal sources are required."; return false; }
            if (!PreservesNewerReaderEnvelope())
            { reason = "The standalone Medium reader must preserve a newer archive without interpreting its shadow."; return false; }
            reason = string.Empty;
            return true;
        }

        private static bool PreservesNewerReaderEnvelope()
        {
            // APSV v1, record/reader 3/3, a valid empty MED2 schema-2 shadow.
            // Exercise the linked main assembly's actual standalone load branch on
            // detached scratch state. Neither this envelope nor its stock is stored.
            byte[] probe = Convert.FromBase64String("QVBTVgEAAQAgAAAAAwAAAAMAAAABAAAAGwAAALLwiyQEAG1lZDIRAAAATUVEMgIAAAABAAAAAAAAAAA=");
            var scratch = new MediumState();
            scratch.Set(new RackSpace(1, new ArmorerIdentity(1, 1), 0), 1);
            var outcome = MediumPrivateLoad.Load(scratch, probe, false, false, false);
            return outcome.RequiredReader == MediumSharedStore.Retirement.RecordVersion &&
                outcome.Decision.Owner == MediumStockOwner.Passive && outcome.KeptRecord != null &&
                !ReferenceEquals(probe, outcome.KeptRecord) &&
                new ReadOnlySpan<byte>(probe).SequenceEqual(outcome.KeptRecord) &&
                scratch.Racks.Count == 0 && scratch.Batches.Count == 0;
        }
    }

    internal sealed partial class MediumSharedStore
    {
        internal interface IRetirementHost
        {
            // Under Gate, the host confirms the exclusive Medium worker path and that
            // all Armory admission and room queries are delegated to NativeStorage.
            object Gate { get; }
            bool OwnsMediumWorkerAndUsesFrameworkArmoryCapacity { get; }
            // Resolve the live Armory through the owning engine, without pruning
            // or changing either native state or the selected Medium state.
            bool TryReadArmory(int slot, out RackSpace rack);
            // Validated immediate read of the exact native slot, by the sole worker
            // owner under Gate. Report current-slot ownership additionally at the aperture.
            bool TryReadCarrier(int slot, bool requireCurrentWorker, out CarrierObservation carrier);
            // A read-only engine-gated check that no native Medium worker frame is active.
            bool CanCheckpoint();
        }

        // Copied fields of the audited native worker. No pointer survives even one callback.
        internal readonly struct CarrierObservation
        {
            internal readonly int Slot, Destination;
            internal readonly uint Global, DestinationGlobal;
            internal readonly ushort Owner, State, Carried;
            internal readonly bool AliveArmorer;
            internal CarrierObservation(int slot, uint global, ushort owner, ushort state, ushort carried,
                int destination, uint destinationGlobal, bool aliveArmorer)
            {
                Slot = slot; Global = global; Owner = owner; State = state; Carried = carried;
                Destination = destination; DestinationGlobal = destinationGlobal; AliveArmorer = aliveArmorer;
            }

            // The worker owner validates the exact DLL, GameUnit layout and slot
            // address first. The two destination fields still lack SDK symbols.
            internal static unsafe CarrierObservation ReadVerifiedSlot(int slot, GameUnit* unit) =>
                new CarrierObservation(slot, unit->r_GlobalId, unit->r_ControllableForPlayerId, unit->r_AIState,
                    unit->r_CarryGoodAmount, *(ushort*)((byte*)unit + 0x332), *(uint*)((byte*)unit + 0x9C),
                    unit->r_AliveState == AliveState.IsAlive && unit->r_UnitChimp == eChimps.CHIMP_TYPE_ARMOURER);
        }

        internal readonly struct CarrierRetry
        {
            internal readonly int Slot, Carried;
            internal readonly ArmorerIdentity Worker;
            // Canonical retry starts another destination search without consuming carry.
            internal const ushort SearchState = 7;
            internal const short ClearPathTimer = 0; // GameUnit+0x2C4 in the audited image.
            internal CarrierRetry(int slot, ArmorerIdentity worker, int carried)
            { Slot = slot; Worker = worker; Carried = carried; }
        }

        // Native is deliberately explicit. An absent or unclassified frame must
        // not fall into the native Heavy producer.
        internal enum CarrierApertureClaim { Unclassified, Native, Protected }

        internal readonly struct CarrierApertureDecision
        {
            private readonly MediumDeliveryOutcome branch;
            private readonly bool chosen;
            internal readonly CarrierRetry? Retry;
            internal readonly Exception Error;
            internal MediumDeliveryOutcome Branch => chosen ? branch : MediumDeliveryOutcome.Retry;
            internal CarrierApertureDecision(MediumDeliveryOutcome branch, CarrierRetry? retry = null, Exception error = null)
            { this.branch = branch; chosen = true; Retry = retry; Error = error; }
        }

        // The existing native worker owner supplies the claim for this original
        // and its exact carrier frame. Return values authorize a continuation
        // only. Logging and any retry-field writes belong to the original owner.
        internal static CarrierApertureDecision DecideCarrierAperture(CarrierApertureClaim claim,
            Retirement owner, Retirement.CarrierFrame frame)
        {
            if (claim == CarrierApertureClaim.Native && frame == null)
                return new CarrierApertureDecision(MediumDeliveryOutcome.Native);
            if (claim != CarrierApertureClaim.Protected || owner == null || frame == null ||
                frame.DeliveryAttempted || frame.CompletionAttempted)
                return new CarrierApertureDecision(MediumDeliveryOutcome.Retry);

            try
            {
                if (owner.TryCommitCarrierDelivery(frame, out _))
                    return new CarrierApertureDecision(MediumDeliveryOutcome.VirtualCommitted);
                if (owner.TryPrepareCarrierRetry(frame, out var retry, out _))
                    return new CarrierApertureDecision(MediumDeliveryOutcome.Retry, retry);
                return new CarrierApertureDecision(MediumDeliveryOutcome.Retry);
            }
            catch (Exception error)
            {
                return new CarrierApertureDecision(MediumDeliveryOutcome.Retry, error: error);
            }
        }

        // This owner is separate from shared-active stock. The provider token is the only
        // selected state pointer. A future worker/UI caller resolves it for each operation
        // under the actual engine monitor and never caches the returned reference.
        internal sealed class Retirement : IDisposable, IWorldMutationObserver, IWorldMutationInvocation
        {
            internal const int RecordVersion = 3;
            internal const string Entry = "retired-private-med2";
            private const int FingerprintBytes = 32;
            private const int MaxEntryBytes = 1024 * 1024;
            private readonly IRetirementHost host;
            private readonly object gate;
            private CriticalSaveParticipant participant;
            private NativeStorageArmoryCapacity capacity;
            private NativeStorageArmoryWorld<MediumState> staged;
            private FrozenRecord capture;
            private const WorldMutationSource RemovalSources =
                WorldMutationSource.UnitRemoval | WorldMutationSource.BuildingRemoval;
            internal delegate bool ReadRemovalWorld(out long sessionId, out long generation);
            private readonly ReadRemovalWorld readRemovalWorld;
            private RemovalInbox pendingRemovals;
            private CarrierFrame activeCarrier;
            private int activeRemovalInvocations;
            private long session;
            private bool loaded, selected, disposed, drainingRemovals;
            private string refusal;

            private sealed class FrozenRecord
            {
                internal readonly NativeStorageArmoryWorld<MediumState> Token;
                internal readonly MediumState State;
                internal readonly byte[] Record;
                internal FrozenRecord(NativeStorageArmoryWorld<MediumState> token, MediumState state, byte[] record)
                { Token = token; State = state; Record = record; }
            }

            // Only the single owner may use this under the engine gate during one
            // native worker original. Retain no native view. The expected reference
            // changes only when the matching actor and rack update commits.
            internal sealed class CarrierFrame
            {
                internal readonly long Session, WorldGeneration;
                internal readonly NativeStorageArmoryWorld<MediumState> Token;
                internal readonly int Slot, InitialCarry;
                internal readonly ArmorerIdentity Worker;
                internal MediumState Expected;
                internal bool DeliveryAttempted, DeliveryCommitted, CompletionAttempted;

                internal CarrierFrame(long session, long generation, NativeStorageArmoryWorld<MediumState> token,
                    MediumState expected, CarrierObservation worker)
                {
                    Session = session; WorldGeneration = generation; Token = token;
                    Expected = expected; Slot = worker.Slot; InitialCarry = worker.Carried;
                    Worker = new ArmorerIdentity(worker.Global, (byte)worker.Owner);
                }

                internal bool MatchesWorker(CarrierObservation observed) => observed.AliveArmorer &&
                    observed.Slot == Slot && observed.Global == Worker.Global && observed.Owner == Worker.Owner;
            }

            private readonly struct ActorRemoval
            {
                internal readonly long WorldGeneration;
                internal readonly bool Worker;
                internal readonly int Slot;
                internal readonly ArmorerIdentity Identity;
                internal ActorRemoval(long worldGeneration, bool worker, int slot, ArmorerIdentity identity)
                { WorldGeneration = worldGeneration; Worker = worker; Slot = slot; Identity = identity; }
            }

            private sealed class RemovalInbox
            {
                internal readonly Dictionary<long, List<ActorRemoval>> AwaitingBatch = new Dictionary<long, List<ActorRemoval>>();
                internal readonly Queue<ActorRemoval> Ready = new Queue<ActorRemoval>();
            }

            internal Retirement(IRetirementHost host, ReadRemovalWorld readRemovalWorld = null)
            {
                this.host = host ?? throw new ArgumentNullException(nameof(host));
                gate = host.Gate ?? throw new ArgumentException("The engine monitor is required.", nameof(host));
                this.readRemovalWorld = readRemovalWorld ?? WorldMutationEvents.TryGetCurrentWorld;
            }

            private bool HasExclusiveOwnership =>
                Monitor.IsEntered(gate) && !disposed && host.OwnsMediumWorkerAndUsesFrameworkArmoryCapacity;

            internal void RequireStartupOwnership()
            {
                if (Monitor.IsEntered(gate))
                    throw new InvalidOperationException("Medium Armory election requires startup outside the engine monitor.");
                lock (gate)
                    if (!HasExclusiveOwnership)
                        throw new InvalidOperationException("The exclusive Medium worker and framework Armory capacity are required.");
            }

            // Process-lived callbacks remain passive until the exact archive loads.
            // Register before requesting permanent Armory election.
            internal bool TryRegisterLifetime(IMissionLifecycleCapability missions, out NativeCapabilityDiagnostic diagnostic) =>
                missions.TryRegisterObserver("medium-protected-armory", OnStarted, OnEnded, OnInitializing, out diagnostic);

            internal static bool SupportsActorRemoval(WorldMutationSource available) =>
                (available & RemovalSources) == RemovalSources;

            internal bool TryRegisterActorRemovals(out string reason)
            {
                if (!SupportsActorRemoval(WorldMutationEvents.AvailableSources))
                { reason = "Both terminal removal sources are required."; return false; }
                if (!WorldMutationEvents.TryRegister(MediumArchive.OwnerGuid, "medium-protected-removal", this,
                    out reason, sources: RemovalSources, enabled: ObservesActorRemovals)) return false;
                return SimulationTickEvents.TryRegister(MediumArchive.OwnerGuid, "medium-protected-removal",
                    ReconcileActorRemovals, out reason);
            }

            private bool ObservesActorRemovals() => Volatile.Read(ref selected);

            private bool HasUncommittedRemovals => activeRemovalInvocations != 0 || pendingRemovals != null;
            private bool HasUncommittedWork => HasUncommittedRemovals || activeCarrier != null;

            IWorldMutationInvocation IWorldMutationObserver.TryBegin(WorldMutationContext context)
            {
                if (!ObservesActorRemovals() || !Monitor.IsEntered(gate) || session != context.SessionId ||
                    context.WorldGeneration <= 0 || context.ObjectId <= 0 ||
                    (context.Source != WorldMutationSource.UnitRemoval && context.Source != WorldMutationSource.BuildingRemoval))
                    return null;
                // Complete is paired even if the original fails or this world ends. Keep
                // checkpoint admission closed until the observer has accounted for the call.
                activeRemovalInvocations++;
                // The broker's completion carries the per-invocation identity, so the receipt
                // itself has no instance-specific mutable state to allocate or retain.
                return this;
            }

            void IWorldMutationInvocation.Complete(WorldMutationCompletion completion)
            {
                if (!Monitor.IsEntered(gate) || activeRemovalInvocations == 0) return;
                activeRemovalInvocations--;
                var context = completion.Context;
                if (!ObservesActorRemovals() || context.SessionId != session ||
                    !completion.OriginalInvoked || !completion.OriginalReturned ||
                    !completion.TryGetRemovedActor(out var actor) || actor.ObjectId != context.ObjectId ||
                    actor.Owner < 1 || actor.Owner > 8) return;
                bool worker = context.Source == WorldMutationSource.UnitRemoval;
                if (worker ? actor.NativeType != (int)eChimps.CHIMP_TYPE_ARMOURER
                    : context.Source != WorldMutationSource.BuildingRemoval ||
                      actor.NativeType != (int)eStructs.STRUCT_ARMOURERS_WORKSHOP) return;

                var inbox = pendingRemovals;
                if (inbox == null)
                {
                    inbox = new RemovalInbox();
                    Volatile.Write(ref pendingRemovals, inbox);
                }
                if (!inbox.AwaitingBatch.TryGetValue(context.BatchId, out var receipts))
                {
                    receipts = new List<ActorRemoval>();
                    inbox.AwaitingBatch.Add(context.BatchId, receipts);
                }
                receipts.Add(new ActorRemoval(context.WorldGeneration, worker, actor.ObjectId,
                    new ArmorerIdentity(actor.GlobalId, (byte)actor.Owner)));
            }

            void IWorldMutationObserver.OnBatchCompleted(WorldMutationBatchCompletion batch)
            {
                if (!Monitor.IsEntered(gate)) return;
                var inbox = pendingRemovals;
                if (inbox == null || !inbox.AwaitingBatch.TryGetValue(batch.BatchId, out var receipts)) return;
                inbox.AwaitingBatch.Remove(batch.BatchId);
                if (batch.IsCurrentWorld && batch.SessionId == session)
                    foreach (var receipt in receipts)
                        if (receipt.WorldGeneration == batch.WorldGeneration) inbox.Ready.Enqueue(receipt);
                ForgetEmptyRemovalInbox(inbox);
            }

            // The tick publisher is already inside the engine boundary in admitted gameplay.
            // An outer removal batch may still be inside the worker's native frame, so both
            // batch callbacks only move copied evidence and all transitions happen here.
            internal void ReconcileActorRemovals(int mapTick)
            {
                var inbox = Volatile.Read(ref pendingRemovals);
                if (inbox == null || !Monitor.IsEntered(gate) || !HasExclusiveOwnership ||
                    drainingRemovals || activeRemovalInvocations != 0 || activeCarrier != null ||
                    capture != null || !host.CanCheckpoint()) return;
                drainingRemovals = true;
                try
                {
                    while (ReferenceEquals(inbox, pendingRemovals) && inbox.Ready.Count != 0)
                    {
                        if (!readRemovalWorld(out long currentSession, out long generation) ||
                            currentSession != session || !ReferenceEquals(inbox, pendingRemovals)) return;
                        var receipt = inbox.Ready.Peek();
                        if (receipt.WorldGeneration == generation)
                        {
                            bool committed = receipt.Worker
                                ? TryDetachDeletedWorker(currentSession, receipt.Slot, receipt.Identity, out _)
                                : TryDetachDeletedWorkshop(currentSession, receipt.Slot, receipt.Identity, out _);
                            if (!committed || !ReferenceEquals(inbox, pendingRemovals)) return;
                        }
                        inbox.Ready.Dequeue();
                    }
                    ForgetEmptyRemovalInbox(inbox);
                }
                finally { drainingRemovals = false; }
            }

            private void ForgetEmptyRemovalInbox(RemovalInbox inbox)
            {
                if (ReferenceEquals(inbox, pendingRemovals) && inbox.AwaitingBatch.Count == 0 && inbox.Ready.Count == 0)
                    Volatile.Write(ref pendingRemovals, null);
            }

            private void OnStarted(MissionLifecycleNotification notice)
            {
                if (notice?.Context == null || notice.Kind != MissionLifecycleKind.Start ||
                    notice.Phase != MissionInitializationPhase.ManagedReady || !notice.HasStarted || notice.IsReplay) return;
                lock (gate)
                {
                    if (selected || !loaded || session != notice.Context.SessionId) return;
                    TryPublish(out _, out refusal);
                }
            }

            private void OnEnded(MissionLifecycleNotification notice)
            {
                if (notice?.Context != null && notice.Kind == MissionLifecycleKind.End)
                    EndWorld(notice.Context.SessionId);
            }

            private void OnInitializing(MissionLifecycleNotification notice)
            {
                if (notice?.Context == null || !notice.IsBeforeInitialization) return;
                lock (gate)
                    if (session > 0 && session < notice.Context.SessionId) Reset();
            }

            internal void Bind(CriticalSaveParticipant enrollment, NativeStorageRetirement declaration)
            {
                lock (gate)
                {
                    if (!HasExclusiveOwnership || participant != null || enrollment == null || !enrollment.RequiresNativeStorage ||
                        declaration == null || !StringComparer.Ordinal.Equals(enrollment.OwnerGuid, MediumArchive.OwnerGuid) ||
                        !StringComparer.Ordinal.Equals(enrollment.SaveDataIdentifier, MediumArchive.RecordId) ||
                        !StringComparer.Ordinal.Equals(declaration.OwnerGuid, MediumArchive.OwnerGuid) ||
                        !StringComparer.Ordinal.Equals(declaration.GoodId, MediumSharedBoot.GoodId))
                        throw new InvalidOperationException("The exact Medium owner and joined NativeStorage declaration are required.");
                    participant = enrollment;
                }
            }

            // The process election cannot be rolled back. Publish its handle with
            // one assignment after all host checks and fallible preparation.
            internal void PublishCapacityBinding(NativeStorageArmoryCapacity elected) =>
                Volatile.Write(ref capacity, elected);

            internal void Prepared(VersionedSaveLoad load)
            {
                lock (gate)
                {
                    if (IsEarlierDelivery(load)) return;
                    Reset();
                    var elected = Volatile.Read(ref capacity);
                    if (!HasExclusiveOwnership || participant == null || elected == null)
                    { refusal = "Medium retirement ownership is unavailable."; return; }
                    if (load.MissionSessionId <= 0 || load.Status != VersionedSaveLoadStatus.Restored ||
                        load.RecordVersion != RecordVersion || load.MinimumReaderVersion != RecordVersion ||
                        load.KeptEntryCount != 0 || load.Entries.Count != 2 || !load.Entries.ContainsKey(MediumArchive.Marker) ||
                        !load.Entries.TryGetValue(Entry, out byte[] payload) || payload.Length <= FingerprintBytes || payload.Length > MaxEntryBytes)
                    { refusal = "A complete protected 3/3 Medium retirement record is required."; return; }

                    var fingerprint = new byte[FingerprintBytes];
                    Buffer.BlockCopy(payload, 0, fingerprint, 0, FingerprintBytes);
                    var medium = new byte[payload.Length - FingerprintBytes];
                    Buffer.BlockCopy(payload, FingerprintBytes, medium, 0, medium.Length);
                    if (MediumState.Peek(medium) != MediumState.RecordKind.Legacy)
                    { refusal = "The retired record must contain private MED2 stock and batches."; return; }
                    var detached = new MediumState();
                    try { detached.Load(medium); }
                    catch (InvalidDataException ex) { refusal = ex.Message; return; }
                    catch (EndOfStreamException ex) { refusal = ex.Message; return; }

                    var claims = new NativeStorageArmoryClaim[detached.Racks.Count];
                    int index = 0;
                    foreach (var rack in detached.Racks.Values)
                        claims[index++] = new NativeStorageArmoryClaim(rack.Slot, rack.Identity.Global, rack.Identity.Owner, rack.Count);

                    if (!elected.TryPrepareArchive(load, fingerprint, detached, claims, out staged, out refusal))
                        return;
                    session = load.MissionSessionId;
                }
            }

            internal void Loaded(VersionedSaveLoad load)
            {
                lock (gate)
                {
                    if (load.Status != VersionedSaveLoadStatus.Restored) return;
                    if (!HasExclusiveOwnership || staged == null || session != load.MissionSessionId)
                    {
                        string reason = refusal;
                        if (!IsEarlierDelivery(load)) Reset();
                        // The registry preserves a readable but refused record when Loaded
                        // throws. Neither a previous token nor a new private owner is used.
                        throw new InvalidDataException("Medium retirement left the original archive passive. " + reason);
                    }
                    loaded = true;
                }
            }

            private bool IsEarlierDelivery(VersionedSaveLoad load) =>
                load.MissionSessionId > 0 && load.MissionSessionId < session;

            // The Ready observer calls this under the actual engine monitor after
            // the archive delivery. The provider authenticates the origin and world.
            internal bool TryPublish(out GoodsTransactionStatus status, out string reason)
            {
                status = GoodsTransactionStatus.InvalidRequest;
                if (!CanUseStaged(out reason)) return false;
                if (!staged.TryPublish(out status, out reason)) return false;
                Volatile.Write(ref selected, true);
                return true;
            }

            internal bool TryReadCurrent(out MediumState current, out string reason)
            {
                current = null;
                if (!CanUseStaged(out reason)) return false;
                if (!selected)
                { reason = refusal ?? "The Medium archive has not passed managed-ready selection."; return false; }
                return staged.TryReadCurrent(out current, out reason);
            }

            // A stock observation grants no purchase or withdrawal authority.
            // Keep stale saved rows for protected capture and count only live racks.
            internal bool TryReadStock(int owner, out int quantity, out string reason)
            {
                quantity = 0;
                if (owner < 1 || owner > 8)
                { reason = "A valid Medium stock owner is required."; return false; }
                if (!TryReadCurrent(out var state, out reason)) return false;

                var token = staged;
                int total = 0;
                foreach (var entry in state.Racks)
                {
                    MediumRack row = entry.Value;
                    if (row.Identity.Owner != owner || !host.TryReadArmory(row.Slot, out var live) ||
                        live.Slot != row.Slot || !live.Identity.Equals(row.Identity)) continue;
                    total += row.Count;
                }

                // A reentrant probe may have retired this world or replaced its
                // detached state. Never return quantities from the superseded view.
                if (!TryReadCurrent(out var current, out reason)) return false;
                if (!ReferenceEquals(token, staged) || !ReferenceEquals(state, current))
                { reason = "Medium stock changed during observation."; return false; }

                quantity = total;
                reason = string.Empty;
                return true;
            }

#if BYZ_PROTECTED_CARRIER_BINDING
            internal IProtectedCarrierOriginal CreateCarrierOriginalBinding() => new CarrierOriginalPort(this);

            private sealed class CarrierOriginalPort : IProtectedCarrierOriginal
            {
                private readonly Retirement owner;
                internal CarrierOriginalPort(Retirement owner) { this.owner = owner; }
                public object Gate => owner.gate;
                public bool HasCapacityAuthority
                {
                    get
                    {
                        var elected = Volatile.Read(ref owner.capacity);
                        return owner.HasExclusiveOwnership && elected != null &&
                            StringComparer.Ordinal.Equals(elected.OwnerGuid, MediumArchive.OwnerGuid) &&
                            StringComparer.Ordinal.Equals(elected.GoodId, MediumSharedBoot.GoodId);
                    }
                }

                public bool TryOpen(int slot, out ProtectedCarrierInvocation result, out string reason)
                {
                    result = null;
                    if (!owner.TryBeginCarrierFrame(slot, out var frame, out reason)) return false;
                    result = new BoundCarrierOriginal(owner, frame);
                    return true;
                }
            }

            private sealed class BoundCarrierOriginal : ProtectedCarrierInvocation
            {
                private readonly Retirement owner;
                private readonly CarrierFrame frame;
                internal BoundCarrierOriginal(Retirement owner, CarrierFrame frame)
                    : base(frame.Session, frame.WorldGeneration, frame.Slot, frame.Worker.Global, frame.Worker.Owner)
                { this.owner = owner; this.frame = frame; }

                protected override ProtectedCarrierBranch Decide()
                {
                    var decision = DecideCarrierAperture(CarrierApertureClaim.Protected, owner, frame);
                    ProtectedCarrierRetry? retry = null;
                    if (decision.Retry.HasValue)
                    {
                        var plan = decision.Retry.Value;
                        retry = new ProtectedCarrierRetry(plan.Slot, plan.Worker.Global, plan.Worker.Owner, plan.Carried,
                            CarrierRetry.SearchState, CarrierRetry.ClearPathTimer);
                    }
                    return new ProtectedCarrierBranch(decision.Branch, retry, decision.Error);
                }

                protected override bool Verify(bool originalReturned, out string reason) =>
                    owner.TryFinishCarrierFrame(frame, originalReturned, out reason);
            }
#endif

            // Open only an existing Carrying batch before its original starts. Pre-iron,
            // forge completion and pickup require different owned native boundaries.
            internal bool TryBeginCarrierFrame(int slot, out CarrierFrame frame, out string reason)
            {
                frame = null;
                if (!HasExclusiveOwnership || slot <= 0 || HasUncommittedWork || capture != null || !host.CanCheckpoint())
                { reason = "An idle protected carrier boundary is required."; return false; }

                var token = staged;
                if (!TryReadCurrent(out var expected, out reason)) return false;
                if (!readRemovalWorld(out long mission, out long generation) || mission != session ||
                    !host.TryReadCarrier(slot, true, out var live) || live.Slot != slot || !live.AliveArmorer ||
                    live.Global == 0 || live.Owner < 1 || live.Owner > 8 || (live.State != 7 && live.State != 8) ||
                    !expected.Batches.TryGetValue(live.Global, out var batch) || batch.WorkerSlot != slot ||
                    !batch.Workshop.Valid || batch.Workshop.Owner != live.Owner ||
                    batch.Phase != BatchPhase.Carrying || live.Carried == 0 || live.Carried > 100 || live.Carried != batch.Carried ||
                    HasUncommittedWork || capture != null || !ReferenceEquals(token, staged) ||
                    !TryReadCurrent(out var fresh, out reason) || !ReferenceEquals(expected, fresh) ||
                    !IsCarrierWorld(mission, generation) || HasUncommittedWork || capture != null ||
                    !ReferenceEquals(token, staged))
                { reason = "The exact selected carrying worker and its current world are required."; return false; }

                frame = new CarrierFrame(mission, generation, token, expected, live);
                activeCarrier = frame;
                reason = string.Empty;
                return true;
            }

            // The owner calls only at 13D9DC, before native B6100 and outside its
            // add-goods stack. True permits the completed tail once (13DA17).
            // False skips the native addition and success tail (13E085).
            internal bool TryCommitCarrierDelivery(CarrierFrame frame, out string reason)
            {
                if (!HasExclusiveOwnership || frame == null || !ReferenceEquals(activeCarrier, frame) ||
                    frame.DeliveryAttempted || frame.CompletionAttempted)
                { reason = "Only the exact original may attempt its delivery once."; return false; }
                frame.DeliveryAttempted = true;
                if (!TryReadCarrierFrame(frame, out reason)) return false;
                if (HasUncommittedRemovals || !host.TryReadCarrier(frame.Slot, true, out var first) ||
                    !frame.MatchesWorker(first) || first.State != 8 || first.Carried != frame.InitialCarry ||
                    first.Destination <= 0 || first.DestinationGlobal == 0 ||
                    !host.TryReadArmory(first.Destination, out var rack) || rack.Slot != first.Destination ||
                    rack.Identity.Global != first.DestinationGlobal || rack.Identity.Owner != frame.Worker.Owner ||
                    !host.TryReadCarrier(frame.Slot, true, out var last) || !frame.MatchesWorker(last) ||
                    last.State != 8 || last.Carried != first.Carried || last.Destination != rack.Slot ||
                    last.DestinationGlobal != rack.Identity.Global || !TryReadCarrierFrame(frame, out reason) ||
                    HasUncommittedRemovals || frame.CompletionAttempted)
                { reason = "The carrying actor or exact Armory changed before the delivery."; return false; }

                MediumState current = frame.Expected;
                if (current.Racks.TryGetValue(rack.Slot, out var previous) && !previous.Identity.Equals(rack.Identity))
                { reason = "The selected rack belongs to a different Armory generation."; return false; }
                if (rack.NativeCount < 0 || current.Free(rack) < 1)
                { reason = "The exact Armory has no room for the delivery."; return false; }

                var next = CopyDetached(current);
                var batch = next.Batches[frame.Worker.Global];
                if (!next.Deposit(batch, rack))
                { reason = "The detached delivery could not reserve one suit."; return false; }
                if (batch.Carried == 0) next.Batches.Remove(frame.Worker.Global);
                var claim = new NativeStorageArmoryClaim(rack.Slot, rack.Identity.Global, rack.Identity.Owner, next.Count(rack));
                if (!frame.Token.TryReplaceCurrent(current, next, new[] { claim }, out reason)) return false;

                frame.Expected = next;
                frame.DeliveryCommitted = true;
                return true;
            }

            // A rejected proposal kept the selected rack and carried amount. Supply
            // identity and values only. The native owner must still revalidate these
            // immediately before resetting the same worker's path-search fields.
            internal bool TryPrepareCarrierRetry(CarrierFrame frame, out CarrierRetry retry, out string reason)
            {
                retry = default;
                if (!TryReadCarrierFrame(frame, out reason)) return false;
                if (!frame.DeliveryAttempted || frame.DeliveryCommitted || frame.CompletionAttempted ||
                    !host.TryReadCarrier(frame.Slot, true, out var worker) || !frame.MatchesWorker(worker) ||
                    (worker.State != 7 && worker.State != 8) || worker.Carried != frame.InitialCarry ||
                    !TryReadCarrierFrame(frame, out reason) || HasUncommittedRemovals || frame.CompletionAttempted)
                { reason = "Only the unchanged rejected carrier may retry."; return false; }
                retry = new CarrierRetry(frame.Slot, frame.Worker, frame.InitialCarry);
                return true;
            }

            // The accepted tail writes native carry and bookkeeping after the CAS.
            // An unchecked or mismatched tail stays pending and cannot be saved,
            // retried or silently compensated by this managed owner.
            internal bool TryFinishCarrierFrame(CarrierFrame frame, bool nativeReturned, out string reason)
            {
                if (!HasExclusiveOwnership || frame == null || !ReferenceEquals(activeCarrier, frame) ||
                    frame.CompletionAttempted)
                { reason = "The protected carrier result can be adjudicated once."; return false; }
                frame.CompletionAttempted = true;
                if (!TryReadCarrierFrame(frame, out reason)) return false;
                if (!nativeReturned || !host.TryReadCarrier(frame.Slot, false, out var worker) ||
                    !frame.MatchesWorker(worker) || worker.Carried != frame.InitialCarry - (frame.DeliveryCommitted ? 1 : 0) ||
                    !TryReadCarrierFrame(frame, out reason))
                { reason = "The exact native carrier result is unresolved."; return false; }
                activeCarrier = null;
                reason = string.Empty;
                return true;
            }

            private bool TryReadCarrierFrame(CarrierFrame frame, out string reason)
            {
                if (!HasExclusiveOwnership || frame == null || !ReferenceEquals(activeCarrier, frame) ||
                    capture != null || !ReferenceEquals(staged, frame.Token))
                { reason = "The exact open protected carrier frame is required."; return false; }
                if (!TryReadCurrent(out var current, out reason)) return false;
                if (!ReferenceEquals(current, frame.Expected) || !IsCarrierWorld(frame.Session, frame.WorldGeneration) ||
                    !ReferenceEquals(activeCarrier, frame) || !ReferenceEquals(staged, frame.Token))
                { reason = "The selected carrier state or its native world changed."; return false; }
                return true;
            }

            private bool IsCarrierWorld(long mission, long generation) => mission > 0 && generation > 0 &&
                session == mission && readRemovalWorld(out long currentSession, out long currentGeneration) &&
                currentSession == mission && currentGeneration == generation;

            // The host supplies an exact, confirmed native deletion in this mission.
            // The ordinary slot-only notification cannot identify it. Apply after the
            // native worker frame has unwound and retry refusals using the same identity.
            internal bool TryDetachDeletedWorker(long missionSessionId, int slot, ArmorerIdentity worker, out string reason)
            {
                if (slot <= 0 || !worker.Valid)
                { reason = "The deleted worker's exact slot, global ID and owner are required."; return false; }
                if (!TryReadActorChange(missionSessionId, out var token, out var current, out reason)) return false;
                // Ready stock stays in the exact workshop for the replacement worker.
                if (!current.Batches.TryGetValue(worker.Global, out var batch) || batch.WorkerSlot != slot ||
                    batch.Workshop.Owner != worker.Owner || batch.Phase == BatchPhase.Ready) return true;

                var replacement = CopyDetached(current);
                replacement.Batches.Remove(worker.Global);
                return token.TryReplaceCurrent(current, replacement, ReadOnlySpan<NativeStorageArmoryClaim>.Empty, out reason);
            }

            // The host supplies the actual deleted armorer workshop, including its
            // pre-deletion global ID and owner. Carried suits still belong to the worker.
            internal bool TryDetachDeletedWorkshop(long missionSessionId, int slot, ArmorerIdentity workshop, out string reason)
            {
                if (slot <= 0 || !workshop.Valid)
                { reason = "The deleted workshop's exact slot, global ID and owner are required."; return false; }
                if (!TryReadActorChange(missionSessionId, out var token, out var current, out reason)) return false;
                MediumState replacement = null;
                foreach (var entry in current.Batches)
                {
                    var batch = entry.Value;
                    if (batch.WorkshopSlot != slot || !batch.Workshop.Equals(workshop) || batch.Phase == BatchPhase.Carrying) continue;
                    if (replacement == null) replacement = CopyDetached(current);
                    replacement.Batches.Remove(entry.Key);
                }
                return replacement == null ||
                    token.TryReplaceCurrent(current, replacement, ReadOnlySpan<NativeStorageArmoryClaim>.Empty, out reason);
            }

            private bool TryReadActorChange(long missionSessionId, out NativeStorageArmoryWorld<MediumState> token,
                out MediumState current, out string reason)
            {
                token = null;
                current = null;
                if (!Monitor.IsEntered(gate) || missionSessionId <= 0 || session != missionSessionId)
                { reason = "The held engine and deletion's exact mission are required."; return false; }

                // Resolve the token before probing so a reentrant world replacement
                // cannot retarget the same deletion to another world.
                var observed = staged;
                if (capture != null || activeCarrier != null || !host.CanCheckpoint())
                { reason = "Defer Medium actor changes until the worker frame and capture finish."; return false; }
                if (!TryReadCurrent(out var state, out reason)) return false;
                if (session != missionSessionId || capture != null || !ReferenceEquals(observed, staged))
                { reason = "The protected Medium world changed during actor detachment."; return false; }

                token = observed;
                current = state;
                return true;
            }

            private static MediumState CopyDetached(MediumState current)
            {
                // Copy mutable rack and batch rows before submitting a new provider state.
                var replacement = new MediumState();
                foreach (var row in current.Racks.Values)
                    replacement.Set(new RackSpace(row.Slot, row.Identity, 0), row.Count);
                foreach (var entry in current.Batches)
                {
                    var batch = entry.Value;
                    replacement.Batches.Add(entry.Key, new MediumBatch
                    {
                        WorkerSlot = batch.WorkerSlot, WorkerGlobal = batch.WorkerGlobal,
                        WorkshopSlot = batch.WorkshopSlot, Workshop = batch.Workshop,
                        Yield = batch.Yield, Phase = batch.Phase, Carried = batch.Carried
                    });
                }
                return replacement;
            }

            private bool CanUseStaged(out string reason)
            {
                if (!HasExclusiveOwnership || !loaded || staged == null)
                { reason = "The held engine and exact loaded Medium retirement token are required."; return false; }
                reason = string.Empty;
                return true;
            }

            internal bool PrepareSave(VersionedSaveContext context, ref object state)
            {
                lock (gate)
                {
                    if (capture != null || HasUncommittedWork || !TryReadCurrent(out var current, out _) || !host.CanCheckpoint() ||
                        !participant.TryReadFrozenNativeStorageFingerprint(out byte[] fingerprint, out _) ||
                        fingerprint == null || fingerprint.Length != FingerprintBytes || HasUncommittedWork) return false;

                    byte[] data = current.Save();
                    if (data.Length > MaxEntryBytes - FingerprintBytes) return false;
                    var record = new byte[FingerprintBytes + data.Length];
                    Buffer.BlockCopy(fingerprint, 0, record, 0, FingerprintBytes);
                    Buffer.BlockCopy(data, 0, record, FingerprintBytes, data.Length);
                    capture = new FrozenRecord(staged, current, record);
                    state = capture;
                    return true;
                }
            }

            internal bool Capture(VersionedSaveWriter writer)
            {
                lock (gate)
                {
                    if (capture == null || !ReferenceEquals(capture.Token, staged) ||
                        !TryReadCurrent(out var current, out _) || !ReferenceEquals(capture.State, current) ||
                        HasUncommittedWork) return false;
                    writer.UseVersion(RecordVersion, RecordVersion);
                    writer.Write(Entry, capture.Record);
                    return true;
                }
            }

            internal void ReleaseSave(VersionedSaveContext context, object state)
            {
                lock (gate)
                    if (ReferenceEquals(state, capture)) capture = null;
            }

            internal void EndWorld(long endedSession)
            {
                lock (gate)
                    if (session == endedSession) Reset();
            }

            private void Reset()
            {
                loaded = false;
                Volatile.Write(ref selected, false);
                Volatile.Write(ref pendingRemovals, null);
                activeCarrier = null;
                session = 0;
                staged = null;
                capture = null;
                refusal = null;
            }

            public void Dispose()
            {
                lock (gate)
                {
                    disposed = true;
                    Reset();
                    participant = null;
                    Volatile.Write(ref capacity, null);
                }
            }
        }
    }
}
