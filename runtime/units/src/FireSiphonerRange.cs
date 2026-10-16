using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Assembly;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Context;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Linq;
using System.Runtime.InteropServices;

namespace ByzantineUnits
{
    // Exact-ID range at target acquisition and at the native target-in-range test.
    // Does not set the shared Fire Thrower range table or SE's per-carrier override.
    internal sealed unsafe class FireSiphonerRange : IDisposable
    {
        internal const int SearchSiteRva = 0x18EB2F, RangeRva = 0x19B630;
        internal const int SearchEntryRva = 0x18E9A0, PlanRva = 0x196280, ReadyRangeRva = 0x171049;
        internal const string SearchEntrySha256 = "fb64a45579f2f1dc2f269ae907e5aecb4d8ebc9b2b1f28b86fb338161fe1bb89";
        internal const string PlanSha256 = "b85a549852b138ff6766b08f9ca7bab9b68dfd8c83e8c721864fe0806c52c09d";
        internal const string ReadySha256 = "70cac045cbec00d3e4ba792cdcb68a69385063e41ad6d4e43859b983b6fdc249";
        internal const string SearchSha256 = "7a5ae86f16bdebfb87417e8d3586f771b2dbe6e83982307eca9e8321e3e815dd";
        internal const string RangeSha256 = "09ca73a0cf65832151f0b031eeaed1ad3ceb2e0ffba8c6ec77b1e6e84a47bf60";
        internal static readonly byte[] SearchBytes = { 0x0F,0xAF,0xC0,0x89,0x44,0x24,0x54,0x42,0x0F,0xB7,0x84,0x06,0xF4,0x09,0x00,0x00 };
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int RangeDelegate(IntPtr manager, int source, int target);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int SearchDelegate(IntPtr manager, int source);
        private readonly UnitPlacement placement;
        private readonly ManualLogSource log;
        private readonly IntPtr manager;
        private readonly HookHandle<X64InlineHook> search = new HookHandle<X64InlineHook>();
        private readonly DetourHandle<RangeDelegate> range = new DetourHandle<RangeDelegate>();
        private readonly DetourHandle<SearchDelegate> acquire = new DetourHandle<SearchDelegate>();
        private readonly HookHandle<X64InlineHook> ready = new HookHandle<X64InlineHook>();
        private readonly ContextHookDelegate searchCallback;
        private readonly RangeDelegate rangeCallback;
        private readonly SearchDelegate acquireCallback;
        private readonly ContextHookDelegate readyCallback;
        private readonly FireSiphonerPlanner planner;
        private readonly System.Collections.Generic.Dictionary<int,long> lastPlan = new System.Collections.Generic.Dictionary<int,long>();
        private int approachNotes;
        private readonly ScanRegion region;
        private readonly HookTransaction transaction;
        private bool disposed, warned;

