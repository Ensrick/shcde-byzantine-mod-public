using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using BepInEx.Logging;
using ByzantineSdk;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineOrdnance
{
    internal sealed unsafe partial class OrdnanceRuntime : IDisposable
    {
        internal const string SaveKey = "ByzantineOrdnance.ImperialArsenal.v1";
        internal const eStructs Carrier = eStructs.STRUCT_OIL_SMELTER;
        internal const eMappers Mapper = eMappers.MAPPER_OIL_SMELTER;
        private readonly ManualLogSource log;
        internal readonly SupplyLedger Ledger = new SupplyLedger();
        private SupplyIdentityBridge identity;
        private readonly Stack<Click> clicks = new Stack<Click>();
        private readonly Dictionary<int, Soldier> beforeShot = new Dictionary<int, Soldier>();
        private readonly Dictionary<uint, PendingRefill> refill = new Dictionary<uint, PendingRefill>();
        private readonly Dictionary<uint, long> fuelReservations = new Dictionary<uint, long>();
        private readonly Dictionary<int, uint> beforeDelete = new Dictionary<int, uint>();
        private readonly HashSet<int> uncertainPayments = new HashSet<int>();
        private readonly Action<int> tickHandler;
        private bool initialized, arming, armed, planning;
        private long tick, releaseSequence;
        private int notes;
        private sealed class Click { internal HashSet<uint> Before; internal int Owner, X, Y, Size; internal bool Eligible; }
        private sealed class PendingRefill { internal uint Depot; internal int Slot, Owner; internal long Since; }
        // Publish this owner before Initialize so failed rollback remains retryable.
        internal OrdnanceRuntime(ManualLogSource log)
        {
            this.log = log;
            tickHandler = OnTick;
        }
        internal void Initialize(IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            if (initialized || disposed) throw new InvalidOperationException("Arsenal owner cannot be initialized again.");
            initialized = true;
            try
            {
                if (!GameMapperAPI.IsAvailable || !GameBuildingUIAPI.IsAvailable) throw new InvalidOperationException("SDK mapper/building UI unavailable.");
                identity = new SupplyIdentityBridge();
                // The sole unnamed field is guarded by its actual interop offset/type AND the native Skirmisher body.
                CooldownContract.Require(imageBase, image);
                Type api = Type.GetType("ByzantineUnits.ByzantineSupplyApi, ByzantineUnits", true);
                if (api.GetField("CapabilityVersion")?.GetRawConstantValue() is not int cap || cap != 1) throw new InvalidOperationException("Supply bridge v1 missing.");
                if (api.GetProperty("FireBackendAvailable")?.PropertyType != typeof(bool) || !(bool)api.GetProperty("FireBackendAvailable").GetValue(null))
                    throw new InvalidOperationException("Fire Siphoner stream backend has not initialized; fuel logistics cannot activate over native grenades.");
                MethodInfo register = api.GetMethod("Register", BindingFlags.Public | BindingFlags.Static, null,
                    new[] { typeof(Func<int, uint, bool>), typeof(Func<int, uint, bool>), typeof(Action<int, uint>) }, null);
                if (register?.ReturnType != typeof(IDisposable)) throw new InvalidOperationException("Supply registration ABI mismatch.");
                subscriptions.Add((IDisposable)register.Invoke(null, new object[] { (Func<int, uint, bool>)MayFire,
                    (Func<int, uint, bool>)SpendFire, (Action<int, uint>)RefundFire }));
                var save = ModSaveDataAPI.Instance;
                if (!save.RegisterModDataHandler(SaveKey, _ => { lock (GameSimulationAPI.SyncRoot) return Ledger.Save(); },
                    (data, _) => { lock (GameSimulationAPI.SyncRoot) LoadSavedData(data); },
                    () => { lock (GameSimulationAPI.SyncRoot) ClearSavedData(); }))
                    throw new InvalidOperationException("Arsenal save key already registered.");
                unregisterSave = () => save.UnregisterModDataHandler(SaveKey);
                subscriptions.Add(GameMapperAPI.OnStarted.Observable.Subscribe(OnStarted));
                subscriptions.Add(GameMapperAPI.OnPlacement.Observable.Subscribe(OnPlacement));
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(OnProjectile));
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileDelete.Observable.Subscribe(OnDelete));
                subscriptions.Add(UnitR3EventHooks.OnUnitAIStateChange.Observable.Subscribe(OnState));
                subscriptions.Add(UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(OnMove));
                var time = GameTimeManagerAPI.Instance;
                if (time == null) throw new InvalidOperationException("Arsenal tick publisher unavailable.");
                // Retain the exact publisher before subscribing, including a partial add failure.
                detachTick = () => time.OnTick -= tickHandler;
                time.OnTick += tickHandler;
                ui = new ArsenalUi(this);
                Note("initialized: saved exact Arsenal/Vanguard/Siphoner identities, native mapper, 3 javelins / 6 fuel bursts, arrival-only refill. Candidate live QA remains pending.");
            }
            catch { CleanupAfterInitializationFailure(); throw; }
        }
        internal bool Enabled => !disposed && identity != null && identity.Ready && !GameNetworkAPI.IsMultiplayerGame();
        internal bool BeginPlacement()
        {
            if (!Enabled) return false;
            arming = true;
            try { return GameMapperAPI.BeginPlacement(Mapper); }
            finally { arming = false; }
        }
        private void OnStarted(MapperStartedEventArgs a) { if (!disposed) armed = arming && a.Mapper == (int)Mapper && a.Result >= 0; }
        private void OnPlacement(MapperPlacementEventArgs a)
        {
            if (disposed) return;
            lock (GameSimulationAPI.SyncRoot)
            {
                if (a.Phase == EventHookPhase.Pre)
                {
                    // A stack frame for every callback, including unrelated/nested placements.
                    var c = new Click { Eligible = armed && Enabled && a.Mapper == (int)Mapper && a.IsCommittedClick && !a.SkipOriginal };
                    if (c.Eligible)
                    {
                        c.Before = new HashSet<uint>(GameBuildingManagerAPI.Instance.GetBuildingsAsSpan().ToArray().Where(b => b.r_GlobalId > 0).Select(b => b.r_GlobalId));
                        c.Owner = a.PlayerId; c.X = a.CursorTileX - a.Size / 2; c.Y = a.CursorTileY - a.Size / 2; c.Size = a.Size;
                    }
                    clicks.Push(c); return;
                }
                if (a.Phase != EventHookPhase.Post || clicks.Count == 0) return;
                Click done = clicks.Pop(); if (!done.Eligible) return;
                var matches = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan().ToArray().Where(b => b.r_GlobalId > 0 &&
                    !done.Before.Contains(b.r_GlobalId) && b.r_BuildingType == Carrier && b.r_PlayerIdOwner == done.Owner &&
                    b.r_TilePositionXBegin == done.X && b.r_TilePositionYBegin == done.Y && b.r_OccupyTileGridSize == done.Size &&
                    (b.r_AliveState == AliveState.IsAlive || b.r_AliveState == AliveState.NeedsInit)).ToArray();
                if (matches.Length == 1 && Ledger.TagDepot(matches[0].r_GlobalId)) Note("placed global=" + matches[0].r_GlobalId + " owner=" + done.Owner);
                else Note("placement identity refused: matching new buildings=" + matches.Length + "; ordinary Oil Smelters unchanged.");
            }
        }
        internal bool TryDepot(int slot, out GameBuilding* b)
        {
            b = null;
            return Enabled && GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out b) && b != null &&
                b->r_BuildingType == Carrier && b->r_AliveState == AliveState.IsAlive && Ledger.IsDepot(b->r_GlobalId);
        }
        internal bool Read(int slot, out Soldier s, out StockView stock)
        {
            lock (GameSimulationAPI.SyncRoot)
            { s = default; stock = default; return Enabled && identity.Read(slot, out s, out _) && Ledger.Observe(s) && Ledger.Read(s, out stock); }
        }
        internal int[] Selected()
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                if (!Enabled) return Array.Empty<int>();
                var ids = new List<int>(); var all = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                for (int i = 0; i < all.Length; i++) if (all[i].r_UnitSelected != 0 && all[i].r_ControllableForPlayerId == GamePlayerManagerAPI.Instance.GetLocalPlayerId() && identity.Read(i + 1, out _, out _)) ids.Add(i + 1);
                return ids.ToArray();
            }
        }
        internal void SetHold(bool held)
        {
            lock (GameSimulationAPI.SyncRoot) foreach (int id in Selected()) if (identity.Read(id, out Soldier s, out _)) { Ledger.Observe(s); Ledger.Hold(s, held); }
        }
        internal void OrderRefill(int depotSlot, int[] selected = null)
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                if (!TryDepot(depotSlot, out GameBuilding* b)) return;
                foreach (int id in selected ?? Selected())
                {
                    if (!identity.Read(id, out Soldier s, out _) || s.Owner != b->r_PlayerIdOwner) continue;
                    Ledger.Observe(s);
                    if (!Ledger.Read(s, out StockView stock) || stock.Count == stock.Capacity) continue;
                    var request = new PendingRefill { Slot = id, Owner = s.Owner, Depot = b->r_GlobalId, Since = tick };
                    refill[s.Global] = request;
                    // Named SE wrapper preserves other subscribers. No private native move trampoline.
                    planning = true;
                    try { GameUnitManagerAPI.Instance.MoveToTile(id, b->r_TileAccessPositionX, b->r_TileAccessPositionY); }
                    finally { planning = false; }
                }
            }
        }
        internal void OrderNearestRefill()
        {
            lock (GameSimulationAPI.SyncRoot)
                foreach (int id in Selected())
                {
                    if (!identity.Read(id, out Soldier s, out GameUnit* u)) continue;
                    int nearest = 0; long minimum = long.MaxValue;
                    var all = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
                    for (int i = 0; i < all.Length; i++)
                        if (TryDepot(i + 1, out GameBuilding* b) && b->r_PlayerIdOwner == s.Owner)
                        {
                            long dx = u->r_CurrentTilePositionX - b->r_TileAccessPositionX, dy = u->r_CurrentTilePositionY - b->r_TileAccessPositionY;
                            long distance = dx * dx + dy * dy;
                            if (distance < minimum) { minimum = distance; nearest = i + 1; }
                        }
                    if (nearest > 0) OrderRefill(nearest, new[] { id });
                }
        }
        private void OnMove(UnitMoveHereEventArgs a)
        {
            if (a.Phase != EventHookPhase.Pre || planning || !Enabled) return;
            lock (GameSimulationAPI.SyncRoot) if (identity.Read(a.UnitId, out Soldier s, out _)) refill.Remove(s.Global);
        }
        private bool MayFire(int slot, uint global)
        {
            lock (GameSimulationAPI.SyncRoot)
                return Enabled && identity.Read(slot, out Soldier s, out _) && s.Global == global && s.Kind == SupplyKind.Fuel &&
                    Ledger.Observe(s) && Ledger.Read(s, out StockView stock) && stock.MayRelease && !refill.ContainsKey(global);
        }
        private bool SpendFire(int slot, uint global)
        {
            lock (GameSimulationAPI.SyncRoot)
            {
                if (!MayFire(slot, global) || !identity.Read(slot, out Soldier s, out _)) return false;
                long sequence = ++releaseSequence;
                if (!Ledger.CommitFuel(s, sequence)) return false;
                fuelReservations[global] = sequence; Note("fuel release global=" + global + " sequence=" + sequence); return true;
            }
        }
        private void RefundFire(int slot, uint global)
        {
            if (disposed) return;
            lock (GameSimulationAPI.SyncRoot)
                if (identity.Read(slot, out Soldier s, out _) && s.Global == global && fuelReservations.TryGetValue(global, out long seq))
                { Ledger.RefundRejectedFuel(s, seq); fuelReservations.Remove(global); }
        }
        private void OnState(UnitAIStateEventArgs a)
        {
            if (a.Phase != EventHookPhase.Pre || !Enabled || (a.State != 4 && a.State != 5 && a.State != 6)) return;
            lock (GameSimulationAPI.SyncRoot)
                if (identity.Read(a.UnitId, out Soldier s, out _) && Ledger.Observe(s) && Ledger.Read(s, out StockView stock) &&
                    (!stock.MayRelease || refill.ContainsKey(s.Global))) { a.State = 11; }
        }
        private void OnProjectile(ProjectileSpawnEventArgs a)
        {
            if (!Enabled) return;
            lock (GameSimulationAPI.SyncRoot)
            {
                if (a.Phase == EventHookPhase.Pre)
                {
                    beforeShot.Remove(a.SourceUnitId);
                    if (!identity.Read(a.SourceUnitId, out Soldier s, out _) || s.Kind != SupplyKind.Javelins || a.ProjectileType != ProjectileType.BedouinLance) return;
                    Ledger.Observe(s);
                    if (!Ledger.Read(s, out StockView stock) || !stock.MayRelease || refill.ContainsKey(s.Global))
                    { a.SkipOriginalFunction = true; a.ReturnValue = 0; return; }
                    if (!a.SkipOriginalFunction) beforeShot[a.SourceUnitId] = s;
                }
                else if (a.Phase == EventHookPhase.Post && beforeShot.TryGetValue(a.SourceUnitId, out Soldier before))
                {
                    beforeShot.Remove(a.SourceUnitId);
                    if (a.ReturnValue <= 0 || a.ReturnValue > int.MaxValue || !identity.Read(a.SourceUnitId, out Soldier after, out _) || after.Global != before.Global || after.Owner != before.Owner) return;
                    if (!GameProjectileManagerAPI.Instance.TryGetProjectileById((int)a.ReturnValue, out GameProjectile* p) || p == null ||
                        p->r_GlobalId == 0 || p->r_SourceUnitId != a.SourceUnitId || p->r_PlayerSourceId != (uint)before.Owner || p->r_ProjectileType != ProjectileType.BedouinLance) return;
                    if (!Ledger.CommitJavelin(after, before.Global, p->r_GlobalId, true)) throw new InvalidOperationException("Uncounted Vanguard projectile: logistics must stop.");
                    Note("javelin release global=" + after.Global + " projectile=" + p->r_GlobalId);
                }
            }
        }
        private void OnDelete(ProjectileDeleteEventArgs a)
        {
            if (disposed) return;
            lock (GameSimulationAPI.SyncRoot)
            {
                if (a.Phase == EventHookPhase.Pre)
                { if (GameProjectileManagerAPI.Instance.TryGetProjectileById(a.ProjectileId, out GameProjectile* p) && p != null) beforeDelete[a.ProjectileId] = p->r_GlobalId; }
                else if (a.Phase == EventHookPhase.Post && beforeDelete.TryGetValue(a.ProjectileId, out uint global))
                { beforeDelete.Remove(a.ProjectileId); Ledger.DeleteProjectile(global); }
            }
        }
        private void OnTick(int ignored)
        {
            if (!Enabled) return;
            lock (GameSimulationAPI.SyncRoot)
            {
                tick++;
                var all = GameUnitManagerAPI.Instance.GetUnitsAsSpan(); var live = new List<Soldier>();
                for (int i = 0; i < all.Length; i++) if ((all[i].r_UnitChimp == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER || all[i].r_UnitChimp == eChimps.CHIMP_TYPE_ARAB_GRENADIER) && identity.Read(i + 1, out Soldier s, out _)) live.Add(s);
                var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
                var depots = new Dictionary<uint, int>();
                for (int i = 0; i < buildings.Length; i++) if (buildings[i].r_BuildingType == Carrier && buildings[i].r_AliveState == AliveState.IsAlive && buildings[i].r_GlobalId > 0) depots[buildings[i].r_GlobalId] = i + 1;
                if (Ledger.Reconciling || tick % 80 == 0)
                {
                    var projectiles = GameProjectileManagerAPI.Instance.GetProjectilesAsSpan().ToArray().Where(p => p.r_GlobalId > 0).Select(p => p.r_GlobalId);
                    bool wasLoading = Ledger.Reconciling;
                    Ledger.Reconcile(live, depots.Keys, projectiles);
                    if (wasLoading) Note("save reconciled: finite counts retained, interrupted refill cancelled without grant.");
                }
                foreach (Soldier s in live) Ledger.Observe(s);
                foreach (uint global in refill.Keys.ToArray())
                {
                    PendingRefill request = refill[global];
                    if (tick - request.Since > 2400 || !identity.Read(request.Slot, out Soldier s, out GameUnit* unit) || s.Global != global || s.Owner != request.Owner ||
                        !depots.TryGetValue(request.Depot, out int buildingId) || !TryDepot(buildingId, out GameBuilding* b) || b->r_PlayerIdOwner != s.Owner)
                    { refill.Remove(global); continue; }
                    // Refill only at the actual native access tile, stopped and not currently throwing.
                    int dx = unit->r_CurrentTilePositionX - b->r_TileAccessPositionX, dy = unit->r_CurrentTilePositionY - b->r_TileAccessPositionY;
                    if (dx * dx + dy * dy > 1 || (int)unit->r_AIState != 11) continue;
                    bool paid = Ledger.Refill(s, new Arsenal(b->r_GlobalId, s.Owner, true, true), () => PayFuel(s.Owner));
                    if (paid) { refill.Remove(global); Note("refill global=" + global + " kind=" + s.Kind + " depot=" + request.Depot); }
                }
                // Primary Skirmisher readiness gate; projectile cancellation is only the final guard.
                for (int i = 0; i < all.Length; i++) if (all[i].r_UnitChimp == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER && identity.Read(i + 1, out Soldier s, out GameUnit* unit) && s.Kind == SupplyKind.Javelins &&
                    Ledger.Read(s, out StockView stock) && (!stock.MayRelease || refill.ContainsKey(s.Global))) CooldownContract.Block(unit);
            }
        }
        private bool PayFuel(int owner)
        {
            if (uncertainPayments.Contains(owner)) return false;
            var api = GamePlayerManagerAPI.Instance;
            int before = api.GetGoodAmount(owner, eGoods.STORED_PITCH_RAW);
            if (before < 1) return false;
            // Latch BEFORE calling. A throw after native debit must not charge again on the next tick.
            uncertainPayments.Add(owner);
            api.RemoveGood(owner, eGoods.STORED_PITCH_RAW, 1);
            int after = api.GetGoodAmount(owner, eGoods.STORED_PITCH_RAW);
            if (after != before - 1) { Note("fuel payment refused: owner=" + owner + " before=" + before + " after=" + after); return false; }
            uncertainPayments.Remove(owner);
            return true;
        }
        internal void UpdateUi() { if (!disposed) ui?.Update(); }
        private void ResetTransient() { beforeShot.Clear(); refill.Clear(); fuelReservations.Clear(); clicks.Clear(); beforeDelete.Clear(); armed = arming = false; releaseSequence = tick = 0; }
        private void Note(string value) { if (notes++ < 80) log.LogInfo("arsenal " + value); }
    }
}
