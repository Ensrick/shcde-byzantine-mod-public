using BepInEx.Logging;
using R3;
using RedBird.Core.Memory;
using SHCDESE.API;
using SHCDESE.Detours;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using System;
using System.Threading;

namespace ByzantineMountedHybrid
{
    /// <summary>
    /// Calls the Script Extender's named move planner, including its Pre/Post
    /// events. This component never patches the planner or calls its Original
    /// trampoline directly. The SE wrapper's result is Int64, not Int32.
    /// </summary>
    internal sealed unsafe class NativePlanner
    {
        private readonly IntPtr expectedManager;

        internal NativePlanner(ManualLogSource log, IntPtr expectedManager)
        {
            this.expectedManager = expectedManager;
            RequireReady();
            log.LogInfo("[HYBRID] planner route=SE.BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl " +
                "return=Int64 hook_installed=true; combat subscriptions initialize next.");
        }

        internal long Plan(int source, int x, int y, int flags, out bool requestedRouteAccepted)
        {
            requestedRouteAccepted = false;
            // Recheck the dependency before a native call rather than assuming
            // an installed hook can never be withdrawn after initialization.
            NativePointer<GameUnitManager> manager = RequireReady();
            UnitMoveHereEventArgs pre = null, post = null;
            int preCount = 0, postCount = 0, thread = Thread.CurrentThread.ManagedThreadId;
            // Keep the actual mutable Pre object until the complete SE wrapper
            // returns. Later observers may redirect or skip this request. A
            // nested call makes event ownership ambiguous, so never authorize
            // our state write from that observation; all SE events still run.
            using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(args =>
            {
                if (Thread.CurrentThread.ManagedThreadId != thread) return;
                if (args.Phase == EventHookPhase.Pre) { pre = args; preCount++; }
                else if (args.Phase == EventHookPhase.Post) { post = args; postCount++; }
            }))
            {
                long result = BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl(manager, source, x, y, flags);
                requestedRouteAccepted = preCount == 1 && postCount == 1 && pre != null && post != null &&
                    !pre.SkipOriginalFunction && pre.UnitId == source && pre.TileX == x && pre.TileY == y && pre.Unknown == flags &&
                    post.UnitId == source && post.TileX == x && post.TileY == y && post.Unknown == flags &&
                    BulkUnitDetours.c_game_unit_issueorder_movehere_hook != null &&
                    BulkUnitDetours.c_game_unit_issueorder_movehere_hook.IsInstalled &&
                    new IntPtr(GameUnitManagerAPI.Instance.GetUnitManager().Pointer) == expectedManager;
                return result;
            }
        }

        private NativePointer<GameUnitManager> RequireReady()
        {
            if (BulkUnitDetours.c_game_unit_issueorder_movehere_hook == null ||
                !BulkUnitDetours.c_game_unit_issueorder_movehere_hook.IsInstalled)
                throw new InvalidOperationException("Mounted hybrid SE move planner hook is not installed.");

            NativePointer<GameUnitManager> manager = GameUnitManagerAPI.Instance.GetUnitManager();
            if (expectedManager == IntPtr.Zero || manager.Pointer == null || new IntPtr(manager.Pointer) != expectedManager)
                throw new InvalidOperationException("Mounted hybrid SE move planner manager differs from the pinned unit manager.");
            return manager;
        }
    }
}
