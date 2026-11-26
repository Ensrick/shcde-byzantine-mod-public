using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using APIShared;
using APIShared.Economy;
using APIShared.Savegames;
using APIShared.Simulation;

namespace ByzantineArmorerUI
{
    // Composition boundary: actor progress is private; physical stock, cargo, gold and
    // capacity belong exclusively to APIShared. All live methods require the engine gate.
    // Registration is process-lived. Dispose suspends this consumer, never unregisters
    // an enrolled record or re-enables the former private stock authority.
    internal sealed class MediumSharedStore : IDisposable
    {
        private const string SaveId = "ByzantineMediumEconomy", ActorEntry = "actors", LegacyEntry = "legacy-med2", Marker = "shared-storage-v3";
        private readonly object gate;
        private readonly ModApiClient api;
        private readonly NativeStorageClient storage;
        private readonly Func<MediumState, bool> observeActors, validateActors, reconcileActors;
        private readonly Func<bool> canCheckpoint;
        private readonly Action maintain;
        private readonly Action<string> report;
        private readonly IMissionLifecycleCapability missions;
        private readonly NativeStoredGood good;
        private readonly CriticalSaveParticipant participant;
        private readonly VersionedSaveDataHandle handle;
        private MediumState actors = new MediumState();
        private Pending pending;
        private long activeSession;
        private bool enabled, faulted;
        private byte[] checkpoint;
        private sealed class Pending
        {
            internal long Session;
            internal MediumState Actors;
            internal NativeStorageImportPlan Import;
            internal bool Loaded, Published;
        }
        internal MediumState Actors => actors;
        internal long Session => activeSession;
        internal bool IsSameWorld(long session, MediumState state)
        {
            MissionContext world = missions.Current;
            return enabled && activeSession == session && session > 0 && ReferenceEquals(actors, state) &&
                world != null && world.SessionId == session && !world.Mode.IsRealMultiplayer && storage.IsCurrentWorldReady;
        }
        internal bool IsReady => !faulted && pending == null && IsSameWorld(activeSession, actors);
        internal bool ClaimsCurrentActor(int slot, uint global, int owner)
        {
            MissionContext world = missions.Current;
            if (!enabled || world == null || world.Mode.IsRealMultiplayer) return false;
            MediumState associated = MediumState.SelectForSession(world.SessionId, activeSession, actors,
                pending?.Session ?? 0, pending?.Actors);
            return associated != null && associated.Batches.TryGetValue(global, out MediumBatch batch) &&
                batch.WorkerSlot == slot && batch.Workshop.Owner == owner;
        }

