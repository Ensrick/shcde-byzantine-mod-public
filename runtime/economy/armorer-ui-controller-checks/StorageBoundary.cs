using System;
using System.Collections.Generic;
using System.Threading;
using APIShared;
using APIShared.Economy;
using APIShared.Goods;
using APIShared.Savegames;

namespace ConsumerControllerFixture
{
    // Explicit test boundary for the native monitor/world/authority backend. The real
    // CargoEngine still prepares, validates, commits, journals and refuses publication.
    // This object is never registered as a framework or native capability.
    internal sealed unsafe class EngineBoundary : IGoodsWalletBackend
    {
        internal readonly object Gate = new object();
        internal readonly object CurrentWorld;
        internal bool Allowed = true;
        internal int GoldLookups, AuthorityReads, RefuseAtAuthorityRead;
        internal EngineBoundary(object world) { CurrentWorld = world; }
        public bool IsReady => true;
        public object EngineMonitor => Gate;
        public object World => CurrentWorld;
        public bool HasAuthorityContext => Allowed && ++AuthorityReads != RefuseAtAuthorityRead;
        public bool TryGetGoldCell(int player, out int* cell)
        { cell = null; GoldLookups++; throw new InvalidOperationException("Cargo loss must never resolve or refund gold."); }
    }

    // Only the original's origin/admission receipt is a test boundary. Its typed
    // additions execute through the real NativeStorageState.TryImport below.
    internal sealed class ImportBoundary
    {
        internal readonly NativeStorageState.Row[] Rows = Array.Empty<NativeStorageState.Row>();
        internal readonly NativeStorageState.CargoLot[] Lots;
        internal readonly byte[] Intent = new byte[32];
        internal ImportBoundary(NativeStorageState.CargoLot[] lots) { Lots = lots; Intent[0] = 19; }
    }

    internal sealed class StorageBoundary
    {
        internal readonly EngineBoundary Backend;
        internal readonly NativeStoredGood Good;
        internal readonly NativeStorageCargoEngine CargoEngine;
        internal readonly ImportBoundary Import;
        internal readonly CustomGoodId OtherGood = new CustomGoodId("second.import.owner", "other-output");
        internal NativeStorageState State = new NativeStorageState();
        internal bool Published, OtherOwnerPublished;
        internal int ImportCalls, DiscardCalls, SuccessfulDiscards;
        internal StorageBoundary(EngineBoundary backend, NativeStoredGood good, ImportBoundary import)
        {
            Backend = backend; Good = good; Import = import;
            CargoEngine = new NativeStorageCargoEngine(backend);
            Need(State.TryRegister(good.Key, good.Kind, out string reason), reason);
            Need(State.TryRegister(OtherGood, StoragePool.Armory, out reason), reason);
        }
        // Models the runtime's other-owner pending barrier only. There is no claim
        // that a real native world or critical save owner has been admitted.
        public bool IsCurrentWorldReady => Published && OtherOwnerPublished;
        public bool TryCommitImport(ImportBoundary plan, out GoodsTransactionStatus status, out string reason)
        {
            ImportCalls++;
            status = GoodsTransactionStatus.InvalidRequest;
            if (!Monitor.IsEntered(Backend.Gate) || !ReferenceEquals(plan, Import))
            { reason = "Not this fixture's protected import."; return false; }
            if (Published) { status = GoodsTransactionStatus.AlreadyApplied; reason = ""; return true; }
            if (!State.TryImport(Good.OwnerGuid, plan.Rows, plan.Lots, plan.Intent, null, out var next, out reason)) return false;
            State = next; Published = true; status = GoodsTransactionStatus.Applied; return true;
        }
        internal void CompleteOtherOwner()
        {
            Need(Monitor.IsEntered(Backend.Gate), "The second import must hold the engine boundary.");
            Need(Published && !OtherOwnerPublished, "The first complete original must already be published once.");
            var lots = new[] { new NativeStorageState.CargoLot(OtherGood, 1, 1, StoragePool.Armory, 3, 3, default) };
            var intent = new byte[32]; intent[0] = 20;
            Need(State.TryImport(OtherGood.OwnerGuid, Array.Empty<NativeStorageState.Row>(), lots, intent, null,
                out var next, out string reason), reason);
            State = next; OtherOwnerPublished = true;
        }
        public bool TryGetCargo(long sequence, out NativeCargoSnapshot snapshot, out string reason)
        {
            snapshot = default;
            if (!Monitor.IsEntered(Backend.Gate) || !IsCurrentWorldReady || !State.TryGetCargo(Good.OwnerGuid, sequence, out var lot))
            { reason = "Cargo is not visible before the modeled full cohort boundary."; return false; }
            snapshot = new NativeCargoSnapshot(Backend.CurrentWorld, lot); reason = ""; return true;
        }
        public bool TryGetLastCargoSequence(out long sequence, out string reason)
        {
            sequence = 0;
            if (!Monitor.IsEntered(Backend.Gate) || !IsCurrentWorldReady) { reason = "Cohort not ready."; return false; }
            sequence = State.GetLastCargoSequence(Good.OwnerGuid); reason = ""; return true;
        }
        public bool TryDiscardCargo(NativeCargoSnapshot expected, out NativeCargoSnapshot snapshot,
            out GoodsTransactionStatus status, out string reason)
        {
            DiscardCalls++; snapshot = default; status = GoodsTransactionStatus.InvalidRequest;
            if (!IsCurrentWorldReady || !ReferenceEquals(expected.World, Backend.CurrentWorld))
            { reason = "Wrong fixture world/cohort."; return false; }
            if (!CargoEngine.TryDiscard(State, Good.OwnerGuid, expected.Value, Backend.CurrentWorld, true,
                out var next, out status, out reason)) return false;
            snapshot = new NativeCargoSnapshot(Backend.CurrentWorld, next); SuccessfulDiscards++; return true;
        }

        // The constructor and other consumer operations are intentionally outside this
        // controller fixture. Unexpected calls fail instead of fabricating success.
        public static implicit operator StorageBoundary(APIShared.Economy.NativeStorageClient ignored) =>
            throw new NotSupportedException("Startup registration is outside this fixture.");
        public bool TryRegisterGood(string id, NativeStoragePool pool, out NativeStoredGood good, out string reason) =>
            throw new NotSupportedException();
        public bool TryPrepareImport(CriticalSaveParticipant participant, VersionedSaveLoad load,
            IReadOnlyList<NativeStorageImportAllocation> rows, IReadOnlyList<NativeStorageImportCargo> cargo,
            out ImportBoundary plan, out string reason) => throw new NotSupportedException();
        public bool TryObserve(int slot, out NativeStorageSnapshot snapshot, out string reason) => throw new NotSupportedException();
        public bool TryExchangeBatch(long sequence, IReadOnlyList<NativeStorageChange> changes, int goldDelta,
            out GoodsTransactionStatus status, out string reason) => throw new NotSupportedException();
        private static void Need(bool condition, string message)
        { if (!condition) throw new InvalidOperationException(message); }
    }
}
