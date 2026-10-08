using System;
using System.Reflection;
using R3;
using RedBird.Abstractions.Hooks.Transaction;
using SHCDESE.Detours;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;

// Runs the candidate's actual planner adapter and installed SE wrapper. Only
// the native planner body and game-manager initialization are fixture inputs;
// the dependency handle, R3 events, adapter guards and call route are real.
internal static class PlannerCases
{
    internal static void Run(StartupFixture fixture, Action<bool, string> check)
    {
        Type adapterType = fixture.Candidate.GetType("ByzantineUnits.FireSiphonerPlanner", true)!;
        MethodInfo plan = adapterType.GetMethod("Plan", BindingFlags.NonPublic | BindingFlags.Instance)!;
        Type damageType = fixture.Candidate.GetType("ByzantineUnits.FireDamageHook", true)!;
        int managerRva = (int)damageType.GetField("UnitManagerRva", BindingFlags.NonPublic | BindingFlags.Static)!.GetRawConstantValue()!;
        IntPtr manager = IntPtr.Add(fixture.ImageBase, managerRva);

        object Adapter(IntPtr expected) => Activator.CreateInstance(adapterType,
            BindingFlags.NonPublic | BindingFlags.Instance, null, new object[] { fixture.Log, expected }, null)!;
        bool lastAccepted = false;
        long Call(object adapter, int source = 7, int x = 3, int y = 6, int flags = 42)
        {
            object[] args = { source, x, y, flags, false };
            long result = (long)plan.Invoke(adapter, args)!;
            lastAccepted = (bool)args[4];
            return result;
        }

        fixture.ResetPlanner();
        var installed = BulkUnitDetours.c_game_unit_issueorder_movehere_hook;
        try
        {
            BulkUnitDetours.c_game_unit_issueorder_movehere_hook = null!;
            check(Rejected(() => Adapter(manager), "SE move planner hook is not installed"), "planner/missing named hook rejects initialization");
            BulkUnitDetours.c_game_unit_issueorder_movehere_hook = new DetourHandle<BulkUnitDetours.c_game_unit_issueorder_movehere_delegate>();
            check(Rejected(() => Adapter(manager), "SE move planner hook is not installed"), "planner/detached named hook rejects initialization");
        }
        finally { BulkUnitDetours.c_game_unit_issueorder_movehere_hook = installed; }

        check(Rejected(() => Adapter(IntPtr.Zero), "manager differs"), "planner/zero expected manager rejected");
        check(Rejected(() => Adapter(IntPtr.Add(manager, 8)), "manager differs"), "planner/different manager rejected");

        fixture.ResetPlanner();
        fixture.PlannerReturn = (1L << 40) + 17;
        int pre = 0, post = 0;
        using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e =>
        {
            if (e.Phase == EventHookPhase.Pre) pre++;
            else if (e.Phase == EventHookPhase.Post) post++;
        }))
        {
            long result = Call(Adapter(manager));
            var args = fixture.LastPlannerArgs;
            check(result == fixture.PlannerReturn && result > int.MaxValue, "planner/Int64 result preserves high bits");
            check(lastAccepted, "planner/unchanged observed route authorizes identity recheck");
            check(pre == 1 && post == 1 && fixture.PlannerCalls == 1, "planner/actual adapter invokes SE Pre/Original/Post exactly once");
            check(args.Manager == manager && args.Unit == 7 && args.X == 3 && args.Y == 6 && args.Flags == 42,
                "planner/native Original receives exact arguments");
        }

        fixture.ResetPlanner();
        fixture.PlannerReturn = 1;
        int mutatedPre = 0, mutatedPost = 0;
        bool originalPostArguments = false;
        using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e =>
        {
            if (e.Phase == EventHookPhase.Pre)
            {
                mutatedPre++;
                e.UnitId = 19; e.TileX = 210; e.TileY = 310; e.Unknown = 23;
            }
            else if (e.Phase == EventHookPhase.Post)
            {
                mutatedPost++;
                originalPostArguments = e.UnitId == 7 && e.TileX == 3 && e.TileY == 6 && e.Unknown == 42;
            }
        }))
        {
            check(Call(Adapter(manager)) == 1, "planner/Pre mutation preserves native result");
            check(!lastAccepted, "planner/redirected route does not authorize original-source state write");
            var args = fixture.LastPlannerArgs;
            check(args.Unit == 19 && args.X == 210 && args.Y == 310 && args.Flags == 23,
                "planner/Pre-mutated inputs reach native Original");
            check(mutatedPre == 1 && mutatedPost == 1 && fixture.PlannerCalls == 1 && originalPostArguments,
                "planner/SE Post event preserves its documented original-call inputs");
        }

        foreach (long skipResult in new[] { (1L << 40) + 7, long.MinValue })
        {
            fixture.ResetPlanner();
            int skipPre = 0, skipPost = 0;
            using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e =>
            {
                if (e.Phase == EventHookPhase.Pre)
                {
                    skipPre++; e.SkipOriginalFunction = true; e.ReturnValue = skipResult;
                }
                else if (e.Phase == EventHookPhase.Post) skipPost++;
            }))
            {
                long result = Call(Adapter(manager));
                check(result == skipResult, "planner/Pre skip preserves full signed Int64 result " + skipResult);
                check(!lastAccepted, "planner/Pre skip never authorizes original-source state write " + skipResult);
                check(skipPre == 1 && skipPost == 0 && fixture.PlannerCalls == 0,
                    "planner/Pre skip bypasses native Original and Post " + skipResult);
            }
        }

        fixture.ResetPlanner();
        fixture.PlannerReturn = 1;
        bool nested = false;
        using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e =>
        {
            if (e.Phase != EventHookPhase.Pre || nested) return;
            nested = true;
            try
            {
                BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl(fixture.UnitsAPI.GetUnitManager(), 19, 5, 9, 0);
            }
            finally { nested = false; }
        }))
        {
            check(Call(Adapter(manager)) == 1 && fixture.PlannerCalls == 2, "planner/nested native requests still forward once per request");
            check(!lastAccepted, "planner/nested event ownership ambiguity never authorizes original-source state write");
        }

        fixture.ResetPlanner();
        fixture.PlannerReturn = 1;
        check(Call(Adapter(manager)) == 1 && lastAccepted && fixture.PlannerCalls == 1,
            "planner/scoped observation disposes after nested request and later calls work");

        fixture.ResetPlanner();
        fixture.PlannerReturn = 0;
        int resultPre = 0, resultPost = 0;
        using (UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e =>
        {
            if (e.Phase == EventHookPhase.Pre) resultPre++;
            else if (e.Phase == EventHookPhase.Post) { resultPost++; e.ReturnValue = long.MaxValue; }
        }))
        {
            check(Call(Adapter(manager)) == long.MaxValue, "planner/Post subscriber result returned without truncation");
            check(resultPre == 1 && resultPost == 1 && fixture.PlannerCalls == 1,
                "planner/Post mutation does not duplicate native Original");
        }

        fixture.ResetPlanner();
        object started = Adapter(manager);
        installed = BulkUnitDetours.c_game_unit_issueorder_movehere_hook;
        try
        {
            BulkUnitDetours.c_game_unit_issueorder_movehere_hook = new DetourHandle<BulkUnitDetours.c_game_unit_issueorder_movehere_delegate>();
            check(Rejected(() => Call(started), "SE move planner hook is not installed"), "planner/hook withdrawal rejects later native call");
            check(fixture.PlannerCalls == 0, "planner/hook withdrawal never calls native Original");
        }
        finally { BulkUnitDetours.c_game_unit_issueorder_movehere_hook = installed; }
    }

    private static bool Rejected(Action action, string message)
    {
        try { action(); return false; }
        catch (TargetInvocationException e) when (e.InnerException is InvalidOperationException rejected)
        { return rejected.Message.Contains(message, StringComparison.Ordinal); }
        catch (InvalidOperationException rejected)
        { return rejected.Message.Contains(message, StringComparison.Ordinal); }
    }
}
