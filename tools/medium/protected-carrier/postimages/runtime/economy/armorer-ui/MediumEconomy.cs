using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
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
    internal sealed unsafe class MediumEconomy : IDisposable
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
        private readonly MediumDeliveryHook delivery;
        private static MediumEconomy processOwner;
#if BYZ_PROTECTED_CARRIER_BINDING
        private IProtectedCarrierOriginal protectedCarrier;
        private ProtectedCarrierOriginalResult protectedCarrierResult;
        internal ProtectedCarrierOriginalResult LastProtectedCarrierResult => Volatile.Read(ref protectedCarrierResult);

        internal bool TryBindProtectedCarrier(IProtectedCarrierOriginal binding, out string reason)
        {
            if (!Monitor.IsEntered(Gate))
            { reason = "The worker owner must hold its original engine monitor."; return false; }
            return ProtectedCarrierOriginalBinding.TryPublish(ref protectedCarrier, binding, Gate,
                Ready && nativeWorker != null && worker.IsInstalled && delivery.IsInstalled,
                capacity.IsInstalled || free.IsInstalled || saveRegistered || subscriptions.Count != 0,
                activeWorkers == 0, out reason);
        }
#endif
        private readonly MediumOwnerLifetime lifetime = new MediumOwnerLifetime();
        private readonly WorkerUpdate workerCallback;
        private readonly Capacity capacityCallback;
        private readonly FreeSpace freeCallback;
        private WorkerUpdate nativeWorker;
        private Capacity nativeCapacity;
        private FreeSpace nativeFree;
        private EntryContract[] entries;
        private bool preparationStarted;
        internal static bool RetainedFor(ArmorerSelection selection)
        {
            var owner = processOwner;
            return owner != null && ReferenceEquals(owner.choices, selection) && owner.lifetime.RetainGraph;
        }
        // One process-lifetime root, not a pool of per-instance callback pointers.
        private static readonly MediumDeliveryHook.Decision deliveryCallback = DispatchDelivery;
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
            internal MediumEconomy Economy;
            internal IntPtr NativeWorker;
            internal uint WorkerGlobal;
            internal bool DeliveryClaimed, DeliveryVisited, DeliveryCommitted, DeliveryRetry;
            internal int DeliveredSlot, CarriedAfterCommit;
            internal uint DeliveredGlobal;
            internal MediumDeliveryFault DeliveryFault;
            internal Exception DeliveryError;
#if BYZ_PROTECTED_CARRIER_BINDING
            internal ProtectedCarrierInvocation ProtectedCarrier;
