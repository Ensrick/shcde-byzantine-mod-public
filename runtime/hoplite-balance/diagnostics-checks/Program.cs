// Controlled engine boundary. Real complete Hoplite plugin Start, subscription,
// Diagnostics and movement execute; only VerifyBuild's call is explicitly adapted.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text.Json;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using ByzantineStats;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

internal static class DiagnosticBoundary
{
    internal static int Calls;
    internal static void VerifyBuild() { Calls++; }
}
internal static unsafe class Program
{
    private static readonly List<object> Rows = new();
    private static int failures;
    private static readonly Type Plugin = typeof(HopliteBalancePlugin);
    private static void Set(string name, object value)
    {
        var field = Plugin.GetField(name, BindingFlags.NonPublic | BindingFlags.Static)
            ?? throw new MissingFieldException(name);
        field.SetValue(null, value);
    }
    private static object Get(string name) =>
        Plugin.GetField(name, BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
    private static void Check(bool passed, string name)
    {
        Rows.Add(new { name, passed }); if (!passed) failures++;
    }
    private static string Counter(ManualLogSource log) =>
        string.Join("\n", log.Entries.FindAll(x => x.StartsWith("Hoplite balance counters:", StringComparison.Ordinal)));
    private static int CounterCount(ManualLogSource log) =>
        log.Entries.FindAll(x => x.StartsWith("Hoplite balance counters:", StringComparison.Ordinal)).Count;
    private static int Main(string[] args)
    {
        if (args.Length != 1 || File.Exists(args[0])) throw new ArgumentException("Fresh owned result required");
        var units = GameUnitManagerAPI.Instance.GetUnitsAsSpan(); units.Clear();
        Chainloader.PluginInfos.Add("ByzantinePreview", new PluginInfo { Instance = new PreviewBoundary() });
        var plugin = new HopliteBalancePlugin(); plugin.SimulateAwake();
        CrusaderLibrary.Instance.Load();
        var log = plugin.FixtureLog;
        var movement = (HopliteMovementRuntime)Get("movement");
        Check(DiagnosticBoundary.Calls == 1 && movement != null && Get("combat") == null,
            "actual Awake/LibraryLoaded/Start subscribes movement-only route");
        log.Entries.Clear(); GameTimeManagerAPI.Instance.Tick(399);
        Check(CounterCount(log) == 0, "counter remains bounded before tick400");
        GameTimeManagerAPI.Instance.Tick(400);
        Check(CounterCount(log) == 1 && Counter(log).Contains("Spearman-speed applications=0"),
            "movement-only zero applications emits once at tick400");
        Check(Counter(log).Contains("HP=0") && Counter(log).Contains("combat-present=False, movement-present=True"),
            "null combat is explicit, zero is not a working assertion");
        Check(units[0].r_GlobalId == 0 && units[0].r_CurrentSpeed == 0,
            "diagnostic zero sample never manufactures a unit or speed write");
        units[0] = new GameUnit { r_AliveState = AliveState.IsAlive, r_GlobalId = 101,
            r_UnitChimp = eChimps.CHIMP_TYPE_PIKEMAN, r_AIState = 101,
            r_PathPlanStateBitFlags = 2, r_CurrentPathPlanIndex = 0, r_PathPlanLength = 10,
            r_CurrentSpeed = 2, r_CurrentSpeed2 = 7, r_SpeedBonus = 3,
            r_MaxHealth = 50000, r_CurrentHealth = 40000 };
        log.Entries.Clear(); GameTimeManagerAPI.Instance.Tick(401);
        Check(movement.SpeedApplications == 1 && units[0].r_CurrentSpeed == 1 &&
            units[0].r_CurrentSpeed2 == 7 && units[0].r_SpeedBonus == 3 && units[0].r_MaxHealth == 50000,
            "actual movement remains base-only, native wait/bonus/HP retained");
        Check(CounterCount(log) == 0, "real write does not bypass400tick output bound");
        GameTimeManagerAPI.Instance.Tick(800);
        Check(CounterCount(log) == 1 && Counter(log).Contains("Spearman-speed applications=1"),
            "movement-only real cumulative application counter is observable");
        var combat = new ExactUnitStatsRuntime(log, _ => null, () => true,
            "fixture.DiagnosticsUnusedCombat", true, false, false, false);
        Set("combat", combat); log.Entries.Clear(); GameTimeManagerAPI.Instance.Tick(1200);
        Check(CounterCount(log) == 1 && Counter(log).Contains("HP=0") &&
            Counter(log).Contains("combat-present=True, movement-present=True"),
            "combat present but zero HP does not hide movement evidence");
        movement.Dispose(); Set("movement", null); log.Entries.Clear();
        GameTimeManagerAPI.Instance.Tick(1600);
        Check(CounterCount(log) == 1 && Counter(log).Contains("Spearman-speed applications=0") &&
            Counter(log).Contains("movement-present=False"),
            "missing movement is explicit, no false active-writer claim");
        combat.Dispose(); Set("combat", null); log.Entries.Clear();
        GameTimeManagerAPI.Instance.Tick(2000);
        Check(CounterCount(log) == 0, "both absent do not claim a running counter");
        Check(units[0].r_CurrentSpeed == 1 && units[0].r_CurrentSpeed2 == 7 &&
            units[0].r_SpeedBonus == 3 && units[0].r_MaxHealth == 50000,
            "diagnostic presence cases leave movement/HP/native fields unchanged");
        var diagnostics = (Action<int>)Delegate.CreateDelegate(typeof(Action<int>),
            Plugin.GetMethod("Diagnostics", BindingFlags.NonPublic | BindingFlags.Static));
        GameTimeManagerAPI.Instance.OnTick -= diagnostics;
        var result = new { schema = "p12_actual_diagnostics_controlled_boundary/1",
            passed = failures == 0, checks = Rows.Count, failures, rows = Rows,
            nativeBuildGuardExecuted = false, controlledNativeBuildBoundaryCalls = DiagnosticBoundary.Calls,
            actualFullPluginStartupAndTickSubscription = true, nativeOrGameExecuted = false,
            comprehensiveBZSTATOrTravelOrPerformanceAcceptance = false };
        File.WriteAllText(args[0], JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        Console.WriteLine("DIAGNOSTICS checks=" + Rows.Count + " failures=" + failures + " native=false game=false");
        return failures == 0 ? 0 : 1;
    }
    private sealed class PreviewBoundary
    {
        private static readonly PlacementBoundary hoplites = new();
        internal static object Keep => hoplites;
    }
    private sealed class PlacementBoundary
    {
        internal void ReadIdentity(int slot, out int global, out bool exact)
        { global = slot == 1 ? 101 : 0; exact = slot == 1; }
    }
}
