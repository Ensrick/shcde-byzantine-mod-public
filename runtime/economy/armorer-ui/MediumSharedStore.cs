using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using APIShared;
using APIShared.Economy;
using APIShared.Goods;
using APIShared.Savegames;

namespace ByzantineArmorerUI
{
    // Every APIShared call the shared store makes. Production: ApiSharedMediumStorage (MediumSharedBoot.cs)
    // over NativeStorageClient, NativeStoredGood, the critical participant and mission lifecycle. The
    // controller checks implement it over APIShared's real NativeStorageState and exchange engines.
    internal interface IMediumStorageApi
    {
        NativeStoredGood Good { get; }
        bool IsCurrentWorldReady { get; }
        bool KeepsLoadedRecord { get; }
        MissionContext CurrentMission { get; }
        bool TryObserve(int slot, out NativeStorageSnapshot snapshot, out string reason);
        bool TryGetQuantity(NativeStorageSnapshot snapshot, out int quantity, out string reason);
        bool TryGetStock(int player, out GoodsBalance balance, out string reason);
        bool TryGetLastSequence(out long sequence, out string reason);
        bool TryExchange(NativeStorageSnapshot snapshot, long sequence, int quantityDelta, int goldDelta,
            out GoodsTransactionStatus status, out string reason);
        bool TryExchangeBatch(long sequence, IReadOnlyList<NativeStorageChange> changes, int goldDelta,
            out GoodsTransactionStatus status, out string reason);
        bool TryReadPreparedProtection(VersionedSaveLoad load, out bool protectedRecord, out string reason);
        bool TryPrepareImport(VersionedSaveLoad load, IReadOnlyList<NativeStorageImportAllocation> rows,
            out NativeStorageImportPlan plan, out string reason);
        bool TryCommitImport(NativeStorageImportPlan plan, out GoodsTransactionStatus status, out string reason);
        bool TryConfirmCreatedWorld(MissionContext world, out string reason);
    }

    // Shared mode (SHARED_STORAGE_DUAL_PATH.md, stage B2b): finished Medium suits in Armories live in
    // APIShared NativeStorage (good "medium-armor", Armory pool); batches (forging, ready, carried loads)
    // stay private in MediumState. The ByzantineMediumEconomy record is an APIShared versioned record,
    // protected by a critical participant that requires NativeStorage, whose "med2" entry is MED2 schema 2:
    // the batches plus a shadow of the racks, so a process without a capable APIShared restores them.
    // A legacy MED2 world is exported to a file, verified and imported once. All live methods require the
    // engine lock. Registrations are process-lived; Dispose suspends this store and refuses saves.
    internal sealed partial class MediumSharedStore : ISharedMediumStore
    {
        private readonly IMediumSharedHost host;
        private readonly object gate;
        private readonly Dictionary<int, MediumRack> mirror = new Dictionary<int, MediumRack>();
        private IMediumStorageApi api;
        private Pending pending;
        private long activeSession;
        private bool enabled, ready;
        private string passive, lastRefusal;
        private byte[] checkpoint;
        private sealed class Pending
        {
            internal long Session;
            internal MediumState Actors;
            internal List<MediumRack> Shadow;
            internal NativeStorageImportPlan Import;
            internal string Reason, Export;
            internal int ImportedSuits;
            internal bool Loaded, Published;
        }

        internal MediumSharedStore(IMediumSharedHost host)
        { this.host = host ?? throw new ArgumentNullException(nameof(host)); gate = host.Gate; }
        internal void Bind(IMediumStorageApi storage) { lock (gate) api = storage; }
        public void Enable() { lock (gate) enabled = true; }
        public void Dispose()
        {
            lock (gate) { if (enabled) host.Warn("Medium shared storage suspended; protected saves are refused until restart."); enabled = false; ready = false; checkpoint = null; }
        }
        // Read on hot native callbacks without the lock; a reference read is atomic.
        public bool Passive => Volatile.Read(ref passive) != null;
        internal string PendingReason { get { lock (gate) return pending?.Reason; } }
        internal string ExportPath { get { lock (gate) return pending?.Export; } }
        internal IReadOnlyDictionary<int, MediumRack> Shadow => mirror;
        public string Describe()
        {
            lock (gate) return "owner=" + (passive != null ? "passive reason=" + passive : "shared") + " session=" + activeSession +
                " ready=" + ready + " pending=" + (pending?.Reason ?? "none");
        }