#endif
        }
        [ThreadStatic] private static Frame current;
        private bool warned, saveRegistered, disposed;
        private int activeWorkers; // accessed only under Gate; detects same-thread reentrant disposal
        internal bool Ready { get; private set; }
        internal bool WorldArtReady { get; set; }
        internal static bool SinglePlayer => Director.instance != null && !Director.instance.MultiplayerGame;

        internal MediumEconomy(ManualLogSource logger, ArmorerSelection selection, int yield, int buy, int sell, bool tradingEnabled, IntPtr module, ReadOnlySpan<byte> image)
        {
            log = logger; choices = selection; Yield = yield; BuyPrice = buy; SellPrice = sell;
            TradingEnabled = tradingEnabled;
            imageBase = module;
            delivery = new MediumDeliveryHook(deliveryCallback);
            workerCallback = UpdateWorker; capacityCallback = CheckCapacity; freeCallback = GetFree;
            lock (Gate)
            {
                if (processOwner != null) throw new ArmorerRestartRequiredException("A Medium native owner already exists; restart required before reinitialization.");
                processOwner = this; // roots throwing constructors, delegates and native resources
            }
            lock (Gate)
            try
            {
                EconomyNativeGuard.RequirePinnedDll(imageBase);
                // D7298 calls this wrapper with legacy sound 26 on buy/sell success.
                // Legacy 26 is NOT Enums.eSFX 26; retain the native mapping and queue.
                EconomyNativeGuard.RequireImageBytes(image, 0x2940, 22,
                    "a0eb82aefe6695268766625b7854af6ad61453f1ad3192a7c04b80e9fb60db24", "Native trade sound wrapper");
                tradeSound = Marshal.GetDelegateForFunctionPointer<TradeSound>(IntPtr.Add(imageBase, 0x2940));
                EconomyNativeGuard.RequireImageBytes(image, 0x13CF30, 0x1175, "93e24b03bb49481240f1a0368f658de67d27ed25b4baaf2210e835b6fbcded0e", "Armorer state machine");
                EconomyNativeGuard.RequireImageBytes(image, MediumDeliveryHook.EntryRva, MediumDeliveryHook.Span,
                    MediumDeliveryHook.EntrySha256, "Armorer delivery aperture");
                if (sizeof(GameBuilding) != 0x32C || sizeof(GameUnit) != 0x490 ||
                    Marshal.OffsetOf(typeof(GameUnit), "r_AIState").ToInt32() != 0x2BC ||
                    Marshal.OffsetOf(typeof(GameUnit), "r_AliveState").ToInt32() != 0x88 ||
                    Marshal.OffsetOf(typeof(GameUnit), "r_UnitChimp").ToInt32() != 0x8A ||
                    (int)eChimps.CHIMP_TYPE_ARMOURER != 20 || (int)AliveState.IsAlive != 2 ||
                    Marshal.OffsetOf(typeof(GameUnit), "r_LinkedProductionBuildingGlobalId").ToInt32() != 0x364 ||
                    Marshal.OffsetOf(typeof(GameBuilding), "r_IronIngotsAmount").ToInt32() != 0x138)
                    throw new InvalidOperationException("Installed native record layout changed.");
                // These entry points are not used by the extender's inline Armorer observations.
                CheckEntry(0x13CF30, "48895c24104889742418574154415541");
                CheckEntry(0xC6EA0, "4c8bc14863ca4869c12c030000664283");
                CheckEntry(0xC6FC0, "4c63c24969c02c0300006683bc082c01");
                CheckEntry(MediumDeliveryHook.EntryRva, MediumDeliveryHook.EntryBytes);
                region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (Medium armor)");
                hooks = new HookTransaction(region, null, new HookTransactionOptions {
                    FailureMode = TransactionFailureMode.RollbackAndThrow,
                    Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }),
                    InstallOnCommit = false, OwnsHooks = true });
                // Normal worker owns Gate. Capacity/free native lock coverage is
                // still unqualified; process retention never claims quiescence.
                hooks.AddDetour(worker, HookTarget.FromRva(0x13CF30), workerCallback);
                hooks.AddDetour(capacity, HookTarget.FromRva(0xC6EA0), capacityCallback);
                hooks.AddDetour(free, HookTarget.FromRva(0xC6FC0), freeCallback);
                delivery.RegisterHook(hooks, unchecked((ulong)imageBase.ToInt64()));
                preparationStarted = true;
                if (!hooks.Commit().IsCompleteSuccess)
                    throw new InvalidOperationException("Medium hooks did not prepare together.");
                // Commit publishes all handles WITHOUT enabling entry redirects.
                // Cache every typed continuation before the first Enable attempt.
                nativeWorker = worker.Original; nativeCapacity = capacity.Original; nativeFree = free.Original;
                if (nativeWorker == null || nativeCapacity == null || nativeFree == null)
                    throw new InvalidOperationException("Medium Originals were not published together.");
                entries = new[] {
                    PrepareDetour(worker.Require(), workerCallback, 0x13CF30, WorkerEntry),
                    PrepareDetour(capacity.Require(), capacityCallback, 0xC6EA0, CapacityEntry),
                    PrepareDetour(free.Require(), freeCallback, 0xC6FC0, FreeEntry),
                    PrepareDelivery() };
                lifetime.Prepared();
                foreach (var entry in entries)
                {
                    entry.RequirePreparedOriginal();
                    lifetime.BeforeEnable();
                    entry.Hook.Enable();
                    entry.RequireOwnedInstalled();
                }
                if (!worker.IsInstalled || !capacity.IsInstalled || !free.IsInstalled || !delivery.IsInstalled)
                    throw new InvalidOperationException("Medium hooks did not activate together.");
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
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler("ByzantineMediumEconomy", _ => { lock (Gate) { PruneRacks(); return State.Save(); } },
                    (bytes, _) => { lock (Gate) { State.Clear(); State.Load(bytes); } }, () => { lock (Gate) State.Clear(); }))
                    throw new InvalidOperationException("Medium economy save handler already registered.");
                saveRegistered = true;
                lifetime.PublishFeature();
                Ready = true;
                try { log.LogInfo($"Medium economy ready: pinned native worker/capacity/delivery hooks; {Yield} suits/iron, native forging time, buy {BuyPrice}/sell {SellPrice}. Separate saved stock; singleplayer."); }
                catch { }
            }
            catch (Exception startupError)
            {
                // Retention is not successful startup or safe continued gameplay.
                // Do not unregister save/companions or reinterpret Medium as Heavy.
                if (lifetime.RetainGraph)
                    throw new ArmorerRestartRequiredException("Medium native activation failed; owner and feature state retained until process exit. Continued gameplay is unqualified; restart required.", startupError);
                try { ReleasePrepared(); }
                catch (Exception cleanupError)
                {
                    lifetime.UnverifiedRelease();
                    throw new ArmorerRestartRequiredException("Medium preparation failed and cleanup is unverified; complete owner graph retained; restart required.",
                        new AggregateException(startupError, cleanupError));
                }
                throw;
            }
        }

        public void Dispose()
        {
            lock (Gate)
            {
                if (disposed) return;
                // Refuse before Ready, ledger, registrations or native entries change.
                lifetime.RequirePreparedRelease();
                try { ReleasePrepared(); }
                catch { lifetime.UnverifiedRelease(); throw; }
            }
        }

        private void ReleasePrepared()
        {
            lifetime.RequirePreparedRelease();
            if (saveRegistered || subscriptions.Count != 0)
                throw new InvalidOperationException("Medium feature bindings exist; prepared-only release is unavailable.");
            if (preparationStarted && entries == null)
                throw new InvalidOperationException("Incomplete hook publication prevents verified prepared-resource release.");
            if (entries != null)
                foreach (var entry in entries) entry.RequirePreparedOriginal();
            hooks?.Dispose(); // no Enable attempt: never use this as live unpatch
            if (entries != null)
                foreach (var entry in entries)
                {
                    if (entry.Hook.State != HookState.Disposed || entry.Hook.IsInstalled)
                        throw new InvalidOperationException("Prepared Medium hook disposal is unverified.");
                    entry.RequireOriginal();
                }
            region?.Dispose();
            lifetime.ReleasedPrepared(); disposed = true;
        }

        // The pinned NativeX64 1.5.0 backend publishes these values at preparation.
        // Expected bytes are derived BEFORE Enable, never copied from a live patch.
        // Actual displaced length controls the span; bounded original windows come
        // from FBCB9319 CrusaderDE.dll (source-contract/ORIGINAL_ENTRY_WINDOWS.json).
        private const string WorkerEntry = "48895c241048897424185741544155415641574883ec40833d427c4308004c8d2dabb46a0648633d68337f0041bf0200000074104869cf90040000664689bc29";
        private const string CapacityEntry = "4c8bc14863ca4869c12c030000664283bc002e0100000b0f85ff000000664283bc002c010000020f85ef000000420fbf840032010000413bc10f85dd00000048";
        private const string FreeEntry = "4c63c24969c02c0300006683bc082c010000020f85d30000006683bc082e0100000b0f85c40000004969c0cb000000ba320000002b9481dc0100002b9481d801";

        private sealed class EntryContract
        {
            internal readonly IHook Hook;
            private readonly byte[] original, installed;
            internal EntryContract(IHook hook, byte[] original, byte[] installed)
            { Hook = hook; this.original = original; this.installed = installed; }
            private void RequireBytes(byte[] expected)
            {
                for (int i = 0; i < expected.Length; i++)
                    if (Marshal.ReadByte(new IntPtr(unchecked((long)Hook.TargetAddress)), i) != expected[i])
                        throw new InvalidOperationException("Medium native entry ownership mismatch at " + Hook.Name + ".");
            }
            internal void RequireOriginal() { RequireBytes(original); }
            internal void RequirePreparedOriginal()
            {
                if (Hook.State != HookState.Prepared || Hook.IsInstalled)
                    throw new InvalidOperationException("Medium hook is not prepared/uninstalled: " + Hook.Name);
                RequireOriginal();
            }
            internal void RequireOwnedInstalled()
            {
                if (!Hook.IsInstalled || Hook.State != HookState.Installed)
                    throw new InvalidOperationException("Medium hook installation is unverified: " + Hook.Name);
                RequireBytes(installed);
            }
        }

        private EntryContract PrepareDetour<T>(IDetour<T> published, T callback, int rva, string source) where T : Delegate
        {
            var hook = published as NativeDetour<T>;
            ulong address = unchecked((ulong)imageBase.ToInt64()) + (uint)rva;
            if (hook == null || hook.TargetAddress != address || hook.State != HookState.Prepared || hook.IsInstalled ||
                hook.TrampolineAddress == IntPtr.Zero || hook.TrampolineSize <= 0 ||
                hook.OriginalEntryPointAddress != hook.TrampolineAddress ||
                hook.HookEntryPointAddress != Marshal.GetFunctionPointerForDelegate(callback))
                throw new InvalidOperationException("Unexpected prepared Medium detour contract.");
            ulong callbackAddress = unchecked((ulong)hook.HookEntryPointAddress.ToInt64());
            int count = hook.DisplacedByteCount;
            var original = OriginalPrefix(source, count);
            // Ownership and the actual native slot read stay in the owner.
            // Only numeric byte construction is shared with source-linked checks.
            if (hook.Scheme == DetourScheme.Indirect && (hook.PointerSlot == IntPtr.Zero ||
                unchecked((ulong)Marshal.ReadInt64(hook.PointerSlot)) != callbackAddress))
                throw new InvalidOperationException("Medium indirect pointer slot changed.");
            byte[] patch = MediumEntryPatch.Build(hook.Scheme, count, address, callbackAddress,
                unchecked((ulong)hook.PointerSlot.ToInt64()));
            var contract = new EntryContract(hook, original, patch);
            contract.RequirePreparedOriginal();
            return contract;
        }

        private EntryContract PrepareDelivery()
        {
            var hook = delivery.PublishedHook;
            if (hook == null || hook.TargetAddress != unchecked((ulong)imageBase.ToInt64()) + MediumDeliveryHook.EntryRva ||
                hook.DisplacedByteCount != MediumDeliveryHook.Span || hook.StubAddress == IntPtr.Zero)
                throw new InvalidOperationException("Unexpected prepared Medium delivery aperture.");
            var contract = new EntryContract(hook, OriginalPrefix(MediumDeliveryHook.EntryBytes, MediumDeliveryHook.Span),
                CodePatch.BuildAbsoluteJump(unchecked((ulong)hook.StubAddress.ToInt64()), MediumDeliveryHook.Span));
            contract.RequirePreparedOriginal(); return contract;
        }
        private static byte[] OriginalPrefix(string source, int count)
        {
            if (count < 1 || count > 64 || count > source.Length / 2)
                throw new InvalidOperationException("Medium displaced span exceeds its pinned original window.");
            var bytes = new byte[count];
            for (int i = 0; i < count; i++) bytes[i] = Convert.ToByte(source.Substring(i * 2, 2), 16);
            return bytes;
        }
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
            MediumOwnerLifetime.EnterCallback();
            try
            {
                try { if (Ready && SinglePlayer && Rack(slot, out var rack)) amount = checked(amount + State.Count(rack)); }
                catch (Exception e) { Warn(e); return 0; }
                return nativeCapacity(manager, slot, good, owner, amount);
            }
            finally { MediumOwnerLifetime.ExitCallback(); }
        }
        private int GetFree(IntPtr manager, int slot)
        {
            MediumOwnerLifetime.EnterCallback();
            try
            {
                int native = nativeFree(manager, slot);
                try { return Ready && SinglePlayer && Rack(slot, out var rack) ? Math.Max(0, native - State.Count(rack)) : native; }
                catch (Exception e) { Warn(e); return 0; }
            }
            finally { MediumOwnerLifetime.ExitCallback(); }
        }
        private void UpdateWorker()
        {
            MediumOwnerLifetime.EnterCallback();
            try
            {
                // Never forward an active startup/disposal window without a frame.
                if (!Ready) return;
                if (!Monitor.IsEntered(Gate)) { WarnEntry(); return; }
                activeWorkers++;
                Frame previous = current; current = null;
                try { UpdateWorkerSerialized(); }
                catch (Exception error) { Warn(error); }
                finally { current = previous; activeWorkers--; }
            }
            finally { MediumOwnerLifetime.ExitCallback(); }
        }
        private void UpdateWorkerSerialized()
        {
            if (!SinglePlayer)
            {
#if BYZ_PROTECTED_CARRIER_BINDING
                if (Volatile.Read(ref protectedCarrier) != null)
                {
                    Volatile.Write(ref protectedCarrierResult, ProtectedCarrierOriginalResult.Refused(0,
                        "The protected carrier requires its admitted single-player world."));
                    return;
                }
#endif
                nativeWorker();
                return;
            }
            GameUnit* u = null; GameBuilding* b = null; uint savedIron = 0; bool maskedIron = false;
            Frame previous = current;
            try
            {
                int slot = Marshal.ReadInt32(IntPtr.Add(imageBase, 0x9302C4));
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(slot, out u) || u == null || u->r_GlobalId == 0 ||
                    (IntPtr)u != IntPtr.Add(imageBase, 0x67E8400 + 0x65C + slot * 0x490)) { WarnEntry(); return; }
#if BYZ_PROTECTED_CARRIER_BINDING
                var binding = Volatile.Read(ref protectedCarrier);
                if (binding != null)
                {
                    // A published protected owner must refuse unknown phases.
                    // Falling through here would touch the ordinary mutable ledger.
                    try
                    {
                        if (!binding.TryOpen(slot, out var call, out string reason) || call == null)
                        {
                            Volatile.Write(ref protectedCarrierResult, ProtectedCarrierOriginalResult.Refused(slot, reason));
                            return;
                        }
                        current = new Frame { ProtectedCarrier = call };
                        Volatile.Write(ref protectedCarrierResult, call.Run(nativeWorker.Invoke));
                    }
                    catch (Exception error)
                    {
                        Volatile.Write(ref protectedCarrierResult, ProtectedCarrierOriginalResult.Refused(slot,
                            "The protected Original failed before returning a result.", error));
                    }
                    return;
                }
#endif
                State.Batches.TryGetValue(u->r_GlobalId, out var batch);
                if (batch != null && (batch.WorkerSlot != slot || batch.Workshop.Owner != u->r_ControllableForPlayerId))
                {
                    // A stale/captured Medium carrier is not unclaimed Heavy.
                    // Preserve its ledger/load for explicit failure handling.
                    if (batch.Phase == BatchPhase.Carrying) { WarnEntry(); return; }
                    State.Batches.Remove(u->r_GlobalId); batch = null;
                }
                int workshopSlot = u->r_LinkedProductionBuildingId;
                bool workshopValid = Building(workshopSlot, out b) && b->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP &&
                    b->r_GlobalId == u->r_LinkedProductionBuildingGlobalId && Identity(b).Valid;
                // A load already being carried still belongs to its batch if its workshop is gone.
                // Never let destruction turn those suits into native Heavy armor.
                if (!workshopValid && batch?.Phase != BatchPhase.Carrying)
                {
                    if (batch != null) { WarnEntry(); return; }
                    nativeWorker(); return;
                }
                var id = batch?.Phase == BatchPhase.Carrying ? batch.Workshop : Identity(b);
                if (batch != null && batch.Phase != BatchPhase.Carrying && !batch.Workshop.Equals(id)) { State.Batches.Remove(u->r_GlobalId); batch = null; }
                ushort before = u->r_AIState;
                if (batch == null && before == 6 && workshopValid)
                {
                    batch = State.AdoptReady(id, slot, u->r_GlobalId);
                }
                current = new Frame { UnitSlot = slot, WorkshopSlot = batch?.Phase == BatchPhase.Carrying ? batch.WorkshopSlot : workshopSlot,
                    Workshop = id, Batch = batch, BeforeState = before,
                    Economy = this, NativeWorker = (IntPtr)u, WorkerGlobal = u->r_GlobalId,
                    DeliveryClaimed = batch?.Phase == BatchPhase.Carrying };
                savedIron = workshopValid ? b->r_IronIngotsAmount : 0;
                // Finish and carry the already-made batch before consuming another iron or changing its good.
                if (workshopValid && before == 6 && (batch?.Phase == BatchPhase.Ready || (choices.Get(id) == ArmorChoice.Medium && b->r_ArmouryMetalArmorAmount > 0)))
                { b->r_IronIngotsAmount = 0; maskedIron = true; }
                if (batch?.Phase == BatchPhase.Carrying)
                {
                    SetCarry(u, batch.Carried);
                    int dest = *(ushort*)((byte*)u + 0x332); uint targetGlobal = *(uint*)((byte*)u + 0x9C);
                    if (before == 8 && (!Rack(dest, out var rack) || rack.Identity.Global != targetGlobal || rack.Identity.Owner != id.Owner || State.Free(rack) == 0))
                    { u->r_AIState = 7; *(short*)((byte*)u + 0x2C4) = 0; }
                }
                nativeWorker();
                FlushDelivery(current);
                if (current.DeliveryClaimed && (!FrameWorker(current, false, out u) ||
                    !State.Batches.TryGetValue(batch.WorkerGlobal, out var stillTracked) ||
                    !ReferenceEquals(stillTracked, batch))) return;
                if (batch == null && before == 6 && u->r_AIState == 5 && !maskedIron && savedIron > 0 && b->r_IronIngotsAmount == savedIron - 1 && choices.Get(id) == ArmorChoice.Medium)
                {
                    batch = new MediumBatch { WorkerSlot = slot, WorkerGlobal = u->r_GlobalId, WorkshopSlot = workshopSlot, Workshop = id, Phase = BatchPhase.Forging, Yield = Yield };
                    State.Batches.Add(batch.WorkerGlobal, batch);
                    log.LogInfo($"Medium batch started: worker={slot}/{batch.WorkerGlobal} workshop={id.Global}; iron debited once.");
                }
                if (batch != null)
                {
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
            // In particular, frame/allocation/identity failure before entry must
            // not run known Medium through native Heavy without cancellation.
            catch (Exception e) { Warn(e); }
            // No second Original call after any pre-entry or post-entry failure.
            finally { if (maskedIron && b != null) b->r_IronIngotsAmount = savedIron; current = previous; }
        }
        private void WarnEntry()
        {
            if (warned) return; warned = true;
            try { log.LogError("Medium worker refused: engine lock, native identity or cancellable frame unavailable; native call skipped."); }
            catch { }
        }
        private static ulong DispatchDelivery()
        {
            MediumOwnerLifetime.EnterCallback();
            try
            {
                Frame f = current;
#if BYZ_PROTECTED_CARRIER_BINDING
                if (f?.ProtectedCarrier != null) return (ulong)f.ProtectedCarrier.Dispatch();
                var workerOwner = Volatile.Read(ref processOwner);
                if (workerOwner != null && Volatile.Read(ref workerOwner.protectedCarrier) != null)
                    return (ulong)MediumDeliveryOutcome.Retry;
#endif
                if (f == null || !f.DeliveryClaimed) return (ulong)MediumDeliveryOutcome.Native;
                try { return f.Economy.DecideDelivery(f); }
                catch (Exception error)
                {
                    // Last managed boundary: no logger/UI call or exception escapes.
                    f.DeliveryError = error; f.DeliveryFault = MediumDeliveryFault.CallbackException;
                    return (ulong)(f.DeliveryCommitted ? MediumDeliveryOutcome.VirtualCommitted : MediumDeliveryOutcome.Retry);
                }
            }
            finally { MediumOwnerLifetime.ExitCallback(); }
        }
        private bool FrameWorker(Frame f, bool active, out GameUnit* unit)
        {
            unit = null;
            if (!Monitor.IsEntered(Gate) || f.UnitSlot <= 0 || f.WorkerGlobal == 0 ||
                (active && Marshal.ReadInt32(IntPtr.Add(imageBase, 0x9302C4)) != f.UnitSlot) ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(f.UnitSlot, out unit) || unit == null ||
                (IntPtr)unit != f.NativeWorker ||
                (IntPtr)unit != IntPtr.Add(imageBase, 0x67E8400 + 0x65C + f.UnitSlot * 0x490) ||
                unit->r_GlobalId != f.WorkerGlobal || unit->r_ControllableForPlayerId != f.Workshop.Owner ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_UnitChimp != eChimps.CHIMP_TYPE_ARMOURER)
            { unit = null; return false; }
            return true;
        }
        private ulong RetryDelivery(Frame f, GameUnit* unit)
        {
            f.DeliveryRetry = true;
            // Earlier Rack/API/decision work can reenter. Revalidate immediately
            // before writes; never trust the pointer that preceded that work.
            if (unit != null && FrameWorker(f, false, out var fresh) && fresh == unit &&
                f.Batch != null && f.Batch.Phase == BatchPhase.Carrying &&
                f.Batch.WorkerSlot == f.UnitSlot && f.Batch.WorkerGlobal == f.WorkerGlobal &&
                f.Batch.Workshop.Equals(f.Workshop) && f.Batch.WorkshopSlot == f.WorkshopSlot &&
                State.Batches.TryGetValue(f.WorkerGlobal, out var tracked) && ReferenceEquals(tracked, f.Batch) &&
                f.Batch.Carried > 0 && f.Batch.Carried <= 100 &&
                fresh->r_GlobalId == f.WorkerGlobal && fresh->r_ControllableForPlayerId == f.Workshop.Owner &&
                fresh->r_AliveState == AliveState.IsAlive && fresh->r_UnitChimp == eChimps.CHIMP_TYPE_ARMOURER &&
                (fresh->r_AIState == 8 || fresh->r_AIState == 7))
            {
                SetCarry(fresh, f.Batch.Carried);
                fresh->r_AIState = 7; *(short*)((byte*)fresh + 0x2C4) = 0;
            }
            return (ulong)MediumDeliveryOutcome.Retry;
        }
        private ulong DecideDelivery(Frame f)
        {
            GameUnit* unit = null;
            try
            {
                if (f.DeliveryVisited)
                { f.DeliveryFault = MediumDeliveryFault.RepeatedDispatch; return RetryDelivery(f, null); }
                f.DeliveryVisited = true;
                if (!Monitor.IsEntered(Gate))
                { f.DeliveryFault = MediumDeliveryFault.NotSerialized; return RetryDelivery(f, null); }
                if (!FrameWorker(f, true, out unit))
                { f.DeliveryFault = MediumDeliveryFault.WorkerIdentity; return RetryDelivery(f, null); }
                if (!Ready || disposed || !SinglePlayer)
                { f.DeliveryFault = MediumDeliveryFault.NotReady; return RetryDelivery(f, unit); }
                int destination = *(ushort*)((byte*)unit + 0x332);
                uint global = *(uint*)((byte*)unit + 0x9C);
                if (!Rack(destination, out var rack))
                { f.DeliveryFault = MediumDeliveryFault.DestinationIdentity; return RetryDelivery(f, unit); }
                var live = new MediumDeliveryWorker(f.UnitSlot, unit->r_GlobalId,
                    (byte)unit->r_ControllableForPlayerId, unit->r_AIState, Carry(unit), destination, global);
                f.DeliveredSlot = destination; f.DeliveredGlobal = global;
                f.CarriedAfterCommit = f.Batch.Carried - 1;
                var outcome = MediumDeliveryDecision.Decide(true, Gate, State, f.Batch,
                    f.UnitSlot, f.WorkshopSlot, f.Workshop, live, rack, out var fault);
                f.DeliveryFault = fault;
                if (outcome == MediumDeliveryOutcome.VirtualCommitted)
                {
                    // No fallible work after commit and before the committed code.
                    f.DeliveryCommitted = true;
                    return (ulong)MediumDeliveryOutcome.VirtualCommitted;
                }
                return RetryDelivery(f, unit);
            }
            catch (Exception error)
            {
                f.DeliveryError = error; f.DeliveryFault = MediumDeliveryFault.CallbackException;
                if (f.DeliveryCommitted) return (ulong)MediumDeliveryOutcome.VirtualCommitted;
                return RetryDelivery(f, unit);
            }
        }
        private void FlushDelivery(Frame f)
        {
            if (!f.DeliveryVisited) return;
            // The original worker has returned. Reconfirm identity before retry
            // repair or display work; the frame records only this call's commit.
            if (!f.DeliveryCommitted && FrameWorker(f, false, out var unit)) RetryDelivery(f, unit);
            if (f.DeliveryError != null) Warn(f.DeliveryError);
            if (!f.DeliveryCommitted) return;
            try
            {
                if (Rack(f.DeliveredSlot, out var rack) && rack.Identity.Global == f.DeliveredGlobal &&
                    rack.Identity.Owner == f.Workshop.Owner) RevealStockChange(f.DeliveredSlot);
                log.LogInfo($"Medium delivery committed: worker={f.UnitSlot} armory={f.DeliveredGlobal} quantity=1 carried={f.CarriedAfterCommit}.");
            }
            catch (Exception error) { Warn(error); }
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
                }
                if (e.AddAmount > 0 && e.Capacity > 0 && Rack(e.BuildingId, out var live) && live.Identity.Global == (uint)e.BuildingGlobalId && State.Count(live) > 0)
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
            if (!Ready) { reason = "Medium economy is not ready."; return false; }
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
        private void Warn(Exception e) { if (warned) return; warned = true; try { log.LogError("Medium economy native callback: " + e); } catch { } }
        private static void RevealStockChange(int slot)
        {
            // AF314/AF31C and other native market branches start this display timer.
            // The native Armory update decides visibility; this does not change goods.
            if (Building(slot, out var b)) *(ushort*)((byte*)b + 0xA4) = 100;
        }
    }
}
