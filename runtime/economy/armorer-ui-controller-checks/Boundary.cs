using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using APIShared;
using APIShared.Economy;
using APIShared.GameModes;
using APIShared.Goods;
using APIShared.Savegames;
using ByzantineArmorerUI;

namespace MediumControllerChecks
{
    // One native world: live Armory probes, eight native gold cells and the engine monitor. Only these
    // native reads are doubled; storage state, ledgers, exchange, batch, import and reconciliation run
    // through APIShared's real internal engines (develop d2c9e9f, friend assembly APISharedTests).
    internal sealed unsafe class Storage : IMediumStorageApi, IGoodsWalletBackend, IDisposable
    {
        internal const string Owner = "ByzantineArmorerUI";
        internal readonly object Gate = new object();
        internal object NativeWorld = new object();
        internal readonly Dictionary<int, NativeStorageProbe> Stores = new Dictionary<int, NativeStorageProbe>();
        internal readonly int* Gold = (int*)Marshal.AllocHGlobal(sizeof(int) * 9);
        internal NativeStorageState State = new NativeStorageState();
        internal readonly NativeStorageExchangeEngine Engine;
        internal Missions Missions = new Missions();
        internal VersionedSaveDataHandle Handle;
        internal CriticalSaveParticipant Participant;
        internal bool WorldReady = true;
        internal NativeStorageImportPlan Committed;
        internal int ImportPrepares, ImportCommits, Exchanges, Batches;
        public NativeStoredGood Good { get; }

        internal Storage()
        {
            Good = new NativeStoredGood(new CustomGoodId(Owner, MediumSharedBootGood), StoragePool.Armory);
            Need(State.TryRegister(Good.Key, StoragePool.Armory, out string reason), reason);
            Engine = new NativeStorageExchangeEngine(this);
            for (int i = 0; i < 9; i++) Gold[i] = 0;
        }
        internal const string MediumSharedBootGood = "medium-armor"; // MediumSharedBoot.GoodId (production file not linked)
        public void Dispose() => Marshal.FreeHGlobal((IntPtr)Gold);

        internal void AddArmory(int slot, uint global, int player, int native) =>
            Stores[slot] = new NativeStorageProbe(true, slot, global, player, StoragePool.Armory, native, 50);
        internal void Capture(int slot, int player)
        { var p = Stores[slot]; Stores[slot] = new NativeStorageProbe(true, slot, p.GlobalId, player, p.Kind, p.NativeUsed, p.Capacity); }
        internal NativeStorageProbe Read(int slot) => Stores.TryGetValue(slot, out NativeStorageProbe probe) ? probe : default;
        // A new native world (load): old snapshots no longer authorize anything.
        internal void NewWorld(NativeStorageState restored) { NativeWorld = new object(); State = restored; Committed = null; WorldReady = true; Missions = new Missions(); }

        // IGoodsWalletBackend: the exchange engines' native wallet and authority boundary.
        public bool IsReady => true;
        public object EngineMonitor => Gate;
        public object World => NativeWorld;
        public bool HasAuthorityContext => true;
        public bool TryGetGoldCell(int player, out int* cell) { cell = player >= 1 && player <= 8 ? Gold + player : null; return cell != null; }