        // ---- Save record (VersionedSaveData callbacks) ----

        // Legacy reader for the raw MED2 schema 1 bytes 0.2.5 stored under the same identifier.
        internal static bool ReadLegacy(byte[] data, VersionedSaveEntries entries, out int version)
        {
            version = 1;
            if (MediumState.Peek(data) != MediumState.RecordKind.Legacy) return false;
            try { new MediumState().Load(data); }
            catch (InvalidDataException) { return false; }
            catch (EndOfStreamException) { return false; }
            entries.Set(MediumArchive.LegacyEntry, data);
            return true;
        }

        internal void Prepared(VersionedSaveLoad load)
        {
            lock (gate)
            {
                // Cold delivery: no native reads or writes. Replacing pending retires a previous candidate.
                pending = null; activeSession = 0; ready = false; checkpoint = null; passive = null; mirror.Clear();
                try { PrepareCore(load); }
                catch (Exception ex)
                {
                    pending = null; passive = "prepare-failed";
                    host.Warn("Medium shared record not taken (" + ex.GetType().Name + ": " + ex.Message +
                        "); this world's Medium economy stays off and APIShared keeps the record's bytes.");
                    throw;
                }
            }
        }

        private void PrepareCore(VersionedSaveLoad load)
        {
            if (load.MissionSessionId <= 0) { passive = "unassociated-load"; return; }
            if (load.Status == VersionedSaveLoadStatus.NoRecord)
            {
                pending = new Pending { Session = load.MissionSessionId, Actors = new MediumState(), Reason = "new-world" };
                return;
            }
            if (load.Status != VersionedSaveLoadStatus.Restored) { passive = "record-" + load.Status; return; }
            if (!api.TryReadPreparedProtection(load, out bool protectedRecord, out string reason))
            { passive = "protection-unreadable"; host.Warn("Medium record protection unreadable: " + reason); return; }
            bool shared = load.Entries.TryGetValue(MediumArchive.SharedEntry, out byte[] payload);
            bool legacy = load.Entries.TryGetValue(MediumArchive.LegacyEntry, out byte[] original);
            if (protectedRecord && shared && !legacy)
            {
                var actors = new MediumState();
                actors.LoadAny(payload, out List<MediumRack> shadow, out MediumState.RecordKind kind);
                if (kind != MediumState.RecordKind.Shared) throw new InvalidDataException("The med2 entry is not MED2 schema 2.");
                pending = new Pending { Session = load.MissionSessionId, Actors = actors, Shadow = shadow, Reason = "shared-world" };
                return;
            }
            if (!protectedRecord && legacy && !shared)
            {
                var world = new MediumState();
                world.Load(original); // MED2 schema 1; failure-atomic
                string export = Export(load.FilePath, original);
                var rows = world.Racks.Values.OrderBy(r => r.Slot)
                    .Select(r => new NativeStorageImportAllocation(api.Good, r.Slot, r.Identity.Global, r.Identity.Owner, r.Count)).ToArray();
                if (!api.TryPrepareImport(load, rows, out NativeStorageImportPlan plan, out reason))
                    throw new InvalidDataException("Medium legacy import preparation refused: " + reason);
                var actors = new MediumState();
                foreach (var batch in world.Batches) actors.Batches.Add(batch.Key, batch.Value);
                pending = new Pending { Session = load.MissionSessionId, Actors = actors, Import = plan, Export = export,
                    Shadow = world.Racks.Values.OrderBy(r => r.Slot).ToList(), ImportedSuits = world.Racks.Values.Sum(r => r.Count),
                    Reason = "legacy-world-switch" };
                return;
            }
            passive = protectedRecord ? "protected-record-without-med2" : "unprotected-record-without-legacy";
        }