        internal MediumSharedStore(ModApiClient client, object engineGate, Func<MediumState, bool> observe,
            Func<MediumState, bool> validate, Func<MediumState, bool> reconcile,
            Func<bool> canSave, Action maintenance, Action<string> diagnostic)
        {
            api = client; gate = engineGate; storage = client.NativeStorage;
            observeActors = observe; validateActors = validate; reconcileActors = reconcile;
            canCheckpoint = canSave; maintain = maintenance; report = diagnostic;
            if (!client.TryGetMissionLifecycle(out missions, out var lifecycleFailure))
                throw new InvalidOperationException("Medium mission lifecycle unavailable: " + lifecycleFailure);
            var registration = new VersionedSaveDataRegistration(Plugin.Guid, SaveId, 3, 3,
                new[] { ActorEntry, LegacyEntry, Marker }, Capture, Loaded) {
                Prepared = Prepared, LegacyReader = ReadLegacy,
                Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true
            };
            if (!VersionedSaveData.TryRegister(registration, out handle, out string reason))
                throw new InvalidOperationException(reason);
            if (!client.CriticalSaves.TryEnroll(handle,
                new CriticalSaveOptions(Marker, 3, PrepareSave, ReleaseSave) { RequiresNativeStorage = true }, out participant, out reason))
                throw new InvalidOperationException(reason);
            // Enrollment precedes the first shared-storage registration, so even an empty
            // world must save actor and storage records in the same protected replacement.
            if (!storage.TryRegisterGood("medium-armor", NativeStoragePool.Armory, out good, out reason))
                throw new InvalidOperationException(reason);
            if (!missions.TryRegisterObserver("medium-economy", OnStart, OnEnd, OnInitialization, out lifecycleFailure))
                throw new InvalidOperationException("Medium lifecycle registration failed: " + lifecycleFailure);
            if (!SimulationTickEvents.TryRegister(Plugin.Guid, "medium-economy", Tick, out reason))
                throw new InvalidOperationException(reason);
        }
        internal void Enable() { lock (gate) enabled = true; }
        public void Dispose() { lock (gate) { enabled = false; checkpoint = null; } }
        internal void Fault(string detail)
        {
            if (faulted) return;
            faulted = true;
            try { report("Medium shared economy suspended; protected save refused: " + detail); } catch { }
        }
        private static bool ReadLegacy(byte[] data, VersionedSaveEntries entries, out int version)
        {
            version = 1;
            try {
                var legacy = new MediumState(); legacy.Load(data);
                entries.Set(LegacyEntry, data); return true;
            }
            catch (InvalidDataException) { return false; }
            catch (EndOfStreamException) { return false; }
        }
        private void Prepared(VersionedSaveLoad load)
        {
            lock (gate)
            {
                // No native reads, active-ledger clearing or native writes in cold delivery.
                // Replacing this reference retires only a previous *prepared candidate*.
                pending = null; checkpoint = null; activeSession = 0; faulted = false;
                if (load.MissionSessionId <= 0 || !participant.TryReadPreparedProtection(load, out bool protectedRecord, out _)) return;
                var candidate = new Pending { Session = load.MissionSessionId };
                if (load.Status == VersionedSaveLoadStatus.NoRecord) candidate.Actors = new MediumState();
                else if (load.Status == VersionedSaveLoadStatus.Restored && protectedRecord &&
                    load.Entries.TryGetValue(ActorEntry, out byte[] actorBytes) && !load.Entries.ContainsKey(LegacyEntry))
                {
                    candidate.Actors = new MediumState(); candidate.Actors.LoadActors(actorBytes);
                }
                else if (load.Status == VersionedSaveLoadStatus.Restored && !protectedRecord &&
                    load.Entries.TryGetValue(LegacyEntry, out byte[] legacyBytes) && !load.Entries.ContainsKey(ActorEntry))
                {
                    var legacy = new MediumState(); legacy.Load(legacyBytes);
                    candidate.Actors = legacy.PrepareLegacyActors();
                    var rows = legacy.Racks.Values.OrderBy(r => r.Slot).Where(r => r.Count > 0)
                        .Select(r => new NativeStorageImportAllocation(good, r.Slot, r.Identity.Global, r.Identity.Owner, r.Count)).ToArray();
                    var cargo = candidate.Actors.Batches.Values.Where(b => b.Phase == BatchPhase.Carrying)
                        .OrderBy(b => b.CargoSequence).Select(b => new NativeStorageImportCargo(good, b.CargoSequence, b.Workshop.Owner, b.Carried)).ToArray();
                    // Fully allocate actors and associations before this publishes an import barrier.
                    if (!storage.TryPrepareImport(participant, load, rows, cargo, out candidate.Import, out string reason))
                        throw new InvalidDataException("Medium legacy import preparation refused: " + reason);
                }
                else return; // Unknown, malformed, mixed or unprotected new data stays passive.
                pending = candidate;
            }
        }
        private void Loaded(VersionedSaveLoad load)
        {
            lock (gate)
            {
                // The versioned registry serializes this registration's Prepared/Loaded pass.
                // Exact archive provenance remains in Import and the framework cohort, never
                // inferred from equal session IDs or the pathname in this callback.
                if (pending != null && pending.Session == load.MissionSessionId) pending.Loaded = true;
                if (load.Status == VersionedSaveLoadStatus.Restored && pending == null && !handle.KeepsLoadedRecord)
                    throw new InvalidDataException("Medium record was not accepted; preserve its original bytes.");
            }
        }
        private void OnInitialization(MissionLifecycleNotification notice)
        {
            if (!notice.IsBeforeInitialization) return;
            lock (gate)
            {
                if (activeSession > 0 && notice.Context.SessionId >= activeSession)
                { activeSession = 0; checkpoint = null; }
            }
        }
        private void OnEnd(MissionLifecycleNotification notice)
        {
            lock (gate)
            {
                if (activeSession == notice.Context.SessionId) { activeSession = 0; checkpoint = null; }
                if (pending?.Session == notice.Context.SessionId) pending = null;
            }
        }
        private void OnStart(MissionLifecycleNotification notice)
        {
            lock (gate) TryActivate();
        }
        private void Tick(int ignored)
        {
            if (!enabled || faulted) return;
            lock (gate) { if (TryActivate()) maintain(); }
        }
        internal bool TryActivate()
        {
            if (!Monitor.IsEntered(gate) || !enabled || faulted) return false;
            if (IsReady) return true;
            MissionContext world = missions.Current;
            if (world == null || world.Mode.IsRealMultiplayer) return false;
            if (pending == null && world.StartKind == MissionStartKind.EditorCreated && activeSession != world.SessionId)
            {
                if (!api.CriticalSaves.TryConfirmCreatedWorld(participant, world, out _)) return false;
                pending = new Pending { Session = world.SessionId, Actors = new MediumState(), Loaded = true };
            }
            Pending next = pending;
            if (next == null || !next.Loaded || next.Session != world.SessionId || handle.KeepsLoadedRecord) return false;
            if (!next.Published)
            {
                // A positively observed loss is not malformed import data. Preserve the
                // complete original cargo through shared publication, then retire it only
                // through the shared loss commit below. Unknown native reads still wait.
                if (!observeActors(next.Actors)) return false;
                if (next.Import != null)
                {
                    if (!storage.TryCommitImport(next.Import, out _, out _)) return false;
                }
                else if (!good.TryGetStock(1, out _, out _)) return false;
                // No allocation, callbacks or former-private-ledger mutation after shared commit.
                actors = next.Actors; activeSession = next.Session; next.Published = true;
            }
            if (!storage.IsCurrentWorldReady) return false; // Another owner may still be importing.
            // Death/capture/reuse can occur while another participant is importing. This
            // phase deliberately precedes IsReady: ordinary maintenance waits for readiness
            // and cannot repair a pending actor whose loss was already confirmed.
            if (!reconcileActors(actors) || !validateActors(actors)) return false;
            foreach (MediumBatch batch in actors.Batches.Values)
                if (batch.Phase == BatchPhase.Carrying && !TryCargo(batch, out _)) return false;
            if (!storage.TryGetLastCargoSequence(out long highWater, out _) || highWater < actors.LastCargoSequence) return false;
            actors.LastCargoSequence = highWater;
            pending = null; return true;
        }
        private bool PrepareSave(VersionedSaveContext context, ref object state)
        {
            lock (gate)
            {
                // NativeStorage is already frozen. Do not query/repair cargo here. In particular,
                // a foreign callback cannot save the transient native-carry/shared-cargo mismatch
                // inside our native worker call or a deferred arrival/failed custody handoff.
                if (!enabled || faulted || !IsReady || !canCheckpoint()) return false;
                checkpoint = actors.SaveActors(); state = checkpoint; return true;
            }
        }
        private void ReleaseSave(VersionedSaveContext context, object state)
        { lock (gate) if (ReferenceEquals(checkpoint, state)) checkpoint = null; }
        private bool Capture(VersionedSaveWriter writer)
        {
            lock (gate)
            {
                if (checkpoint == null) return false;
                writer.Write(ActorEntry, checkpoint); return true;
            }
        }
        internal bool TryCargo(MediumBatch batch, out NativeCargoSnapshot cargo)
        {
            cargo = default;
            return batch.CargoSequence > 0 && storage.TryGetCargo(batch.CargoSequence, out cargo, out _) &&
                cargo.OwnerGuid == Plugin.Guid && cargo.GoodId == good.GoodId && cargo.PlayerId == batch.Workshop.Owner &&
                cargo.Remaining == batch.Carried;
        }
        internal bool Discard(MediumBatch batch)
        {
            if (!Monitor.IsEntered(gate) || !IsReady) return false;
            return DiscardCore(batch);
        }
        // Only the just-published current actor map may reconcile before readiness.
        // The complete framework cohort must already be ready. No cold projection,
        // retained preceding-world actor or arbitrary carrier can use this aperture.
        internal bool DiscardPending(MediumBatch batch)
        {
            Pending next = pending;
            if (!Monitor.IsEntered(gate) || faulted || next == null || !next.Published ||
                !ReferenceEquals(next.Actors, actors) || next.Session != activeSession ||
                !IsSameWorld(activeSession, actors)) return false;
            return DiscardCore(batch);
        }
        private bool DiscardCore(MediumBatch batch)
        {
            if (batch == null || batch.Phase != BatchPhase.Carrying || batch.CargoSequence == 0 ||
                !actors.Batches.TryGetValue(batch.WorkerGlobal, out MediumBatch currentActor) ||
                !ReferenceEquals(currentActor, batch)) return false;
            if (!TryCargo(batch, out NativeCargoSnapshot cargo) || !storage.TryDiscardCargo(cargo, out NativeCargoSnapshot result, out _, out _)) return false;
            batch.Carried = result.Remaining; return true;
        }
        internal int Stock(int player)
        {
            // Display only: this cheap ledger observation can lag physical-loss reconciliation
            // until the shared native tick. It is not native recruitment affordability proof.
            return TryActivate() && good.TryGetStock(player, out var balance, out _) ? balance.Available : -1;
        }
        internal int RackCount(RackSpace rack)
        {
            return TryActivate() && storage.TryObserve(rack.Slot, out NativeStorageSnapshot snapshot, out _) && snapshot.GlobalId == rack.Identity.Global &&
                snapshot.PlayerId == rack.Identity.Owner && good.TryGetQuantity(snapshot, out int amount, out _) ? amount : 0;
        }
        internal int RackFree(RackSpace rack)
        {
            return IsReady && storage.TryObserve(rack.Slot, out NativeStorageSnapshot snapshot, out _) && snapshot.GlobalId == rack.Identity.Global &&
                snapshot.PlayerId == rack.Identity.Owner ? snapshot.Available : 0;
        }
        // One batch, one signed gold change. Never manually SetPlayerGold beside a private debit.
        internal bool Exchange(int owner, int quantity, int goldDelta, IEnumerable<RackSpace> racks, out string reason)
        {
            if (!TryActivate()) { reason = "Medium shared storage is not ready."; return false; }
            var changes = new List<NativeStorageChange>(); int remaining = Math.Abs(quantity);
            foreach (RackSpace rack in racks.OrderBy(r => r.Slot))
            {
                if (rack.Identity.Owner != owner || !storage.TryObserve(rack.Slot, out NativeStorageSnapshot snapshot, out _) ||
                    snapshot.GlobalId != rack.Identity.Global || snapshot.PlayerId != owner) continue;
                int available;
                if (quantity > 0) available = snapshot.Available;
                else if (!good.TryGetQuantity(snapshot, out available, out _)) continue;
                int amount = Math.Min(remaining, available);
                if (amount == 0) continue;
                if (changes.Count == 64) { reason = "Medium transaction spans too many Armories."; return false; }
                changes.Add(new NativeStorageChange(good, snapshot, quantity > 0 ? amount : -amount)); remaining -= amount;
                if (remaining == 0) break;
            }
            if (quantity == 0 || remaining != 0) { reason = quantity > 0 ? "Not enough Armory space." : "Not enough Medium armor."; return false; }
            if (!good.TryGetLastSequence(out long sequence, out reason) || sequence == long.MaxValue) return false;
            return storage.TryExchangeBatch(sequence + 1, changes, goldDelta, out _, out reason);
        }
    }
}