        internal FireSiphonerRange(ManualLogSource log, UnitPlacement placement, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log; this.placement = placement;
            manager = IntPtr.Add(imageBase, FireDamageHook.UnitManagerRva);
            NativeGuard.RequirePinnedDll(imageBase);
            NativeGuard.RequireImageBytes(image, SearchSiteRva, 16, SearchSha256, "post-SE target-search radius");
            NativeGuard.RequireImageBytes(image, RangeRva, 64, RangeSha256, "ranged target distance test");
            NativeGuard.RequireImageBytes(image, SearchEntryRva, 64, SearchEntrySha256, "native ordered target search");
            NativeGuard.RequireImageBytes(image, PlanRva, 64, PlanSha256, "native path request");
            NativeGuard.RequireImageBytes(image, ReadyRangeRva, 32, ReadySha256, "native attack-ready range comparison");
            RequireUnchanged(imageBase,image,RangeRva);
            RequireUnchanged(imageBase,image,SearchEntryRva);
            RequireUnchanged(imageBase,image,ReadyRangeRva);
            // The planner is callable through the SE's named wrapper. It is
            // not our patch site: requiring pristine live bytes here rejects
            // the SE's own required move-order detour before combat can start.
            planner = new FireSiphonerPlanner(log, manager);
            if (Marshal.SizeOf<GameUnit>() != 0x490 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AIState)).ToInt32() != 0x2bc ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AI_LastIssuedTribeCommand)).ToInt32() != 0x398 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AI_ContextTargetUnitId)).ToInt32() != 0x39a ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AI_ContextTargetUnitGlobalId)).ToInt32() != 0x39c ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_TargetTilePositionX2)).ToInt32() != 0xe8 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_TargetTilePositionY2)).ToInt32() != 0xea ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_PathPlanStateBitFlags)).ToInt32() != 0xf2 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_PathPlanLength)).ToInt32() != 0xf8)
                throw new InvalidOperationException("Fire Siphoner native pursuit unit layout differs.");
            var live = new byte[SearchBytes.Length]; Marshal.Copy(IntPtr.Add(imageBase, SearchSiteRva), live, 0, live.Length);
            // Enumerable, as installed: LangVersion preview (FrameArt's field keyword) would bind MemoryExtensions.
            if (!Enumerable.SequenceEqual(live, SearchBytes)) throw new InvalidOperationException("Fire Siphoner range site already changed; refusing overlapping patch.");
            searchCallback = OnSearch; rangeCallback = InRange; acquireCallback = Acquire; readyCallback = OnReadyRange;
            region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (Fire Siphoner exact range)");
            transaction = new HookTransaction(region, null, new HookTransactionOptions
            {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true,
            });
            try
            {
                transaction.AddContextHook(search, HookTarget.FromRva(SearchSiteRva), searchCallback,
                    new ContextHookOptions { Registers = X64SmartCPUContextRegs.Volatile, ErrorMode = CallbackErrorMode.LogAndContinue });
                transaction.AddDetour(range, HookTarget.FromRva(RangeRva), rangeCallback);
                transaction.AddDetour(acquire, HookTarget.FromRva(SearchEntryRva), acquireCallback);
                transaction.AddContextHook(ready,HookTarget.FromRva(ReadyRangeRva),readyCallback,
                    new ContextHookOptions { Registers = X64SmartCPUContextRegs.Volatile | X64SmartCPUContextRegs.RBX | X64SmartCPUContextRegs.R12,
                        ErrorMode = CallbackErrorMode.LogAndContinue });
                if (!transaction.Commit().IsCompleteSuccess || !search.IsInstalled || !range.IsInstalled || !acquire.IsInstalled || !ready.IsInstalled)
                    throw new InvalidOperationException("Fire Siphoner range hooks did not install.");
            }
            catch { Dispose(); throw; }
        }

        private bool ExactSource(int id) => !disposed && placement.IsReady && !GameNetworkAPI.IsMultiplayerGame() &&
            placement.TryReadTag(id, out int global, out UnitVariant variant, out _, out _) &&
            variant.Key == FireSiphonerFlames.Key && placement.IsLiveFireSiphoner(id, global, out _);
        private static void RequireUnchanged(IntPtr imageBase,ReadOnlySpan<byte> image,int entry)
        {
            var bytes = new byte[16]; Marshal.Copy(IntPtr.Add(imageBase,entry),bytes,0,bytes.Length);
            // Enumerable, as installed: LangVersion preview (FrameArt's field keyword) would bind MemoryExtensions.
            if (!Enumerable.SequenceEqual(bytes, image.Slice(entry,16).ToArray()))
                throw new InvalidOperationException("Fire Siphoner approach site already changed at " + entry.ToString("X"));
        }

        private void OnSearch(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                var registers = context.Pointer;
                // RDX is the source ID throughout this block (saved in R15 at entry).
                // EAX is radius after SE's optional per-type override, before imul eax,eax.
                if (registers != null && registers->R8 == unchecked((ulong)manager.ToInt64()) &&
                    ExactSource((int)registers->RDX)) registers->RAX = FireStreamRule.RangeTiles;
            }
            catch (Exception ex) { Warn(ex); }
        }
        private void OnReadyRange(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                var registers = context.Pointer;
                // After lea eax,[r10+11], before the native square/comparison.
                if (registers != null && registers->R12 == unchecked((ulong)manager.ToInt64()) && ExactSource((int)registers->RBX))
                    registers->RAX = (uint)(FireStreamRule.RangeTiles + (int)registers->R10);
            }
            catch (Exception ex) { Warn(ex); }
        }
        private int Acquire(IntPtr manager, int source)
        {
            try
            {
                if (manager == this.manager && ExactSource(source) &&
                    GameUnitManagerAPI.Instance.TryGetUnitById(source,out GameUnit* a) && a != null &&
                    a->r_AI_LastIssuedTribeCommand == 4 && a->r_AI_ContextTargetUnitId > 0 &&
                    GameUnitManagerAPI.Instance.TryGetUnitById(a->r_AI_ContextTargetUnitId,out GameUnit* b) && b != null &&
                    FireStreamRule.CanPursue(a->r_AI_LastIssuedTribeCommand,b->r_GlobalId,a->r_AI_ContextTargetUnitGlobalId,
                        b->r_AliveState == AliveState.IsAlive,(byte)a->r_ControllableForPlayerId == (byte)b->r_ControllableForPlayerId) &&
                    FireStreamRule.PursuitPoint(a->r_CurrentWorldPositionX,a->r_CurrentWorldPositionY,
                        b->r_CurrentWorldPositionX,b->r_CurrentWorldPositionY,out int x,out int y))
                {
                    int global = (int)a->r_GlobalId;
                    long tick = UnitSprites.SimulationTick;
                    if (lastPlan.TryGetValue(global,out long last) && tick >= last && tick-last < 40) return 0;
                    if (lastPlan.Count >= 64 && !lastPlan.ContainsKey(global)) lastPlan.Clear();
                    lastPlan[global] = tick;
                    int targetId = a->r_AI_ContextTargetUnitId, originalState = (int)a->r_AIState;
                    uint targetGlobal = b->r_GlobalId;
                    byte owner = (byte)a->r_ControllableForPlayerId, targetOwner = (byte)b->r_ControllableForPlayerId;
                    long planned;
                    bool requestedRoute;
                    try { planned = planner.Plan(source,x,y,0,out requestedRoute); }
                    catch (Exception ex) { Warn(ex); return 0; }
                    // SE callbacks may redirect a path, cancel the order, or
                    // recycle either ID. Reread both units after the wrapper;
                    // never force the original record into moving from an
                    // unrelated request or a subscriber's positive result.
                    GameUnit* live = null, target = null;
                    bool accepted = planned > 0 && requestedRoute && ExactSource(source) &&
                        placement.IsLiveFireSiphoner(source,global,out _) &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(source,out live) && live != null &&
                        live->r_GlobalId == (uint)global && (byte)live->r_ControllableForPlayerId == owner &&
                        ((int)live->r_AIState == originalState || live->r_AIState == 101) &&
                        live->r_AI_LastIssuedTribeCommand == 4 && live->r_AI_ContextTargetUnitId == targetId &&
                        live->r_AI_ContextTargetUnitGlobalId == targetGlobal &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(targetId,out target) && target != null &&
                        target->r_GlobalId == targetGlobal && target->r_AliveState == AliveState.IsAlive &&
                        (byte)target->r_ControllableForPlayerId == targetOwner && targetOwner != owner &&
                        live->r_TargetTilePositionX2 == x && live->r_TargetTilePositionY2 == y &&
                        (live->r_PathPlanStateBitFlags & 2) != 0 && live->r_PathPlanLength > 0;
                    if (accepted) live->r_AIState = 101;
                    if (approachNotes < 12)
                    {
                        approachNotes++;
                        log.LogInfo((accepted ? "fire_approach" : "fire_approach_refused") +
                            " source_global=" + global + " target_global=" + targetGlobal +
                            " destination=" + x + "," + y + " native_plan=" + planned +
                            " requested_route=" + (requestedRoute ? 1 : 0) + " command_preserved=" + (accepted ? 4 : 0));
                    }
                    // Existing native callers retain state101 before starting an
                    // attack. Do not replace the player's order with a Move order.
                    return accepted ? 1 : 0;
                }
            }
            catch (Exception ex) { Warn(ex); }
            return acquire.Original(manager,source);
        }
        private int InRange(IntPtr manager, int source, int target)
        {
            try
            {
                if (manager == this.manager && ExactSource(source) && GameUnitManagerAPI.Instance.TryGetUnitById(source, out GameUnit* a) && a != null &&
                    GameUnitManagerAPI.Instance.TryGetUnitById(target, out GameUnit* b) && b != null)
                {
                    int dx = a->r_CurrentWorldPositionX - b->r_CurrentWorldPositionX;
                    int dy = a->r_CurrentWorldPositionY - b->r_CurrentWorldPositionY;
                    return FireStreamRule.InReach(dx,dy) ? 1 : 0;
                }
            }
            catch (Exception ex) { Warn(ex); }
            return range.Original(manager, source, target);
        }
        private void Warn(Exception ex)
        {
            if (warned) return; warned = true;
            try { log.LogWarning("Fire Siphoner exact-range check failed; this check remains native. " + ex); } catch { }
        }
        public void Dispose()
        {
            if (disposed) return; disposed = true;
            try { transaction?.Dispose(); } finally { region?.Dispose(); }
        }
    }
}