        internal void Loaded(VersionedSaveLoad load)
        {
            lock (gate)
            {
                host.State.Clear();
                if (pending != null && pending.Session == load.MissionSessionId)
                {
                    pending.Loaded = true;
                    foreach (var batch in pending.Actors.Batches) host.State.Batches.Add(batch.Key, batch.Value);
                    host.Evidence("profile", "subject=medium-storage owner=shared reason=" + pending.Reason +
                        " action=" + (pending.Import != null ? "ExportThenImport" : "None") + " record=" + load.Status +
                        " batches=" + host.State.Batches.Count + " shadow_racks=" + (pending.Shadow?.Count ?? 0) +
                        (pending.Export != null ? " export=" + pending.Export : ""), false);
                    return;
                }
                if (passive == null) passive = "record-" + load.Status;
                host.Evidence("profile", "subject=medium-storage owner=passive reason=" + passive + " action=None record=" + load.Status, true);
                if (load.Status != VersionedSaveLoadStatus.NoRecord)
                    host.Warn("Medium economy off in this world (" + passive + "). APIShared keeps its record and may refuse protected saves " +
                        "while it is kept; to play and save it with the private economy, set [SharedStorage] Enabled = false and restart.");
                // The registry keeps a record we did not take; never overwrite what we could not accept.
                if (load.Status == VersionedSaveLoadStatus.Restored && !api.KeepsLoadedRecord)
                    throw new InvalidDataException("Medium record was not accepted; preserve its original bytes.");
            }
        }

        internal bool PrepareSave(VersionedSaveContext context, ref object state)
        {
            lock (gate)
            {
                checkpoint = null;
                if (!enabled || api == null) return false;
                if (api.KeepsLoadedRecord) return true;             // APIShared writes the kept bytes back
                if (passive != null) return true;                    // nothing certified to write; never invent it
                if (!TryActivate() || !host.CanCheckpoint()) return false;
                RefreshMirror();
                checkpoint = host.State.SaveShared(mirror.Values);
                state = checkpoint;
                return true;
            }
        }

        internal void ReleaseSave(VersionedSaveContext context, object state)
        { lock (gate) if (ReferenceEquals(checkpoint, state)) checkpoint = null; }

        internal bool Capture(VersionedSaveWriter writer)
        {
            lock (gate)
            {
                if (checkpoint == null) return false;
                writer.Write(MediumArchive.SharedEntry, checkpoint);
                return true;
            }
        }