        // IMediumStorageApi, mirroring NativeStorageRuntime's public entry points (NativeStorageRuntime.cs,
        // NativeStorageRuntime.Batch.cs, NativeStorageRuntime.Import.cs) minus native hooks and admission.
        public bool IsCurrentWorldReady => WorldReady;
        public bool KeepsLoadedRecord => Handle.KeepsLoadedRecord;
        public MissionContext CurrentMission => Missions.Current;
        public bool TryObserve(int slot, out NativeStorageSnapshot snapshot, out string reason)
        {
            snapshot = default;
            if (!Monitor.IsEntered(Gate) || !WorldReady) { reason = "engine monitor and ready world required"; return false; }
            NativeStorageProbe probe = Read(slot);
            if (!probe.IsLive) { reason = "not a live storage"; return false; }
            snapshot = new NativeStorageSnapshot(NativeWorld, probe, State.GetOccupied(probe.Slot, probe.GlobalId, probe.PlayerId, probe.Kind));
            reason = ""; return true;
        }
        public bool TryGetQuantity(NativeStorageSnapshot snapshot, out int quantity, out string reason)
        {
            quantity = 0;
            if (!Monitor.IsEntered(Gate) || !WorldReady || !ReferenceEquals(snapshot.World, NativeWorld)) { reason = "another world"; return false; }
            NativeStorageProbe prior = snapshot.Probe, current = Read(snapshot.BuildingId);
            if (!prior.IsLive || !current.IsLive || prior.GlobalId != current.GlobalId || prior.PlayerId != current.PlayerId || prior.Kind != current.Kind)
            { reason = "destroyed, reused or captured"; return false; }
            return State.TryGetQuantity(Good.Key, current, out quantity, out reason);
        }
        public bool TryGetStock(int player, out GoodsBalance balance, out string reason)
        {
            balance = default;
            if (!Monitor.IsEntered(Gate) || !WorldReady) { reason = "not ready"; return false; }
            if (!State.TryGetBalance(Good.Key, player, out balance)) { reason = "unavailable"; return false; }
            reason = ""; return true;
        }
        public bool TryGetLastSequence(out long sequence, out string reason)
        {
            sequence = 0;
            if (!Monitor.IsEntered(Gate) || !WorldReady || !Reconcile(out reason)) { reason = "not ready"; return false; }
            sequence = State.GetLastSequence(Owner); reason = ""; return true;
        }
        public bool TryExchange(NativeStorageSnapshot snapshot, long sequence, int quantityDelta, int goldDelta,
            out GoodsTransactionStatus status, out string reason)
        {
            status = GoodsTransactionStatus.InvalidRequest; Exchanges++;
            if (!WorldReady || !ReferenceEquals(snapshot.World, NativeWorld)) { reason = "another world"; return false; }
            if (Engine.ProbeExchangeReceipt(State, Good.Key, snapshot, sequence, quantityDelta, goldDelta, out status, out reason))
                return status == GoodsTransactionStatus.AlreadyApplied;
            if (!Reconcile(out reason)) return false;
            return Engine.TryExchange(State, Good.Key, snapshot, Read(snapshot.BuildingId), sequence, quantityDelta, goldDelta, out status, out reason);
        }
        public bool TryExchangeBatch(long sequence, IReadOnlyList<NativeStorageChange> changes, int goldDelta,
            out GoodsTransactionStatus status, out string reason)
        {
            status = GoodsTransactionStatus.InvalidRequest; Batches++;
            if (!WorldReady) { reason = "not ready"; return false; }
            var rows = new NativeStorageBatchRow[changes.Count];
            for (int i = 0; i < rows.Length; i++)
            {
                NativeStorageChange change = changes[i];
                if (!ReferenceEquals(change.Good, Good) || !ReferenceEquals(change.Storage.World, NativeWorld) || !change.Storage.Probe.IsLive)
                { reason = "foreign handle or world"; return false; }
                rows[i] = new NativeStorageBatchRow(Good.Key, change.Storage.Probe, change.QuantityDelta);
            }
            if (!NativeStorageBatch.TryCreate(Owner, NativeWorld, rows, goldDelta, out NativeStorageBatch batch, out reason)) return false;
            if (Engine.ProbeBatchReceipt(State, batch, sequence, out status, out reason)) return status == GoodsTransactionStatus.AlreadyApplied;
            if (!Reconcile(out reason)) return false;
            NativeStorageProbe[] probes = NativeStorageExchangeEngine.ReadBatchProbes(batch, Read);
            return Engine.TryExchangeBatch(State, batch, probes, sequence, Read, out status, out reason);
        }
        // Loss maintenance: destroyed, reused or captured stores lose their virtual rows (real Reconcile).
        internal bool Reconcile(out string reason)
        {
            if (!State.Reconcile(Read, out NativeStorageState next, out reason)) return false;
            State = next; return true;
        }
        public bool TryReadPreparedProtection(VersionedSaveLoad load, out bool protectedRecord, out string reason) =>
            Participant.TryReadPreparedProtection(load, out protectedRecord, out reason);
        // NativeStorageRuntime.Import.cs:47-120: the exact active Prepared receiver of an unprotected original.
        public bool TryPrepareImport(VersionedSaveLoad load, IReadOnlyList<NativeStorageImportAllocation> rows,
            out NativeStorageImportPlan plan, out string reason)
        {
            plan = null; ImportPrepares++;
            if (!Participant.RequiresNativeStorage || load.Status != VersionedSaveLoadStatus.Restored || load.MissionSessionId <= 0 ||
                !Participant.TryGetPreparedOrigin(Owner, load, out VersionedSavePreparedOrigin origin, out reason))
            { reason = "Only the exact readable associated Prepared record can stage an import."; return false; }
            if (!origin.HasRecord || !Participant.Registry.TryReadCriticalPreparedMarker(Participant.CriticalSource, origin, out _, out bool protectedRecord, out reason) || protectedRecord)
            { reason = "A protected, unavailable or absent original must not import legacy stock again."; return false; }
            var copy = new NativeStorageState.Row[rows.Count];
            for (int i = 0; i < copy.Length; i++)
            {
                NativeStorageImportAllocation r = rows[i];
                if (!ReferenceEquals(r.Good, Good) || r.Quantity <= 0) { reason = "bad row"; return false; }
                copy[i] = new NativeStorageState.Row(Good.Key, r.BuildingId, r.BuildingGlobalId, r.PlayerId, StoragePool.Armory, r.Quantity);
            }
            byte[] intent;
            using (var sha = SHA256.Create())
                intent = sha.ComputeHash(copy.SelectMany(r => BitConverter.GetBytes(r.Slot).Concat(BitConverter.GetBytes(r.GlobalId)).Concat(BitConverter.GetBytes(r.Quantity))).ToArray());
            plan = new NativeStorageImportPlan(Participant, origin, load.MissionSessionId, copy, Array.Empty<NativeStorageState.CargoLot>(), intent,
                Array.Empty<NativeStorageImportCargo>());
            WorldReady = false; // the pending-import barrier: storage stays passive until commit
            reason = ""; return true;
        }
        public bool TryCommitImport(NativeStorageImportPlan plan, out GoodsTransactionStatus status, out string reason)
        {
            status = GoodsTransactionStatus.InvalidRequest; ImportCommits++;
            if (!Monitor.IsEntered(Gate)) { reason = "engine monitor required"; return false; }
            if (ReferenceEquals(Committed, plan)) { status = GoodsTransactionStatus.AlreadyApplied; reason = ""; return true; }
            if (!State.TryImport(Owner, plan.Rows, plan.Lots, plan.Intent, Read, out NativeStorageState next, out reason)) return false;
            State = next; Committed = plan; WorldReady = true; status = GoodsTransactionStatus.Applied; return true;
        }
        public bool TryConfirmCreatedWorld(MissionContext world, out string reason) { reason = ""; return true; }
        private static void Need(bool value, string message) { if (!value) throw new InvalidOperationException(message); }
    }

