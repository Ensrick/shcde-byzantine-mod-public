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

namespace ByzantineArmorerUI
{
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
            // A read-only engine-gated check that no native Medium worker frame is active.
            bool CanCheckpoint();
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
            private NativeStorageRetirement retirement;
            private NativeStorageArmoryCapacity capacity;
            private readonly bool prepareDrainedSharedHandoff;
            private VersionedSaveLoad sharedHandoff;
            private bool sharedHandoffReady;
            private NativeStorageArmoryWorld<MediumState> staged;
            private FrozenRecord capture;
            private const WorldMutationSource RemovalSources =
                WorldMutationSource.UnitRemoval | WorldMutationSource.BuildingRemoval;
            internal delegate bool ReadRemovalWorld(out long sessionId, out long generation);
            private readonly ReadRemovalWorld readRemovalWorld;
            private RemovalInbox pendingRemovals;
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
                : this(host, false, readRemovalWorld) { }

            internal Retirement(IRetirementHost host, bool prepareDrainedSharedHandoff,
                ReadRemovalWorld readRemovalWorld = null)
            {
                this.prepareDrainedSharedHandoff = prepareDrainedSharedHandoff;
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
                    drainingRemovals || activeRemovalInvocations != 0 || capture != null || !host.CanCheckpoint()) return;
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
                    if (sharedHandoff != null) { sharedHandoffReady = true; return; }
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
                    retirement = declaration;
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
                    if (prepareDrainedSharedHandoff && load.Status == VersionedSaveLoadStatus.Restored &&
                        load.MissionSessionId > 0 && load.KeptEntryCount == 0 &&
                        load.RecordVersion == MediumArchive.RecordVersion && load.MinimumReaderVersion == MediumArchive.RecordVersion)
                    {
                        PrepareSharedHandoff(load);
                        return;
                    }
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

            // A first handoff may read a complete, already-drained shared checkpoint.
            // It owns no live store and cannot enter the retirement capture path.
            private void PrepareSharedHandoff(VersionedSaveLoad load)
            {
                if (load.Entries.Count != 2 || !load.Entries.ContainsKey(MediumArchive.Marker) ||
                    !load.Entries.TryGetValue(MediumArchive.SharedEntry, out byte[] payload) ||
                    payload.Length > MaxEntryBytes)
                { refusal = "The drained handoff requires the complete shared Medium record."; return; }

                if (!participant.TryReadPreparedNativeStorageFingerprint(load, out byte[] fingerprint, out refusal) ||
                    fingerprint == null || fingerprint.Length != FingerprintBytes)
                    return;

                var decoded = new MediumState();
                try
                {
                    decoded.LoadAny(payload, out _, out MediumState.RecordKind kind);
                    if (kind != MediumState.RecordKind.Shared)
                    { refusal = "The drained handoff requires a shared MED2 payload."; return; }
                }
                catch (InvalidDataException error) { refusal = error.Message; return; }
                catch (EndOfStreamException error) { refusal = error.Message; return; }

                if (decoded.Batches.Count != 0)
                { refusal = "The incumbent armorer must drain every saved worker batch first."; return; }

                sharedHandoff = load;
                session = load.MissionSessionId;
            }

            // Preview only. The provider authenticates the completed shared source and
            // owns the retirement plan. Do not commit or publish stock through this path.
            // The detached result expires conceptually as soon as its world changes.
            internal bool TryPrepareSharedHandoff(out MediumState detached, out string reason)
            {
                detached = null;
                reason = "The held engine and exact drained shared source at ManagedReady are required.";
                var source = sharedHandoff;
                if (!HasExclusiveOwnership || !loaded || !sharedHandoffReady || source == null ||
                    retirement == null || !host.CanCheckpoint())
                    return false;

                if (!retirement.TryPrepare(out var plan, out reason))
                    return false;
                if (!host.CanCheckpoint() || !HasExclusiveOwnership || !ReferenceEquals(sharedHandoff, source) ||
                    !sharedHandoffReady || plan.MissionSessionId != session)
                { reason = "The drained Medium handoff changed during storage preparation."; return false; }

                var preview = new MediumState();
                foreach (var row in plan.Allocations)
                {
                    var identity = new ArmorerIdentity(row.GlobalId, (byte)row.PlayerId);
                    if (row.Pool != NativeStoragePool.Armory || row.BuildingId < 1 || row.BuildingId > 100000 ||
                        row.PlayerId < 1 || row.PlayerId > 8 || !identity.Valid || row.Quantity < 1 ||
                        row.Quantity > 50 || preview.Racks.ContainsKey(row.BuildingId))
                    { reason = "A prepared shared allocation cannot be represented as a private Medium rack."; return false; }
                    preview.Set(new RackSpace(row.BuildingId, identity, 0), row.Quantity);
                }

                detached = preview;
                reason = string.Empty;
                return true;
            }

            private bool MatchesSharedHandoff(VersionedSaveLoad loadedRecord)
            {
                // Prepared owns a receiver copy. Loaded receives the record outcome.
                // Check both complete inputs before leaving this source readable.
                var prepared = sharedHandoff;
                if (prepared == null || loadedRecord.Source != prepared.Source ||
                    !StringComparer.Ordinal.Equals(loadedRecord.FilePath, prepared.FilePath) ||
                    loadedRecord.RecordVersion != prepared.RecordVersion ||
                    loadedRecord.MinimumReaderVersion != prepared.MinimumReaderVersion ||
                    loadedRecord.KeptEntryCount != prepared.KeptEntryCount ||
                    loadedRecord.Entries.Count != prepared.Entries.Count)
                    return false;

                foreach (var entry in prepared.Entries)
                    if (!loadedRecord.Entries.TryGetValue(entry.Key, out byte[] completed) ||
                        !new ReadOnlySpan<byte>(entry.Value).SequenceEqual(completed))
                        return false;
                return true;
            }

            internal void Loaded(VersionedSaveLoad load)
            {
                lock (gate)
                {
                    if (load.Status != VersionedSaveLoadStatus.Restored) return;
                    if (!HasExclusiveOwnership || session != load.MissionSessionId ||
                        (staged == null && !MatchesSharedHandoff(load)))
                    {
                        string reason = refusal ?? "The completed Medium delivery differs from its authenticated preparation.";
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
                if (capture != null || !host.CanCheckpoint())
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
                    if (capture != null || HasUncommittedRemovals || !TryReadCurrent(out var current, out _) || !host.CanCheckpoint() ||
                        !participant.TryReadFrozenNativeStorageFingerprint(out byte[] fingerprint, out _) ||
                        fingerprint == null || fingerprint.Length != FingerprintBytes || HasUncommittedRemovals) return false;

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
                        HasUncommittedRemovals) return false;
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
                session = 0;
                staged = null;
                sharedHandoff = null;
                sharedHandoffReady = false;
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
                    retirement = null;
                    Volatile.Write(ref capacity, null);
                }
            }
        }
    }
}