        // The exact legacy MED2 bytes, written outside every game-read path and read back equal before the
        // world may switch. Throws on any failure: the registry then keeps the record and the world passive.
        private string Export(string savePath, byte[] legacy)
        {
            string directory = host.ExportDirectory;
            Directory.CreateDirectory(directory);
            string name = new string((Path.GetFileNameWithoutExtension(savePath ?? "") ?? "")
                .Select(c => char.IsLetterOrDigit(c) || c == '-' || c == '_' || c == '.' ? c : '_').Take(80).ToArray());
            if (name.Length == 0) name = "world";
            string stem = Path.Combine(directory, name + "-" + DateTime.UtcNow.ToString("yyyyMMdd'T'HHmmssfff'Z'"));
            string path = stem + ".med2";
            for (int i = 1; File.Exists(path); i++) path = stem + "-" + i + ".med2";
            using (var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            { file.Write(legacy, 0, legacy.Length); file.Flush(true); }
            byte[] back = File.ReadAllBytes(path);
            string sha = MediumArchive.Sha256(legacy);
            if (!MediumOwnerPolicy.ExportVerified(legacy, back) || MediumArchive.Sha256(back) != sha)
                throw new IOException("Medium legacy export did not read back equal: " + path);
            host.Info("Medium legacy export written before the switch to APIShared NativeStorage: path=" + path +
                " bytes=" + legacy.Length + " sha256=" + sha + " verified=true.");
            return path;
        }

        // ---- Mission lifecycle and activation ----

        internal void OnStart() { lock (gate) TryActivate(); }
        internal void OnEnd(long session)
        {
            lock (gate)
            {
                if (activeSession == session) { activeSession = 0; ready = false; checkpoint = null; mirror.Clear(); }
                if (pending?.Session == session) pending = null;
            }
        }
        internal void OnBeforeInitialization(long session)
        {
            lock (gate) if (activeSession > 0 && session >= activeSession) { activeSession = 0; ready = false; checkpoint = null; }
        }
        internal void Tick() { if (!enabled) return; lock (gate) TryActivate(); }

        private bool IsSameWorld()
        {
            MissionContext world = api.CurrentMission;
            return activeSession > 0 && world != null && world.SessionId == activeSession && !world.Mode.IsRealMultiplayer && api.IsCurrentWorldReady;
        }

        public bool TryActivate()
        {
            if (!Monitor.IsEntered(gate) || !enabled || api == null || passive != null) return false;
            if (ready)
            {
                if (IsSameWorld()) return true;
                ready = false;
            }
            MissionContext world = api.CurrentMission;
            if (world == null || world.Mode.IsRealMultiplayer) return false;
            if (pending == null && world.StartKind == MissionStartKind.EditorCreated && activeSession != world.SessionId)
            {
                if (!api.TryConfirmCreatedWorld(world, out _)) return false;
                host.State.Clear(); mirror.Clear();
                pending = new Pending { Session = world.SessionId, Actors = new MediumState(), Loaded = true, Reason = "new-editor-world" };
            }
            Pending next = pending;
            if (next == null || !next.Loaded || next.Session != world.SessionId || api.KeepsLoadedRecord) return false;
            if (!next.Published)
            {
                if (next.Import != null)
                {
                    if (!api.TryCommitImport(next.Import, out GoodsTransactionStatus status, out string reason))
                    { Refused("import", reason); return false; }
                    host.Info("Medium legacy stock imported into APIShared NativeStorage: racks=" + next.Shadow.Count + " suits=" +
                        next.ImportedSuits + " status=" + status + " export=" + next.Export + ".");
                }
                else if (!api.TryGetStock(1, out _, out _)) return false; // binds the current storage world
                activeSession = next.Session; next.Published = true;
            }
            if (!api.IsCurrentWorldReady) return false; // another owner's import may still be pending
            RefreshMirror();
            if (next.Shadow != null) CheckShadow(next.Shadow);
            pending = null; ready = true;
            host.Evidence("profile", "subject=medium-storage phase=activated owner=shared reason=" + next.Reason + " session=" + activeSession +
                " racks=" + mirror.Count + " suits=" + mirror.Values.Sum(r => r.Count) + " batches=" + host.State.Batches.Count, false);
            return true;
        }

        // ---- IMediumRackStore over NativeStorage ----

        private bool Observe(RackSpace rack, out NativeStorageSnapshot snapshot)
        {
            return api.TryObserve(rack.Slot, out snapshot, out _) && snapshot.GlobalId == rack.Identity.Global &&
                snapshot.PlayerId == rack.Identity.Owner && snapshot.Pool == NativeStoragePool.Armory;
        }
        private bool Quantity(RackSpace rack, out int quantity)
        {
            quantity = 0;
            return Observe(rack, out NativeStorageSnapshot snapshot) && api.TryGetQuantity(snapshot, out quantity, out _);
        }
        public int Count(RackSpace rack) => TryActivate() && Quantity(rack, out int quantity) ? quantity : 0;
        public int Free(RackSpace rack) => TryActivate() && Observe(rack, out NativeStorageSnapshot snapshot) ? snapshot.Available : 0;
        public int Total(byte owner) => TryActivate() && api.TryGetStock(owner, out GoodsBalance balance, out _) ? balance.Available : 0;
        public void Set(RackSpace rack, int amount) =>
            throw new InvalidOperationException("Shared Medium stock changes only through NativeStorage exchanges.");

        public bool TryChange(RackSpace rack, int delta)
        {
            if (delta == 0 || !TryActivate() || !Observe(rack, out NativeStorageSnapshot snapshot)) return false;
            if (!api.TryGetLastSequence(out long sequence, out string reason) || sequence == long.MaxValue) { Refused("sequence", reason); return false; }
            if (!api.TryExchange(snapshot, sequence + 1, delta, 0, out GoodsTransactionStatus status, out reason) || status != GoodsTransactionStatus.Applied)
            { Refused("exchange", status + " " + reason); return false; }
            Track(rack, delta);
            return true;
        }

        // One batch with its signed gold delta: never a per-rack change beside a separate gold write.
        public bool TryExchange(byte owner, IList<KeyValuePair<RackSpace, int>> plan, int goldDelta, out string reason)
        {
            reason = "";
            if (!TryActivate()) { reason = "Medium shared storage is not ready."; return false; }
            if (plan == null || plan.Count < 1 || plan.Count > 64) { reason = "Medium transaction spans too many Armories."; return false; }
            var changes = new List<NativeStorageChange>(plan.Count);
            foreach (var item in plan)
            {
                if (item.Key.Identity.Owner != owner || item.Value == 0 || !Observe(item.Key, out NativeStorageSnapshot snapshot))
                { reason = "An Armory changed before the trade."; return false; }
                changes.Add(new NativeStorageChange(api.Good, snapshot, item.Value));
            }
            if (!api.TryGetLastSequence(out long sequence, out reason) || sequence == long.MaxValue) { Refused("sequence", reason); reason = "Medium shared storage is busy."; return false; }
            if (!api.TryExchangeBatch(sequence + 1, changes, goldDelta, out GoodsTransactionStatus status, out reason) || status != GoodsTransactionStatus.Applied)
            {
                Refused("trade", status + " " + reason);
                reason = status == GoodsTransactionStatus.InsufficientStock ? (goldDelta < 0 ? "Not enough gold." : "Not enough Medium armor.")
                    : status == GoodsTransactionStatus.CapacityExceeded ? (goldDelta < 0 ? "Not enough Armory space." : "Gold limit reached.")
                    : "Medium trade refused by shared storage.";
                return false;
            }
            foreach (var item in plan) Track(item.Key, item.Value);
            return true;
        }

        // ---- Shadow of the shared racks ----

        private void Track(RackSpace rack, int delta)
        {
            int next;
            if (!Quantity(rack, out next))
                next = Math.Max(0, (mirror.TryGetValue(rack.Slot, out MediumRack row) && row.Identity.Equals(rack.Identity) ? row.Count : 0) + delta);
            if (next <= 0) mirror.Remove(rack.Slot);
            else mirror[rack.Slot] = new MediumRack { Slot = rack.Slot, Identity = rack.Identity, Count = Math.Min(50, next) };
        }

        // Rebuild the shadow from live observations; keep the last value for a store a read could not reach.
        private void RefreshMirror()
        {
            var live = new HashSet<int>();
            foreach (RackSpace rack in host.LiveArmories())
            {
                live.Add(rack.Slot);
                if (!Quantity(rack, out int quantity)) continue;
                if (quantity <= 0) mirror.Remove(rack.Slot);
                else mirror[rack.Slot] = new MediumRack { Slot = rack.Slot, Identity = rack.Identity, Count = Math.Min(50, quantity) };
            }
            foreach (int slot in mirror.Keys.Where(s => !live.Contains(s)).ToArray()) mirror.Remove(slot);
        }

        // The saved shadow against the shared store; a difference is reported, never written.
        private void CheckShadow(List<MediumRack> shadow)
        {
            var live = new Dictionary<int, RackSpace>();
            foreach (RackSpace rack in host.LiveArmories()) live[rack.Slot] = rack;
            int checkedRows = 0, mismatches = 0; string first = "";
            foreach (MediumRack row in shadow)
            {
                if (!live.TryGetValue(row.Slot, out RackSpace rack) || !rack.Identity.Equals(row.Identity)) continue;
                checkedRows++;
                int shared = mirror.TryGetValue(row.Slot, out MediumRack current) ? current.Count : 0;
                if (shared != row.Count) { if (mismatches++ == 0) first = " slot=" + row.Slot + " saved=" + row.Count + " shared=" + shared; }
            }
            foreach (MediumRack current in mirror.Values)
                if (!shadow.Any(r => r.Slot == current.Slot && r.Identity.Equals(current.Identity)))
                { if (mismatches++ == 0) first = " slot=" + current.Slot + " saved=0 shared=" + current.Count; }
            if (mismatches == 0)
                host.Evidence("readback", "subject=medium-storage shadow=match rows=" + checkedRows, false);
            else
                host.Evidence("fault", "subject=medium-storage shadow=mismatch rows=" + checkedRows + " mismatches=" + mismatches + first +
                    " action=report-only", true);
        }

        private void Refused(string what, string reason)
        {
            string line = what + ": " + reason;
            if (line == lastRefusal) return;
            lastRefusal = line;
            host.Warn("Medium shared storage refused " + line);
        }
    }
}