    // MissionLifecycleState is APIShared's real current-context owner; only the start is driven here.
    internal sealed class Missions : IMissionLifecycleCapability
    {
        internal readonly MissionLifecycleState State = new MissionLifecycleState(error => { throw error; });
        public MissionContext Current => State.Current;
        internal Missions(MissionStartKind kind = MissionStartKind.LoadedSave)
        {
            var mode = new GameModeSnapshot(false, false, false, false, false, false, true, false, false,
                false, false, 0, 0, 0, 0, 0, 0, 0, 0, 0, GameModeKind.CustomGame,
                GameModeLaunchVariant.Standard, 0, 0, 0, 0, 0, false);
            var seed = new MissionContext(0, kind, mode, "fixture.sav", "fixture", false);
            long session = State.Begin(seed); State.CompleteNativeLoad(session, true); State.Ready(session, seed);
        }
        public bool TryRegisterObserver(string id, Action<MissionLifecycleNotification> start,
            Action<MissionLifecycleNotification> end, Action<MissionLifecycleNotification> initialization,
            out NativeCapabilityDiagnostic diagnostic) => throw new NotSupportedException("Observers are driven directly by the checks.");
    }

    internal sealed class Host : IMediumSharedHost
    {
        private readonly Storage storage;
        internal readonly List<string> Lines = new List<string>();
        internal bool InWorkerFrame;
        internal Host(Storage storage, string exportDirectory) { this.storage = storage; ExportDirectory = exportDirectory; }
        public object Gate => storage.Gate;
        public MediumState State { get; } = new MediumState();
        public string ExportDirectory { get; set; }
        public IEnumerable<RackSpace> LiveArmories() => storage.Stores.Values.Where(p => p.IsLive).OrderBy(p => p.Slot)
            .Select(p => new RackSpace(p.Slot, new ArmorerIdentity(p.GlobalId, (byte)p.PlayerId), p.NativeUsed)).ToList();
        public bool CanCheckpoint() => !InWorkerFrame;
        public void Info(string line) => Lines.Add("INFO " + line);
        public void Warn(string line) => Lines.Add("WARN " + line);
        public void Evidence(string kind, string text, bool warn) => Lines.Add((warn ? "WARN " : "INFO ") + "BZSTAT schema=1 kind=" + kind + " " + text);
        internal int Count(string fragment) => Lines.Count(l => l.Contains(fragment));
    }
}
