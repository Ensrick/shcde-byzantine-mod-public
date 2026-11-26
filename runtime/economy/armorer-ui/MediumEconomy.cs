using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Threading;
using APIShared;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using CrusaderDE;
using R3;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.EventAPI.Units;
using SHCDESE.GameGlobals;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineArmorerUI
{
    internal sealed unsafe partial class MediumEconomy : IDisposable
    {
        internal readonly object Gate = typeof(EngineInterface).GetField("threadLock", BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
        private readonly MediumSharedStore shared;
        private bool maintenancePending;
        internal bool SharedReady => Ready && shared.IsReady;
        internal readonly int BuyPrice, SellPrice, Yield;
        internal readonly bool TradingEnabled;
        private readonly ManualLogSource log;
        private readonly ArmorerSelection choices;
        private readonly IntPtr imageBase;
        private readonly ScanRegion region;
        private readonly HookTransaction hooks;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void WorkerUpdate();
        private readonly DetourHandle<WorkerUpdate> worker = new DetourHandle<WorkerUpdate>();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void TradeSound(IntPtr ignored, int sound);
        private readonly TradeSound tradeSound;
        private bool warned, disposed;
        internal bool Ready { get; private set; }
        internal bool WorldArtReady { get; set; }
        internal static bool SinglePlayer => Director.instance != null && !Director.instance.MultiplayerGame;

        internal MediumEconomy(ManualLogSource logger, ArmorerSelection selection, int yield, int buy, int sell, bool tradingEnabled, IntPtr module, ReadOnlySpan<byte> image, ModApiClient api)
        {
            log = logger; choices = selection; Yield = yield; BuyPrice = buy; SellPrice = sell;
            TradingEnabled = tradingEnabled;
            imageBase = module;
            EconomyNativeGuard.RequirePinnedDll(imageBase);
            // D7298 calls this wrapper with legacy sound 26 on buy/sell success.
            // Legacy 26 is NOT Enums.eSFX 26; retain the native mapping and queue.
            EconomyNativeGuard.RequireImageBytes(image, 0x2940, 22,
                "a0eb82aefe6695268766625b7854af6ad61453f1ad3192a7c04b80e9fb60db24", "Native trade sound wrapper");
            tradeSound = Marshal.GetDelegateForFunctionPointer<TradeSound>(IntPtr.Add(imageBase, 0x2940));
            EconomyNativeGuard.RequireImageBytes(image, 0x13CF30, 0x1175, "93e24b03bb49481240f1a0368f658de67d27ed25b4baaf2210e835b6fbcded0e", "Armorer state machine");
            if (sizeof(GameBuilding) != 0x32C || sizeof(GameUnit) != 0x490 ||
                Marshal.OffsetOf(typeof(GameUnit), "r_AIState").ToInt32() != 0x2BC ||
                Marshal.OffsetOf(typeof(GameUnit), "r_LinkedProductionBuildingGlobalId").ToInt32() != 0x364 ||
                Marshal.OffsetOf(typeof(GameBuilding), "r_IronIngotsAmount").ToInt32() != 0x138)
                throw new InvalidOperationException("Installed native record layout changed.");
            // Loss is irreversible, so verify every field used as new loss evidence.
            // A same-sized but rearranged provider must refuse startup before any import.
            RequirePresenceField(typeof(GameUnit), nameof(GameUnit.r_AliveState), typeof(AliveState), 0x88);
            RequirePresenceField(typeof(GameUnit), nameof(GameUnit.r_UnitChimp), typeof(eChimps), 0x8A);
            RequirePresenceField(typeof(GameUnit), nameof(GameUnit.r_ControllableForPlayerId), typeof(ushort), 0x92);
            RequirePresenceField(typeof(GameUnit), nameof(GameUnit.r_GlobalId), typeof(uint), 0x94);
            RequirePresenceField(typeof(GameUnit), nameof(GameUnit.r_IsKilledByProjectile), typeof(ushort), 0x29C);
            RequirePresenceField(typeof(GameBuilding), nameof(GameBuilding.r_AliveState), typeof(AliveState), 0xD0);
            RequirePresenceField(typeof(GameBuilding), nameof(GameBuilding.r_BuildingType), typeof(eStructs), 0xD2);
            RequirePresenceField(typeof(GameBuilding), nameof(GameBuilding.r_PlayerIdOwner), typeof(ushort), 0xD6);
            RequirePresenceField(typeof(GameBuilding), nameof(GameBuilding.r_GlobalId), typeof(uint), 0xD8);
            RequirePresenceField(typeof(GameBuildingManager), nameof(GameBuildingManager.BuildingsArray), typeof(GameBuilding), 0x5C);
            if (Enum.GetUnderlyingType(typeof(AliveState)) != typeof(short) ||
                Enum.GetUnderlyingType(typeof(eChimps)) != typeof(ushort) ||
                Enum.GetUnderlyingType(typeof(eStructs)) != typeof(ushort) ||
                (int)AliveState.IsAlive != 2 || (int)AliveState.MarkedForDeletion != 3 || (int)AliveState.Paused != 6)
                throw new InvalidOperationException("Native actor presence meanings changed.");
            // These entry points are not used by the extender's inline Armorer observations.
            CheckEntry(0x13CF30, "48895c24104889742418574154415541");
            region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (Medium armor)");
            hooks = new HookTransaction(region, null, new HookTransactionOptions {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true });
            try
            {
                shared = new MediumSharedStore(api, Gate, ObserveActors, ValidateActors, ReconcilePendingActors, CanCheckpoint, MaintainActors, detail => log.LogError(detail));
                hooks.AddDetour(worker, HookTarget.FromRva(0x13CF30), (WorkerUpdate)UpdateWorker);
                // APIShared exclusively owns C6EA0/C6FC0 and pooled capacity.
                if (!hooks.Commit().IsCompleteSuccess || !worker.IsInstalled)
                    throw new InvalidOperationException("Medium hooks did not install together.");
                // No consumer add-goods/yield subscription: a mutable Extender Pre tuple
                // cannot prove the native caller or the final effective write. The framework's
                // production owner must adopt these legacy actors before they may advance.
                subscriptions.Add(BuildingR3EventHooks.OnBuildingDelete.Observable.Subscribe(a => {
                    if (a.Phase != EventHookPhase.Post) return;
                    lock (Gate)
                    {
                        if (!SharedReady) return;
                        foreach (MediumBatch actor in State.Batches.Values)
                            if (actor.WorkshopSlot == a.BuildingId && actor.Phase != BatchPhase.Carrying) { maintenancePending = true; break; }
                        if (maintenancePending && current == null) MaintainActors();
                    }
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(a => {
                    if (a.Phase != EventHookPhase.Post) return;
                    // Use the exact saved worker identity, not the deleting/reused slot alone.
                    // Shared loss may refuse in an add-goods chain; retain association and veto
                    // saves until the existing native tick can finish the loss transaction.
                    lock (Gate)
                    {
                        if (!SharedReady) return;
                        foreach (MediumBatch actor in State.Batches.Values)
                            if (actor.WorkerSlot == (int)a.UnitId && actor.Phase != BatchPhase.Ready) { maintenancePending = true; break; }
                        if (maintenancePending && current == null) MaintainActors();
                    }
                }));
                Ready = true; shared.Enable();
                log.LogInfo($"Medium shared storage ready: market/cold import active, buy {BuyPrice}/sell {SellPrice}. Production/delivery and Medium recruitment remain unavailable pending qualified framework commit services.");
            }
            catch { Ready = false; shared?.Dispose(); foreach (var s in subscriptions) s.Dispose(); hooks.Dispose(); region.Dispose(); throw; }
        }
        // Startup rollback removes only owned hooks/subscriptions. Accepted framework
        // registrations are process-lived and logically disabled; restart after failure.
        public void Dispose()
        {
            if (disposed) return; disposed = true; Ready = false;
            shared.Dispose();
            foreach (var s in subscriptions) s.Dispose();
            subscriptions.Clear();
            hooks.Dispose(); region.Dispose();
        }
        private void CheckEntry(int rva, string expected)
        {
            var bytes = new byte[expected.Length / 2]; Marshal.Copy(IntPtr.Add(imageBase, rva), bytes, 0, bytes.Length);
            if (BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant() != expected) throw new InvalidOperationException($"Native entry 0x{rva:X} was already patched or changed.");
        }
        private static void RequirePresenceField(Type record, string name, Type fieldType, int offset)
        {
            FieldInfo field = record.GetField(name);
            if (field == null || field.FieldType != fieldType || Marshal.OffsetOf(record, name).ToInt32() != offset)
                throw new InvalidOperationException("Native presence field changed: " + record.Name + "." + name);
        }
        private static ArmorerIdentity Identity(GameBuilding* b) => new ArmorerIdentity(b->r_GlobalId, (byte)b->r_PlayerIdOwner);
        private static bool Building(int slot, out GameBuilding* b)
        {
            b = null; return slot > 0 && GameBuildingManagerAPI.Instance != null && GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out b) && b != null && b->r_GlobalId != 0;
        }
        internal bool Rack(int slot, out RackSpace rack)
        {
            rack = default;
            if (!Building(slot, out var b) || b->r_AliveState != AliveState.IsAlive || b->r_BuildingType != eStructs.STRUCT_ARMOURY || !Identity(b).Valid) return false;
            uint* goods = (uint*)((byte*)b + 0x120); long total = 0;
            for (int i = 0; i < 25; i++) total += goods[i];
            rack = new RackSpace(slot, Identity(b), (int)Math.Min(int.MaxValue, total)); return true;
        }
        internal int Stock(int owner) { lock (Gate) return Math.Max(0, shared.Stock(owner)); }
        internal int RackCount(RackSpace rack) { lock (Gate) return shared.RackCount(rack); }
        internal bool IsMediumInProgress(ArmorerIdentity id)
        {
            lock (Gate)
            {
                if (!shared.TryActivate()) return false;
                foreach (MediumBatch batch in State.Batches.Values) if (batch.Workshop.Equals(id)) return true;
                return false;
            }
        }
        internal bool IsCarrying(int slot, uint global, int owner)
        {
            lock (Gate) return SharedReady && State.Batches.TryGetValue(global, out var batch) && batch.WorkerSlot == slot &&
                batch.Workshop.Owner == owner && batch.Phase == BatchPhase.Carrying && batch.Carried > 0;
        }
        private static bool Workshop(MediumBatch batch)
        {
            return Building(batch.WorkshopSlot, out var b) && b->r_AliveState == AliveState.IsAlive &&
                b->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP && Identity(b).Equals(batch.Workshop);
        }
        private void MaintainActors()
        {
            if (!maintenancePending || !SharedReady || current != null) return;
            maintenancePending = false;
            if (State.Batches.Count == 0) return;
            if (!State.ReconcileActors(ActorPresence, shared.Discard)) maintenancePending = true;
        }
        private void UpdateWorker()
        {
            lock (Gate)
            {
                if (!Ready || !SinglePlayer) { worker.Original(); return; }
                int slot = Marshal.ReadInt32(IntPtr.Add(imageBase, 0x9302C4));
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(slot, out var found) || found == null ||
                    !Unit(slot, found->r_GlobalId, found->r_ControllableForPlayerId, out var unit))
                { worker.Original(); return; }
                shared.TryActivate();
                int workshopSlot = unit->r_LinkedProductionBuildingId;
                bool selectedMedium = Building(workshopSlot, out var building) && building->r_AliveState == AliveState.IsAlive &&
                    building->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP && building->r_GlobalId == unit->r_LinkedProductionBuildingGlobalId &&
                    Identity(building).Valid && choices.Get(Identity(building)) == ArmorChoice.Medium;
                // Known actor ownership is bound to this mission, never a preceding world's
                // retained dictionary. This hold grants no early load-time mutation authority.
                if (selectedMedium || shared.ClaimsCurrentActor(slot, unit->r_GlobalId, unit->r_ControllableForPlayerId)) return;
                worker.Original();
            }
        }
        // Kept for the existing companion's audited reflection shape. There is intentionally
        // no subscription or native effect until APIShared owns the qualified commit aperture.
        private void OnYield(UnitCalculateBonusYieldEventArgs e) { }
        private void OnAdd(AddGoodToGoodsyardEventArgs e) { }
        internal bool IsTradeAvailable(out int owner, out string reason)
        { lock (Gate) return IsTradeAvailableLocked(out owner, out reason); }
        private bool IsTradeAvailableLocked(out int owner, out string reason)
        {
            owner = 0;
            if (!Ready || !shared.TryActivate()) { reason = "Medium shared economy is not ready."; return false; }
            if (!SinglePlayer) { reason = "Medium trading requires singleplayer."; return false; }
            if (!TradingEnabled) { reason = "Medium trading is disabled in the mod settings."; return false; }
            if (GameData.Instance?.lastGameState == null) { reason = "No active game."; return false; }
            owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            if (owner < 1 || owner > 8) { reason = "Local player is not ready."; return false; }
            // Medium is a separate good. Heavy's trade_buy_amounts/visibility
            // flag does not describe it and must not disable an empty-stock buy.
            reason = "";
            return true;
        }
        internal bool CanTrade(out int owner, out string reason)
        {
            lock (Gate)
            {
                // Preserve the existing managed interception boundary used by scenario goods
                // policy; the public wrapper also takes this reentrant engine monitor.
                if (!IsTradeAvailable(out owner, out reason)) return false;
                if ((GameData.Instance.lastGameState.gotMarket & 1) == 0) { reason = "Build a market to trade Medium armor."; return false; }
                return true;
            }
        }
        internal int RecruitmentStock(int owner)
        {
            // API v1 unavailable, not zero stock. The native SDK currently catches observer
            // failures AFTER payment/unit reservation; an engine monitor does not prevent
            // same-thread OnUnitTransition observers from changing stock before our debit.
            // A shared pre-payment physical reservation + owned commit/abort seam is required.
            return -1;
        }
        internal bool ConsumeReserved(int owner, string key, uint global)
        {
            if (!Monitor.IsEntered(Gate) || global == 0 ||
                (key != "byzantine:cataphract" && key != "byzantine:icon_bearer")) return false;
            shared.Fault("A native reservation called Medium consumption despite the unavailable qualified payment capability.");
            return false;
        }
        internal uint SelectedBuildingIdentity(int slot, int owner)
        {
            lock (Gate) return Building(slot, out var b) && b->r_AliveState == AliveState.IsAlive && b->r_PlayerIdOwner == owner ? b->r_GlobalId : 0;
        }
        internal bool Trade(bool buy, int quantity, out string message)
        {
            lock (Gate)
            {
                if (!CanTrade(out int owner, out message)) { log.LogInfo("Medium market blocked: " + message); return false; }
                if (quantity < 1 || quantity > 100) { message = "Invalid Medium quantity."; return false; }
                var racks = new List<RackSpace>();
                foreach (int slot in GameBuildingManagerAPI.Instance.GetAllAliveBuildings()) if (Rack(slot, out var r) && r.Identity.Owner == owner) racks.Add(r);
                int goldDelta = checked(quantity * (buy ? -BuyPrice : SellPrice));
                if (!shared.Exchange(owner, buy ? quantity : -quantity, goldDelta, racks, out message)) return false;
                foreach (var rack in racks) RevealStockChange(rack.Slot);
                try { tradeSound(IntPtr.Zero, 26); }
                catch (Exception ex) { log.LogError("Medium transaction committed but trade sound failed: " + ex); }
                log.LogInfo($"Medium market: {(buy ? "buy" : "sell")} {quantity}, player={owner}, goldDelta={goldDelta}, stock={shared.Stock(owner)}.");
                return true;
            }
        }
        private void Warn(Exception e) { if (warned) return; warned = true; try { log.LogError("Medium economy native callback: " + e); } catch { } }
        private static void RevealStockChange(int slot)
        {
            // AF314/AF31C and other native market branches start this display timer.
            // The native Armory update decides visibility; this does not change goods.
            if (Building(slot, out var b)) *(ushort*)((byte*)b + 0xA4) = 100;
        }
    }
}
