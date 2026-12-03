using BepInEx.Logging;
using R3;
using SHCDESE.API;
using ByzantineSdk;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using StrongholdStaticPreview;

namespace RangerPrototype
{
    /// <summary>Garrison placement policy; native integration belongs to the Script Extender.</summary>
    public sealed unsafe class NativeRangerPlacement : IDisposable
    {
        private const int Scale = 5;
        private readonly ManualLogSource log;
        private readonly Func<bool> canPlay, canEdit;
        private readonly Func<int, bool> isGarrison, hasLegacyBuildingIdentity;
        private readonly Func<uint, uint> savedUnitOrigin;
        private readonly Action<int, int> onPlaced;
        private readonly ProtectedIdentitySaveCoordinator protectedIdentities;
        private readonly bool createdEditorOnly;
        private readonly Queue<Request> pending = new Queue<Request>();
        private readonly List<IDisposable> lifecycle = new List<IDisposable>();
        private GameBarracksVariantAPI.VariantRegistration variant;
        private bool disposed;
        private int epoch;

        public NativeRangerPlacement(ManualLogSource log, Func<bool> canMutate, Action<int, int> onPlaced,
            Func<bool> canEdit = null, Func<int, bool> isRangerBarracks = null, Func<int, bool> hasLegacyBuildingIdentity = null)
            : this(log, canMutate, onPlaced, canEdit, isRangerBarracks, hasLegacyBuildingIdentity, null) { }

        public NativeRangerPlacement(ManualLogSource log, Func<bool> canMutate, Action<int, int> onPlaced,
            Func<bool> canEdit, Func<int, bool> isRangerBarracks, Func<int, bool> hasLegacyBuildingIdentity, Func<uint, uint> savedUnitOrigin)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            canPlay = canMutate ?? throw new ArgumentNullException(nameof(canMutate));
            this.canEdit = canEdit ?? (() => false); isGarrison = isRangerBarracks ?? throw new ArgumentNullException(nameof(isRangerBarracks));
            this.onPlaced = onPlaced ?? throw new ArgumentNullException(nameof(onPlaced));
            this.hasLegacyBuildingIdentity = hasLegacyBuildingIdentity; this.savedUnitOrigin = savedUnitOrigin;
        }

        // Internal opt-in composition only; the existing public constructors keep
        // their legacy callback contract. The supplied identity predicates must
        // read this same owner. In this mode its exact lease settlement replaces
        // the legacy onPlaced ledger writer, never an additional second write.
        // Only the explicit protected building composition selects this path.
        internal NativeRangerPlacement(ManualLogSource log, Func<bool> canMutate, Action<int, int> onPlaced,
            Func<bool> canEdit, Func<int, bool> isRangerBarracks, Func<int, bool> hasLegacyBuildingIdentity,
            Func<uint, uint> savedUnitOrigin, ProtectedIdentitySaveCoordinator protectedIdentities)
            : this(log, canMutate, onPlaced, canEdit, isRangerBarracks, hasLegacyBuildingIdentity, savedUnitOrigin)
        {
            this.protectedIdentities = protectedIdentities ?? throw new ArgumentNullException(nameof(protectedIdentities));
        }

        internal NativeRangerPlacement(ManualLogSource log, Func<bool> canMutate, Action<int, int> onPlaced,
            Func<bool> canEdit, Func<int, bool> isRangerBarracks, Func<int, bool> hasLegacyBuildingIdentity,
            Func<uint, uint> savedUnitOrigin, ProtectedIdentitySaveCoordinator protectedIdentities, bool createdEditorOnly)
            : this(log, canMutate, onPlaced, canEdit, isRangerBarracks, hasLegacyBuildingIdentity, savedUnitOrigin, protectedIdentities)
        { this.createdEditorOnly = createdEditorOnly; }

        public void Initialize(IntPtr module, ReadOnlySpan<byte> originalImage) => InitializeExistingSdk();

