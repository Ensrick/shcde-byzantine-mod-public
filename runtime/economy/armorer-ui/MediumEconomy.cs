using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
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
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineArmorerUI
{
    // How this process keeps Medium rack stock (SHARED_STORAGE_DUAL_PATH.md). Shared == null: the private
    // 0.2.5 economy (raw MED2 handler, capacity detours 0xC6EA0/0xC6FC0). Shared != null: APIShared
    // NativeStorage owns capacity and stock; the factory runs MediumSharedBoot.Start.
    internal sealed class MediumStorageOptions
    {
        internal bool Flag;
        internal string Reason = "flag-off";
        internal Func<IMediumSharedHost, ISharedMediumStore> Shared;
        internal string ExportDirectory = "";
        internal MediumEvidence Evidence;
    }

    internal sealed unsafe class MediumEconomy : IDisposable, IMediumSharedHost
    {
        internal readonly object Gate = typeof(EngineInterface).GetField("threadLock", BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
        internal readonly MediumState State = new MediumState();
        internal readonly int BuyPrice, SellPrice, Yield;
        internal readonly bool TradingEnabled;
        private readonly ManualLogSource log;
        private readonly ArmorerSelection choices;
        private readonly IntPtr imageBase;
        private readonly ScanRegion region;
        private readonly HookTransaction hooks;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void WorkerUpdate();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int Capacity(IntPtr manager, int slot, int good, int owner, int amount);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int FreeSpace(IntPtr manager, int slot);
        private readonly DetourHandle<WorkerUpdate> worker = new DetourHandle<WorkerUpdate>();
        private readonly DetourHandle<Capacity> capacity = new DetourHandle<Capacity>();
        private readonly DetourHandle<FreeSpace> free = new DetourHandle<FreeSpace>();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void TradeSound(IntPtr ignored, int sound);
        private readonly TradeSound tradeSound;
        private sealed class Frame
        {
            internal int UnitSlot, WorkshopSlot;
            internal ArmorerIdentity Workshop;
            internal MediumBatch Batch;
            internal bool Completed, Picked;
            internal ushort BeforeState;
            // Shared mode: NativeStorage refuses exchanges inside the native add-goods chain, so the
            // cancelled native deposit is committed after the worker update returns.
            internal int DepositSlot, DepositCount;
            internal uint DepositGlobal;
        }
        [ThreadStatic] private static Frame current;
        private bool warned, saveRegistered, disposed, started;
        private readonly MediumStorageOptions options;
        private readonly ISharedMediumStore shared;
        private byte[] keptRecord; // private process: a shared world held by APIShared stays passive
        private bool warnedKept;
        // False in a world whose Medium record this process cannot own (the economy is off there).
        internal bool Ready => started && !(shared != null ? shared.Passive : keptRecord != null);
        internal bool SharedMode => shared != null;
        internal bool WorldArtReady { get; set; }
        internal static bool SinglePlayer => Director.instance != null && !Director.instance.MultiplayerGame;

        internal MediumEconomy(ManualLogSource logger, ArmorerSelection selection, int yield, int buy, int sell, bool tradingEnabled, IntPtr module, ReadOnlySpan<byte> image,
            MediumStorageOptions storage = null)
        {
            log = logger; choices = selection; Yield = yield; BuyPrice = buy; SellPrice = sell;
            TradingEnabled = tradingEnabled;
            options = storage ?? new MediumStorageOptions();
            bool sharedMode = options.Shared != null;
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
            // These entry points are not used by the extender's inline Armorer observations.
            CheckEntry(0x13CF30, "48895c24104889742418574154415541");
            // Shared mode: APIShared NativeStorage owns Armory admission 0xC6EA0 and free space 0xC6FC0
            // (develop d2c9e9f NativeStorageNativeDefinition.cs:32, :40); never detour them beside it.
            if (!sharedMode)
            {
                CheckEntry(0xC6EA0, "4c8bc14863ca4869c12c030000664283");
                CheckEntry(0xC6FC0, "4c63c24969c02c0300006683bc082c01");
            }
            region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (Medium armor)");
            hooks = new HookTransaction(region, null, new HookTransactionOptions {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true });
            try
            {
                hooks.AddDetour(worker, HookTarget.FromRva(0x13CF30), (WorkerUpdate)UpdateWorker);
                if (!sharedMode)
                {
                    hooks.AddDetour(capacity, HookTarget.FromRva(0xC6EA0), (Capacity)CheckCapacity);
                    hooks.AddDetour(free, HookTarget.FromRva(0xC6FC0), (FreeSpace)GetFree);
                }
                if (!hooks.Commit().IsCompleteSuccess || !worker.IsInstalled || (!sharedMode && (!capacity.IsInstalled || !free.IsInstalled)))
                    throw new InvalidOperationException("Medium hooks did not install together.");
                subscriptions.Add(BuildingR3EventHooks.OnGoodsyardAddGood.Observable.Subscribe(OnAdd));
                subscriptions.Add(UnitR3EventHooks.OnCalculateBonusYield.Observable.Subscribe(OnYield));
                subscriptions.Add(BuildingR3EventHooks.OnBuildingDelete.Observable.Subscribe(a => {
                    if (a.Phase != EventHookPhase.Post) return;
                    lock (Gate)
                    {
                        if (!Rack(a.BuildingId, out _)) State.Racks.Remove(a.BuildingId);
                        foreach (uint id in State.Batches.Where(p => p.Value.WorkshopSlot == a.BuildingId && p.Value.Phase != BatchPhase.Carrying).Select(p => p.Key).ToArray())
                            if (!Building(a.BuildingId, out var building) || building->r_AliveState != AliveState.IsAlive) State.Batches.Remove(id);
                    }
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(a => {
                    if (a.Phase != EventHookPhase.Post) return;
                    // Finished stock is inside the workshop. A replacement worker may collect it;
                    // a dead carrier's load or interrupted forging follows native loss behavior.
                    lock (Gate) State.RemoveWorker((int)a.UnitId);
                }));
                if (!sharedMode)
                {
                    if (!ModSaveDataAPI.Instance.RegisterModDataHandler("ByzantineMediumEconomy", _ => CapturePrivate(),
                        (bytes, _) => { lock (Gate) LoadPrivate(bytes); }, () => { lock (Gate) { keptRecord = null; State.Clear(); Profile("none"); } }))
                        throw new InvalidOperationException("Medium economy save handler already registered.");
                    saveRegistered = true;
                }
                else
                {
                    // Process-lived APIShared registrations (versioned record, critical participant, good).
                    shared = options.Shared(this) ?? throw new InvalidOperationException("Medium shared storage was not created.");
                    State.UseStore(shared);
                    shared.Enable();
                }
                started = true;
                if (!sharedMode)
                    log.LogInfo($"Medium economy ready: pinned native worker/capacity hooks; {Yield} suits/iron, native forging time, buy {BuyPrice}/sell {SellPrice}. Separate saved stock; singleplayer.");
                else
                    log.LogInfo($"Medium economy ready: pinned native worker hook; {Yield} suits/iron, native forging time, buy {BuyPrice}/sell {SellPrice}. Rack stock and Armory capacity in APIShared NativeStorage; singleplayer.");
            }
            catch { shared?.Dispose(); foreach (var s in subscriptions) s.Dispose(); hooks.Dispose(); region.Dispose(); throw; }
        }
        // Startup rollback (FWP-D1-02): callbacks forward to native code first, then
        // the save handler, event subscriptions and the three native detours go.
        // Shared mode: APIShared registrations are process-lived; the store is suspended.
        public void Dispose()
        {
            if (disposed) return; disposed = true; started = false;
            if (saveRegistered) ModSaveDataAPI.Instance.UnregisterModDataHandler("ByzantineMediumEconomy");
            shared?.Dispose();
            foreach (var s in subscriptions) s.Dispose();
            subscriptions.Clear();
            hooks.Dispose(); region.Dispose();
        }
        private byte[] CapturePrivate()
        {
            lock (Gate)
            {
                if (keptRecord != null) return keptRecord;
                PruneRacks();
                byte[] record = State.Save();
                if (current == null) ReportDrainCheckpoint();
                return record;
            }
        }

        // Both control points run under the engine monitor. The counters describe current custody.
        private void ReportDrainCheckpoint()
        {
            if (!choices.FinishExistingBatchesOnly || options.Evidence == null) return;
            try
            {
                if (!Ready || !SinglePlayer) return;
                int forging = 0, ready = 0, carrying = 0;
                foreach (var batch in State.Batches.Values)
                    switch (batch.Phase)
                    {
                        case BatchPhase.Forging: forging++; break;
                        case BatchPhase.Ready: ready++; break;
                        case BatchPhase.Carrying: carrying++; break;
                    }
                options.Evidence.Line("profile", "subject=medium-production-drain phase=checkpoint " +
                    $"forging={forging} ready={ready} carrying={carrying}", false);
            }
            catch (Exception e) { Warn(e); }
        }

        // Private process. MED2 schema 1 and empty records load exactly as in 0.2.5; a shared world follows
        // MediumOwnerPolicy (passive while a capable APIShared may hold its stock, else its shadow).
        private void LoadPrivate(byte[] bytes)
        {
            keptRecord = null;
            var record = MediumArchive.Peek(bytes, out int requiredReader);
            if (requiredReader > 0)
            {
                var unavailable = MediumPrivateLoad.Load(State, bytes, options.Flag, false, false);
                keptRecord = unavailable.KeptRecord;
                Profile("too-new", unavailable.Decision);
                if (!warnedKept)
                {
                    warnedKept = true;
                    log.LogWarning("Medium economy passive: this record requires reader " + unavailable.RequiredReader +
                        "; current reader is " + MediumArchive.RecordVersion + ". Its original bytes are saved back unchanged.");
                }
                return;
            }
            if (record != MediumState.RecordKind.Shared)
            {
                State.LoadReplacingWorld(bytes);
                Profile(bytes == null || bytes.Length == 0 ? "none" : "legacy");
                return;
            }
            var capability = SharedStorageProbe.Probe();
            var result = MediumPrivateLoad.Load(State, bytes, options.Flag, capability.Capable, false);
            keptRecord = result.KeptRecord;
            Profile("shared", result.Decision, "apishared=" + capability.Version + " probe=" + capability.Detail +
                (result.Source.Length != 0 ? " shadow_sha256=" + result.Source + " " + MediumArchive.Describe(State) : ""));
            if (keptRecord != null && !warnedKept)
            {
                warnedKept = true;
                log.LogWarning("Medium economy passive in this world: its Medium armor is held by APIShared NativeStorage. Set [SharedStorage] Enabled = true to use it; this record is saved back unchanged.");
            }
            if (result.Decision.Action == MediumLoadAction.RestoreShadow)
                log.LogWarning($"Medium shared world restored into private stock from its saved shadow (sha256 {result.Source}): {MediumArchive.Describe(State)}. The next save writes MED2 schema 1.");
        }
        // One BZSTAT profile line per load naming the stock owner and why (design requirement 4).
        private void Profile(string record) =>
            Profile(record, new MediumOwnerDecision(MediumStockOwner.Private, MediumLoadAction.None, options.Reason, false));
        private void Profile(string record, MediumOwnerDecision d, string extra = "")
        {
            options.Evidence?.Line("profile", "subject=medium-storage owner=" + d.Owner.ToString().ToLowerInvariant() + " reason=" + d.Reason +
                " action=" + d.Action + " record=" + record + " flag=" + options.Flag + (extra.Length != 0 ? " " + extra : ""), d.Warn);
        }
        // IMediumSharedHost (shared mode).
        object IMediumSharedHost.Gate => Gate;
        MediumState IMediumSharedHost.State => State;
        string IMediumSharedHost.ExportDirectory => options.ExportDirectory;
        IEnumerable<RackSpace> IMediumSharedHost.LiveArmories()
        {
            var racks = new List<RackSpace>();
            foreach (int slot in GameBuildingManagerAPI.Instance.GetAllAliveBuildings()) if (Rack(slot, out var rack)) racks.Add(rack);
            return racks;
        }
        bool IMediumSharedHost.CanCheckpoint()
        {
            if (current != null) return false;
            ReportDrainCheckpoint();
            return true;
        }
        void IMediumSharedHost.Info(string line) => log.LogInfo(line);
        void IMediumSharedHost.Warn(string line) => log.LogWarning(line);
        void IMediumSharedHost.Evidence(string kind, string text, bool warn) => options.Evidence?.Line(kind, text + " flag=" + options.Flag, warn);
        private void CheckEntry(int rva, string expected)
        {
            var bytes = new byte[expected.Length / 2]; Marshal.Copy(IntPtr.Add(imageBase, rva), bytes, 0, bytes.Length);
            if (BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant() != expected) throw new InvalidOperationException($"Native entry 0x{rva:X} was already patched or changed.");
        }
        private static ArmorerIdentity Identity(GameBuilding* b) => new ArmorerIdentity(b->r_GlobalId, (byte)b->r_PlayerIdOwner);
        private static ushort Carry(GameUnit* u) => *(ushort*)((byte*)u + 0x384);
        private static void SetCarry(GameUnit* u, int value) { *(ushort*)((byte*)u + 0x384) = checked((ushort)value); }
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
        private void PruneRacks()
        {
            foreach (var r in State.Racks.Values.ToArray()) if (!Rack(r.Slot, out var live) || !live.Identity.Equals(r.Identity)) State.Racks.Remove(r.Slot);
        }
        internal int Stock(int owner) { lock (Gate) { PruneRacks(); return State.Total((byte)owner); } }
        internal bool IsMediumInProgress(ArmorerIdentity id) { lock (Gate) return State.Batches.Values.Any(b => b.Workshop.Equals(id)); }
        private int CheckCapacity(IntPtr manager, int slot, int good, int owner, int amount)
        {
            try { if (Ready && SinglePlayer && Rack(slot, out var rack)) amount = checked(amount + State.Count(rack)); }
            catch (Exception e) { Warn(e); return 0; }
            return capacity.Original(manager, slot, good, owner, amount);
        }
        private int GetFree(IntPtr manager, int slot)
        {
            int native = free.Original(manager, slot);
            try { return Ready && SinglePlayer && Rack(slot, out var rack) ? Math.Max(0, native - State.Count(rack)) : native; }
            catch (Exception e) { Warn(e); return 0; }
        }
        private void UpdateWorker()
        {
            if (!Ready || !SinglePlayer) { worker.Original(); return; }
            GameUnit* u = null; GameBuilding* b = null; uint savedIron = 0; bool maskedIron = false, invoked = false;
            Frame previous = current;
            try
            {
                int slot = Marshal.ReadInt32(IntPtr.Add(imageBase, 0x9302C4));
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(slot, out u) || u == null || u->r_GlobalId == 0 ||
                    (IntPtr)u != IntPtr.Add(imageBase, 0x67E8400 + 0x65C + slot * 0x490)) { invoked = true; worker.Original(); return; }
                State.Batches.TryGetValue(u->r_GlobalId, out var batch);
                if (batch != null && (batch.WorkerSlot != slot || batch.Workshop.Owner != (byte)u->r_ControllableForPlayerId)) { State.Batches.Remove(u->r_GlobalId); batch = null; }
                int workshopSlot = u->r_LinkedProductionBuildingId;
                bool workshopValid = Building(workshopSlot, out b) && b->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP &&
                    b->r_GlobalId == u->r_LinkedProductionBuildingGlobalId && Identity(b).Valid;
                // A load already being carried still belongs to its batch if its workshop is gone.
                // Never let destruction turn those suits into native Heavy armor.
                if (!workshopValid && batch?.Phase != BatchPhase.Carrying) { invoked = true; worker.Original(); return; }
                var id = batch?.Phase == BatchPhase.Carrying ? batch.Workshop : Identity(b);
                if (batch != null && batch.Phase != BatchPhase.Carrying && !batch.Workshop.Equals(id)) { State.Batches.Remove(u->r_GlobalId); batch = null; }
                ushort before = u->r_AIState;
                if (batch == null && before == 6 && workshopValid)
                {
                    batch = State.AdoptReady(id, slot, u->r_GlobalId);
                }
                current = new Frame { UnitSlot = slot, WorkshopSlot = workshopSlot, Workshop = id, Batch = batch, BeforeState = before };
                savedIron = workshopValid ? b->r_IronIngotsAmount : 0;
                // Get supplies the effective next choice. A drain suppresses Medium admission
                // while the iron mask still applies to an already-ready Medium batch.
                if (workshopValid && before == 6 && (batch?.Phase == BatchPhase.Ready || (choices.Get(id) == ArmorChoice.Medium && b->r_ArmouryMetalArmorAmount > 0)))
                { b->r_IronIngotsAmount = 0; maskedIron = true; }
                if (batch?.Phase == BatchPhase.Carrying)
                {
                    SetCarry(u, batch.Carried);
                    int dest = *(ushort*)((byte*)u + 0x332); uint targetGlobal = *(uint*)((byte*)u + 0x9C);
                    if (before == 8 && (!Rack(dest, out var rack) || rack.Identity.Global != targetGlobal || rack.Identity.Owner != id.Owner || State.Free(rack) == 0))
                    { u->r_AIState = 7; *(short*)((byte*)u + 0x2C4) = 0; }
                }
                invoked = true; worker.Original();
                // The same effective next choice gates the post-Original latch. Native Heavy
                // remains available while the tracked Medium batches finish under this owner.
                if (batch == null && before == 6 && u->r_AIState == 5 && !maskedIron && savedIron > 0 && b->r_IronIngotsAmount == savedIron - 1 && choices.Get(id) == ArmorChoice.Medium)
                {
                    batch = new MediumBatch { WorkerSlot = slot, WorkerGlobal = u->r_GlobalId, WorkshopSlot = workshopSlot, Workshop = id, Phase = BatchPhase.Forging, Yield = Yield };
                    State.Batches.Add(batch.WorkerGlobal, batch);
                    log.LogInfo($"Medium batch started: worker={slot}/{batch.WorkerGlobal} workshop={id.Global}; iron debited once.");
                }
                if (batch != null)
                {
                    // Shared mode: the native deposit cancelled in OnAdd commits now, outside the add-goods chain.
                    if (current.DepositCount > 0 && batch.Phase == BatchPhase.Carrying && Rack(current.DepositSlot, out var target) &&
                        target.Identity.Global == current.DepositGlobal)
                    {
                        int delivered = 0;
                        while (delivered < current.DepositCount && State.Deposit(batch, target)) delivered++;
                        if (delivered > 0)
                        {
                            RevealStockChange(current.DepositSlot);
                            log.LogInfo($"Medium delivered: worker={slot} armory={target.Identity.Global} rack={State.Count(target)} carried={batch.Carried}.");
                        }
                    }
                    if (current.Completed) { batch.Phase = BatchPhase.Ready; log.LogInfo($"Medium batch forged: workshop={id.Global}; no Heavy credited."); }
                    if (current.Picked)
                    {
                        batch.Carried = Carry(u); batch.Phase = BatchPhase.Carrying;
                        if (batch.Carried <= 0 || batch.Carried > 100) throw new InvalidOperationException("Unexpected native Medium yield.");
                        log.LogInfo($"Medium pickup: worker={slot} quantity={batch.Carried}; native productivity bonus applied once.");
                    }
                    if (batch.Phase == BatchPhase.Carrying)
                    {
                        if (batch.Carried == 0) State.Batches.Remove(batch.WorkerGlobal);
                        else if (Carry(u) != batch.Carried)
                        {
                            // Native state 8 discards its load if no replacement destination is reachable.
                            // Keep our undelivered quantity and let state 7 retry its native path search.
                            SetCarry(u, batch.Carried); u->r_AIState = 7; *(short*)((byte*)u + 0x2C4) = 0;
                            log.LogInfo($"Medium delivery retained for retry: worker={slot} quantity={batch.Carried}.");
                        }
                    }
                }
            }
            catch (Exception e) { Warn(e); if (!invoked) worker.Original(); }
            finally { if (maskedIron && b != null) b->r_IronIngotsAmount = savedIron; current = previous; }
        }
        private void OnYield(UnitCalculateBonusYieldEventArgs e)
        {
            if (e.Phase == EventHookPhase.Pre && current?.Batch?.Phase == BatchPhase.Ready && current.UnitSlot == e.UnitId && current.Picked)
                e.GoodAmount = current.Batch.Yield;
        }
        private void OnAdd(AddGoodToGoodsyardEventArgs e)
        {
            if (!Ready || !SinglePlayer || e.Phase != EventHookPhase.Pre) return;
            try
            {
                var f = current; var batch = f?.Batch;
                if (batch != null && e.Add && (int)e.Good == 24 && e.Capacity > 0)
                {
                    if (e.BuildingId == f.WorkshopSlot && (uint)e.BuildingGlobalId == f.Workshop.Global)
                    {
                        if (batch.Phase == BatchPhase.Forging && f.BeforeState == 5 && e.AddAmount == 1)
                        { e.Add = false; f.Completed = true; return; }
                        if (batch.Phase == BatchPhase.Ready && f.BeforeState == 6 && e.AddAmount == -1)
                        { e.Add = false; f.Picked = true; return; }
                    }
                    if (batch.Phase == BatchPhase.Carrying && f.BeforeState == 8 && e.AddAmount == 1)
                    {
                        // The native caller ignores the return value. Cancel its write; the wrapper
                        // reconciles the carried count with this committed ledger transaction.
                        e.Add = false;
                        if (shared != null)
                        {
                            // APIShared refuses exchanges inside the native add-goods chain (develop d2c9e9f
                            // NativeStorageRuntime.cs:379-381); UpdateWorker commits after the original returns.
                            if (f.DepositSlot == 0) { f.DepositSlot = e.BuildingId; f.DepositGlobal = (uint)e.BuildingGlobalId; }
                            if (f.DepositSlot == e.BuildingId && f.DepositGlobal == (uint)e.BuildingGlobalId) f.DepositCount++;
                            return;
                        }
                        if (Rack(e.BuildingId, out var rack) && rack.Identity.Global == (uint)e.BuildingGlobalId && State.Deposit(batch, rack))
                        {
                            RevealStockChange(e.BuildingId);
                            log.LogInfo($"Medium delivered: worker={f.UnitSlot} armory={rack.Identity.Global} rack={State.Count(rack)} carried={batch.Carried}.");
                        }
                        return;
                    }
                }
                // Private capacity owner only; in shared mode APIShared admits native goods against all stock.
                if (shared == null && e.AddAmount > 0 && e.Capacity > 0 && Rack(e.BuildingId, out var live) && live.Identity.Global == (uint)e.BuildingGlobalId && State.Count(live) > 0)
                {
                    if (!Building(e.BuildingId, out var building) || (int)e.Good < 0 || (int)e.Good >= 25) return;
                    int existing = (int)((uint*)((byte*)building + 0x120))[(int)e.Good];
                    int limit = existing + State.Free(live);
                    if (limit == 0) { e.Add = false; e.Capacity = 1; e.AddAmount = 2; }
                    else e.Capacity = Math.Min(e.Capacity, limit);
                }
            }
            catch (Exception ex) { Warn(ex); }
        }
        internal bool IsTradeAvailable(out int owner, out string reason)
        {
            owner = 0;
            if (!Ready)
            {
                reason = started ? "Medium armor in this world is held by another storage owner; see the log." : "Medium economy is not ready.";
                return false;
            }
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
            if (!IsTradeAvailable(out owner, out reason)) return false;
            if ((GameData.Instance.lastGameState.gotMarket & 1) == 0) { reason = "Build a market to trade Medium armor."; return false; }
            return true;
        }
        internal int RecruitmentStock(int owner)
        {
            lock (Gate)
            {
                if (!Ready || !SinglePlayer || owner < 1 || owner > 8) return -1;
                if (shared != null && !shared.TryActivate()) return -1;
                PruneRacks(); return State.Total((byte)owner);
            }
        }
        internal bool ConsumeReserved(int owner, string key, uint global)
        {
            // GameRecruitmentAPI holds this exact engine lock from its final
            // affordability check through native payment and this verified callback.
            // Never use this callback as a delayed/UI-thread payment request.
            if (!System.Threading.Monitor.IsEntered(Gate) || global == 0 ||
                (key != "byzantine:cataphract" && key != "byzantine:icon_bearer") || RecruitmentStock(owner) < 1) return false;
            var racks = new List<RackSpace>();
            foreach (int slot in GameBuildingManagerAPI.Instance.GetAllAliveBuildings())
                if (Rack(slot, out var rack) && rack.Identity.Owner == owner) racks.Add(rack);
            if (!State.Consume((byte)owner, racks)) return false;
            foreach (var rack in racks) RevealStockChange(rack.Slot);
            log.LogInfo($"Medium recruitment paid: key={key}, unitGlobal={global}, player={owner}, suits=1, stock={State.Total((byte)owner)}.");
            return true;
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
                if (shared != null) return TradeShared(buy, quantity, owner, out message);
                PruneRacks(); var racks = new List<RackSpace>();
                foreach (int slot in GameBuildingManagerAPI.Instance.GetAllAliveBuildings()) if (Rack(slot, out var r) && r.Identity.Owner == owner) racks.Add(r);
                int gold = GamePlayerManagerAPI.Instance.GetPlayerGold(owner);
                // Native setter can fail only for an invalid player; validate it before changing inventory.
                if (!GamePlayerManagerAPI.Instance.SetPlayerGold(owner, gold)) { message = "Player wallet is unavailable."; return false; }
                if (!State.Trade((byte)owner, buy, quantity, buy ? BuyPrice : SellPrice, ref gold, racks, out message))
                { log.LogInfo($"Medium market rejected: {(buy ? "buy" : "sell")} {quantity}, player={owner}: {message}"); return false; }
                GamePlayerManagerAPI.Instance.SetPlayerGold(owner, gold);
                foreach (var rack in racks) RevealStockChange(rack.Slot);
                try { tradeSound(IntPtr.Zero, 26); }
                catch (Exception ex) { log.LogError("Medium transaction committed but trade sound failed: " + ex); }
                log.LogInfo($"Medium market: {(buy ? "buy" : "sell")} {quantity}, player={owner}, gold={gold}, stock={State.Total((byte)owner)}.");
                return true;
            }
        }
        // Shared mode: one NativeStorage batch carries the racks and the signed gold change together;
        // this method never writes gold itself.
        private bool TradeShared(bool buy, int quantity, int owner, out string message)
        {
            if (!shared.TryActivate()) { message = "Medium shared storage is not ready."; log.LogInfo("Medium market blocked: " + message); return false; }
            var racks = new List<RackSpace>();
            foreach (int slot in GameBuildingManagerAPI.Instance.GetAllAliveBuildings()) if (Rack(slot, out var r) && r.Identity.Owner == owner) racks.Add(r);
            int gold = GamePlayerManagerAPI.Instance.GetPlayerGold(owner);
            if (!State.Trade((byte)owner, buy, quantity, buy ? BuyPrice : SellPrice, ref gold, racks, out message))
            { log.LogInfo($"Medium market rejected: {(buy ? "buy" : "sell")} {quantity}, player={owner}: {message}"); return false; }
            foreach (var rack in racks) RevealStockChange(rack.Slot);
            try { tradeSound(IntPtr.Zero, 26); }
            catch (Exception ex) { log.LogError("Medium transaction committed but trade sound failed: " + ex); }
            log.LogInfo($"Medium market: {(buy ? "buy" : "sell")} {quantity}, player={owner}, gold={GamePlayerManagerAPI.Instance.GetPlayerGold(owner)}, stock={State.Total((byte)owner)}; shared storage.");
            return true;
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