        // Native preparation is owned by the already-ready SDK. The retained
        // public compatibility arguments above were already unused; this internal
        // composition path does not retain/copy an executable image or fake one.
        internal void InitializeExistingSdk()
        {
            if (disposed) throw new ObjectDisposedException(nameof(NativeRangerPlacement));
            if (variant != null) return;
            variant = GameBarracksVariantAPI.RegisterVariant("byzantine:imperial_garrison", isGarrison, savedUnitOrigin);
            lifecycle.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => ResetMap()));
            lifecycle.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => ResetMap()));
            lifecycle.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => ResetMap()));
            GameTimeManagerAPI.Instance.OnTick += OnTick;
            log.LogInfo("Imperial Garrison placement uses Script Extender barracks capability 1.");
        }

        public int GetOrdinaryBarracksId(int player) => GameBarracksVariantAPI.GetOrdinaryBarracksId(player);

        internal bool IsRegisteredOrdinaryOrigin(int global, int player)
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                int id = GetOrdinaryBarracksId(player);
                return id > 0 && GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* b) && b != null &&
                    b->r_GlobalId == unchecked((uint)global) && b->r_AliveState == AliveState.IsAlive && b->r_PlayerIdOwner == player &&
                    b->r_BuildingType == eStructs.STRUCT_BARRACKS_STONE && !isGarrison(id);
            }
        }

        internal bool IsLiveCustomOrigin(int global, int player)
        {
            if (global <= 0 || player < 1 || player > 8 || (hasLegacyBuildingIdentity != null && !hasLegacyBuildingIdentity(global))) return false;
            lock (GameSimulationAPI.SyncRoot)
            {
                var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
                for (int i = 0; i < buildings.Length; i++)
                    if (buildings[i].r_GlobalId == unchecked((uint)global))
                        return buildings[i].r_AliveState == AliveState.IsAlive && buildings[i].r_PlayerIdOwner == player &&
                            buildings[i].r_BuildingType == eStructs.STRUCT_BARRACKS_STONE && isGarrison(i + 1);
                return false;
            }
        }

        public bool CanAfford(int player)
        {
            lock (GameSimulationAPI.SyncRoot)
                return !disposed && variant != null && canPlay() && !GameNetworkAPI.IsMultiplayerGame() &&
                    player == GamePlayerManagerAPI.Instance.GetLocalPlayerId() && GameBarracksVariantAPI.CanAfford(player);
        }

        public bool RequestPlacement(int cursorX, int cursorY, int player)
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                ProtectedIdentitySaveCoordinator.PaidBuildingExpectation paidExpected = null;
                if (protectedIdentities != null && (createdEditorOnly ||
                    !protectedIdentities.TryCapturePaidBuilding(out paidExpected, out _))) return false;
                int x = cursorX - Scale / 2, y = cursorY - Scale / 2;
                if (!CanAfford(player)) {
                    log.LogInfo("Garrison paid placement rejected: player=" + player + " unavailable or unaffordable");
                    return false;
                }
                bool existing = HasBuilding(player);
                if (pending.Count >= 64 || existing) {
                    log.LogInfo("Garrison paid placement rejected: player=" + player + " existing=" + existing + " queued=" + pending.Count);
                    return false;
                }
                if (!InBounds(x,y)) {
                    log.LogInfo("Garrison paid placement rejected: player=" + player + " footprint outside map");
                    return false;
                }
                pending.Enqueue(new Request(x, y, player, GameTileManagerAPI.Instance.GetCurrentMapSize(), epoch, paidExpected));
                log.LogInfo("Garrison paid placement queued: player=" + player + " topLeft=" + x + "," + y + " epoch=" + epoch);
                return true;
            }
        }

        public bool PlaceEditor(int cursorX, int cursorY, int player)
        {
            lock (GameSimulationAPI.SyncRoot)
                return !disposed && variant != null && canEdit() && !HasBuilding(player) &&
                    Execute(cursorX - Scale / 2, cursorY - Scale / 2, player, true, -1);
        }

        private static bool InBounds(int x, int y)
        {
            if (x < 0 || y < 0 || x > 800 - Scale || y > 800 - Scale) return false;
            for (int row = 0; row < Scale; row++) for (int col = 0; col < Scale; col++)
                if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(x + col, y + row)) return false;
            return true;
        }

        private bool HasBuilding(int player)
        {
            var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
            for (int i = 0; i < buildings.Length; i++)
                if (buildings[i].r_PlayerIdOwner == player && buildings[i].r_BuildingType == eStructs.STRUCT_BARRACKS_STONE &&
                    (buildings[i].r_AliveState == AliveState.IsAlive || buildings[i].r_AliveState == AliveState.NeedsInit) && isGarrison(i + 1)) return true;
            return false;
        }

        private void OnTick(int tick)
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                if (disposed || variant == null) return;
                if (!canPlay() || GameNetworkAPI.IsMultiplayerGame()) {
                    if (pending.Count > 0) log.LogInfo("Garrison paid queue cancelled: simulation mode no longer permits placement");
                    pending.Clear(); return;
                }
                for (int i = 0; i < 16 && pending.Count > 0; i++)
                {
                    Request request = pending.Dequeue();
                    if (request.Epoch != epoch || request.MapSize != GameTileManagerAPI.Instance.GetCurrentMapSize() ||
                        !CanAfford(request.Player) || HasBuilding(request.Player)) {
                        log.LogInfo("Garrison queued placement revalidation rejected: tick=" + tick + " player=" + request.Player);
                        continue;
                    }
                    try {
                        if (!ExecuteQueuedPaid(request.X, request.Y, request.Player, tick, request.PaidExpected))
                            log.LogInfo("Garrison native prefab rejected paid placement: tick=" + tick + " player=" + request.Player + " topLeft=" + request.X + "," + request.Y);
                    }
                    catch (Exception ex) { log.LogError("Garrison native placement failed: " + ex); }
                }
            }
        }

        private bool ExecuteQueuedPaid(int x, int y, int player, int tick,
            ProtectedIdentitySaveCoordinator.PaidBuildingExpectation paidExpected)
        {
            if (protectedIdentities != null)
                return ExecuteProtectedCore(x, y, player, false, tick, paidExpected, true);
            return Execute(x, y, player, false, tick);
        }

        private bool Execute(int x, int y, int player, bool editor, int tick)
        {
            if (protectedIdentities != null)
            {
                if (editor) return ExecuteProtected(x, y, player, editor, tick);
                if (!protectedIdentities.TryCapturePaidBuilding(out var expected, out _)) return false;
                return ExecuteProtectedCore(x, y, player, editor, tick, expected, true);
            }
            if (!variant.TryCreateTopLeft(x, y, player, editor, out int id, out uint global)) return false;
            if (global > int.MaxValue) throw new InvalidOperationException("Garrison save format cannot represent this building global ID.");
            onPlaced(id, (int)global);
            log.LogInfo("Garrison native prefab: tick=" + tick + " building=" + id + "/" + global + " topLeft=" + x + "," + y);
            return true;
        }

        private bool ExecuteProtected(int x, int y, int player, bool editor, int tick) =>
            ExecuteProtectedCore(x, y, player, editor, tick, null, false);

        private bool ExecuteProtectedCore(int x, int y, int player, bool editor, int tick,
            ProtectedIdentitySaveCoordinator.PaidBuildingExpectation paidExpected, bool requirePaidExpectation)
        {
            // All existing editor/queued-tick policy and the SDK's placement and
            // payment decisions remain upstream/inside the same call. Only the
            // identity capacity and terminal settlement are added here.
            ProtectedIdentitySaveCoordinator.EditorBuildingExpectation expected = null;
            string expectationReason;
            if (createdEditorOnly && (!editor ||
                !protectedIdentities.TryCaptureCreatedEditorBuilding(out expected, out expectationReason))) return false;
            if (requirePaidExpectation && (editor || paidExpected == null)) return false;
            var attempt = new BarracksCreationAttempt();
            ProtectedIdentityState.BuildingPlacementLease lease = null;
            string reason = string.Empty;
            bool accepted = false, settled = true;
            int id = 0; uint global = 0;
            Exception originalFailure = null;
            try
            {
                accepted = variant.TryCreateTopLeftWithAdmission(x, y, player, editor,
                    () => createdEditorOnly
                        ? protectedIdentities.TryReserveCreatedEditorBuilding(expected, attempt, out lease, out reason)
                        : requirePaidExpectation
                            ? protectedIdentities.TryReservePaidBuilding(paidExpected, attempt, out lease, out reason)
                            : protectedIdentities.TryReserveBuildingPlacement(attempt, out lease, out reason),
                    attempt, out id, out global);
            }
            catch (Exception error) { originalFailure = error; throw; }
            finally
            {
                if (lease != null)
                {
                    try { settled = protectedIdentities.TrySettleBuildingPlacement(lease, attempt, out reason); }
                    catch (Exception)
                    {
                        settled = false;
                        reason = "settlement threw";
                        // Never replace the SDK exception whose copied witness is
                        // being settled. A standalone settlement error still propagates.
                        if (originalFailure == null) { ReportPendingSettlement(attempt, reason); throw; }
                    }
                    if (!settled) ReportPendingSettlement(attempt, reason);
                }
            }
            if (!accepted || !settled) return false;
            if (lease == null)
                throw new InvalidOperationException("The SDK accepted protected placement without an identity admission.");
            // The coordinator accepted only a representable confirmed witness.
            // Retain the old out-domain assertion and normal success diagnostic.
            if (global > int.MaxValue) throw new InvalidOperationException("Garrison save format cannot represent this building global ID.");
            log.LogInfo("Garrison native prefab: tick=" + tick + " building=" + id + "/" + global + " topLeft=" + x + "," + y);
            return true;
        }

        private void ReportPendingSettlement(BarracksCreationAttempt attempt, string reason)
        {
            // Diagnostics must not erase an original native/SDK failure. No
            // cancellation, retry, ledger fallback or success is inferred here.
            try { log.LogError("Garrison identity settlement pending: outcome=" + attempt.Outcome +
                " prefabAttempted=" + attempt.PrefabCallAttempted + " reason=" + reason); }
            catch { }
        }

        private void ResetMap() { lock (GameSimulationAPI.SyncRoot) { epoch++; pending.Clear(); } }
        public void ClearPending() { lock (GameSimulationAPI.SyncRoot) pending.Clear(); }
        public void Dispose()
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                if (disposed) return; disposed = true;
                if (variant != null) GameTimeManagerAPI.Instance.OnTick -= OnTick;
                foreach (IDisposable subscription in lifecycle) subscription.Dispose();
                lifecycle.Clear(); pending.Clear(); variant?.Dispose(); variant = null;
            }
        }
        private sealed class Request
        {
            internal readonly int X, Y, Player, MapSize, Epoch;
            internal readonly ProtectedIdentitySaveCoordinator.PaidBuildingExpectation PaidExpected;
            internal Request(int x, int y, int player, int size, int mapEpoch,
                ProtectedIdentitySaveCoordinator.PaidBuildingExpectation paidExpected)
            { X = x; Y = y; Player = player; MapSize = size; Epoch = mapEpoch; PaidExpected = paidExpected; }
        }
    }
}
