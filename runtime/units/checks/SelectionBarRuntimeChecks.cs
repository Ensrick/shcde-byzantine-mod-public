// Exercises the actual SelectionBar class. Noesis, hooks, logging and game exports are
// explicitly doubled in SelectionBarBoundaryDoubles.cs; this is not native lifetime QA.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using BepInEx.Logging;
using ByzantineUnits;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using SHCDESE.API;

internal static class SelectionBarRuntimeChecks
{
    internal sealed class Result
    {
        public int TotalCases;
        public readonly List<string> FailedNames = new List<string>();
    }

    internal static Result Check(Action<bool, string> report)
    {
        var result = new Result();
        void Case(string name, Action body)
        {
            result.TotalCases++;
            try { body(); report(true, name); }
            catch (Exception error)
            { result.FailedNames.Add(name); report(false, name + ": " + error.GetType().Name + ": " + error.Message); }
        }
        Case("dispatch/left-post-action-log", () => DispatchAfterFailure(true, "log"));
        Case("dispatch/right-post-action-log", () => DispatchAfterFailure(false, "log"));
        Case("dispatch/left-post-action-refresh", () => DispatchAfterFailure(true, "refresh"));
        Case("dispatch/right-post-action-refresh", () => DispatchAfterFailure(false, "refresh"));
        Case("dispatch/native-attempt-before-effect", () => DispatchAfterFailure(true, "before-effect"));
        Case("dispatch/native-attempt-after-effect", () => DispatchAfterFailure(false, "after-effect"));
        Case("dispatch/partial-multiple-types", PartialMultipleTypes);
        Case("dispatch/pre-attempt-fallback-once-despite-log-failure", PreAttemptFallback);
        Case("dispatch/paused-does-not-dispatch", Paused);
        Case("fault/hide-failure-still-restores", () => FaultRecovery(true, false));
        Case("fault/log-failure-still-restores", () => FaultRecovery(false, true));
        Case("fault/hide-and-log-failures-preserve-primary", () => FaultRecovery(true, true));
        Case("fault/native-restore-failure-remains-pending", FaultRestoreFailure);
        Case("fault/exception-formatter-throws-still-restores", FaultFormatterFailure);
        Case("paging/native-reset-clears-current-page", PagingReset);
        return result;
    }

    private static void Require(bool value, string message)
    { if (!value) throw new InvalidOperationException(message); }

    internal sealed class Fixture : IDisposable
    {
        internal readonly ManualLogSource Log;
        internal readonly MainViewModel Vm;
        internal readonly HUD_Troops Hud;
        internal readonly UnitPlacement Placement;
        internal readonly SelectionBar Bar;
        internal readonly UnitVariant Variant;
        internal Fixture(bool initialSetup = true)
        {
            SelectionBarBoundary.Reset();
            Log = new ManualLogSource(); Vm = new MainViewModel(); Hud = new HUD_Troops();
            Vm.HUDTroopPanel = Hud; Placement = new UnitPlacement();
            Variant = UnitCatalog.Variants[0];
            GameUnitManagerAPI.Instance.Set(1, 101, Variant.Chimp);
            GameUnitManagerAPI.Instance.Set(2, 102, Variant.Chimp);
            Placement.Tags.Add(2, Variant);
            GameData.Instance.SetSelection(new[] { 1, 2 }, new[] { Variant.Chimp, Variant.Chimp });
            Bar = new SelectionBar(Log, Placement, AppContext.BaseDirectory);
            if (initialSetup) Setup();
        }
        internal Button Owned => ((Dictionary<int, Button>)Field("buttons")).Values.First();
        internal object Field(string name) => typeof(SelectionBar).GetField(name, BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(Bar);
        internal void Setup() => Hook.For("SetupSelectedTroops").Invoke(Hud);
        internal void Click(bool left) => Hook.For(left ? "TroopsLeftClickCommand" : "TroopsRightClickCommand")
            .Invoke(Vm, SelectionBarPolicy.CarrierOf(Variant.Chimp).Button);
        public void Dispose()
        {
            SelectionBarBoundary.BeforeOperation = null;
            Log.BeforeLog = null; Vm.OnOperation = null; Hud.OnOperation = null;
            Hud.OnNativeSetup = null; Hud.OnSelectedTroops = null;
            Placement.BeforeReadTag = null;
            foreach (Button button in ((Dictionary<int, Button>)Field("buttons")).Values) button.OnOperation = null;
            Bar.Dispose();
            GameUnitManagerAPI.Instance.Clear();
        }
    }

    private static void DispatchAfterFailure(bool left, string stage)
    {
        using var f = new Fixture();
        if (stage == "log") f.Log.BeforeLog = (level, text) =>
        { if (Convert.ToString(text).Contains("event=first_click") || level == "Warning") throw new ApplicationException("fixture-log"); };
        if (stage == "refresh") f.Hud.OnSelectedTroops = _ => throw new ApplicationException("fixture-refresh");
        if (stage == "before-effect") SelectionBarBoundary.BeforeOperation = (target, name) =>
        { if (name == "TroopSelectionChanged.Enter") throw new ApplicationException("fixture-before-effect"); };
        if (stage == "after-effect") EngineInterface.OnSelectionChanged = _ => throw new ApplicationException("fixture-after-effect");
        f.Click(left);
        Require(f.Vm.NativeLeftCount + f.Vm.NativeRightCount == 0, "type-wide original ran after native dispatch was attempted");
        Require(EngineInterface.SelectionChanges.Count == (stage == "before-effect" ? 0 : 1), "unexpected exact-ID native call count");
        if (EngineInterface.SelectionChanges.Count != 0)
            Require(EngineInterface.SelectionChanges[0].SequenceEqual(new[] { left ? 2 : 1 }), "wrong exact IDs dispatched");
    }

    private static void PartialMultipleTypes()
    {
        using var f = new Fixture();
        UnitVariant other = UnitCatalog.Variants.First(x => x.Chimp != f.Variant.Chimp);
        f.Placement.Tags[1] = other;
        GameUnitManagerAPI.Instance.Set(1, 101, other.Chimp);
        GameData.Instance.SetSelection(new[] { 1, 2 }, new[] { other.Chimp, f.Variant.Chimp });
        f.Setup();
        EngineInterface.OnGameAction = (_, _, _) =>
        { if (EngineInterface.GameActions.Count == 2) throw new ApplicationException("fixture-second-type"); };
        f.Click(true);
        Require(EngineInterface.GameActions.Count == 2, "did not reach second native type action");
        Require(f.Vm.NativeLeftCount == 0, "type-wide original retried a partially dispatched multi-type action");
    }

    private static void PreAttemptFallback()
    {
        using var f = new Fixture();
        f.Placement.BeforeReadTag = _ => throw new ApplicationException("fixture-capture");
        f.Log.BeforeLog = (_, _) => throw new ApplicationException("fixture-log");
        f.Click(true);
        Require(f.Vm.NativeLeftCount == 1, "failure before native attempt did not fall back exactly once");
        Require(EngineInterface.SelectionChanges.Count == 0 && EngineInterface.GameActions.Count == 0, "pre-attempt failure dispatched selection");
    }

    private static void Paused()
    {
        using var f = new Fixture(); Director.instance.Paused = true; f.Click(true);
        Require(f.Vm.NativeLeftCount == 0 && EngineInterface.SelectionChanges.Count == 0 && EngineInterface.GameActions.Count == 0,
            "paused split click dispatched selection");
    }

    private static void FaultRecovery(bool hideFails, bool logFails)
    {
        using var f = new Fixture();
        var primary = new ApplicationException("fixture-primary-layout");
        int before = f.Hud.NativeSetupCount;
        if (hideFails) f.Owned.OnOperation = name =>
        { if (name == "Visibility.set") throw new ApplicationException("fixture-hide"); };
        var diagnosticAttempts = new List<string>();
        f.Log.BeforeLog = (_, text) =>
        {
            diagnosticAttempts.Add(Convert.ToString(text));
            if (logFails) throw new ApplicationException("fixture-log");
        };
        f.Hud.CurrentPage = 4;
        f.Hud.OnOperation = name => { if (name == "HideAllSelectedTroopsNumbers") throw primary; };
        f.Setup();
        Require(f.Hud.NativeSetupCount == before + 2, "native restore was skipped after a cleanup/diagnostic failure");
        Require(f.Hud.Pages == 1 && f.Hud.CurrentPage == 0, "native paging was not reset");
        Require(ReferenceEquals(f.Field("firstFault"), primary), "primary layout exception was not retained");
        Require((bool)f.Field("faulted") && !(bool)f.Field("pagesOverridden"), "fault/restoration state incorrect");
        string expected = hideFails ? "result=native_restored_cleanup_incomplete" : "result=native_layout_restored";
        Require(diagnosticAttempts.Any(text => text.Contains("kind=fault") && text.Contains(expected) &&
            text.Contains("native_restored=1") && text.Contains("cleanup_complete=" + (hideFails ? "0" : "1"))),
            "fault diagnostic did not distinguish native restoration and overlay cleanup");
        Require(diagnosticAttempts.Any(text => text.Contains("Native layout restoration: complete; custom overlay cleanup: " +
            (hideFails ? "incomplete" : "complete"))), "fault warning overstated cleanup completion");
    }

    private static void FaultRestoreFailure()
    {
        using var f = new Fixture(); int before = f.Hud.NativeSetupCount;
        var primary = new ApplicationException("fixture-primary-layout");
        f.Hud.OnOperation = name => { if (name == "HideAllSelectedTroopsNumbers") throw primary; };
        f.Hud.OnNativeSetup = hud =>
        { if (hud.NativeSetupCount == before + 2) throw new ApplicationException("fixture-native-restore"); };
        f.Setup();
        Require(f.Hud.NativeSetupCount == before + 2, "native restoration not attempted");
        Require((bool)f.Field("pagesOverridden"), "failed native restoration was prematurely marked complete");
        Require(ReferenceEquals(f.Field("firstFault"), primary), "recovery error replaced primary layout error");
        Require(f.Log.Entries.Any(entry => Convert.ToString(entry.Data).Contains("kind=fault") &&
            Convert.ToString(entry.Data).Contains("result=native_restore_failed") &&
            Convert.ToString(entry.Data).Contains("native_restored=0") &&
            Convert.ToString(entry.Data).Contains("cleanup_complete=1")), "failed native restoration was reported as restored");
        Require(f.Log.Entries.Any(entry => Convert.ToString(entry.Data).Contains("Native layout restoration: FAILED; custom overlay cleanup: complete")),
            "failed native restoration warning claimed fallback succeeded");
    }

    private sealed class FailingFormatException : Exception
    {
        internal FailingFormatException() : base("fixture-primary-format") { }
        public override string ToString() => throw new ApplicationException("fixture-exception-format");
    }

    private static void FaultFormatterFailure()
    {
        using var f = new Fixture(); int before = f.Hud.NativeSetupCount;
        var primary = new FailingFormatException();
        f.Hud.OnOperation = name => { if (name == "HideAllSelectedTroopsNumbers") throw primary; };
        f.Setup();
        Require(f.Hud.NativeSetupCount == before + 2 && f.Hud.Pages == 1 && f.Hud.CurrentPage == 0,
            "fallible exception formatting interrupted native restoration");
        Require(ReferenceEquals(f.Field("firstFault"), primary), "formatter failure replaced primary exception");
        Require((bool)f.Field("faulted") && !(bool)f.Field("pagesOverridden"), "formatter failure changed restored state");
        Require(f.Log.Entries.Any(entry => Convert.ToString(entry.Data).Contains("kind=fault") &&
            Convert.ToString(entry.Data).Contains("result=native_layout_restored")), "fault status was suppressed by formatting failure");
    }

    private static void PagingReset()
    {
        using var f = new Fixture(); int before = f.Hud.NativeSetupCount;
        f.Hud.CurrentPage = 4;
        GameData.Instance.SetSelection(Array.Empty<int>(), Array.Empty<int>());
        f.Setup();
        Require(f.Hud.Pages == 1 && f.Hud.CurrentPage == 0, "native paging retained a custom current-page index");
        Require(f.Hud.NativeSetupCount == before + 2 && !(bool)f.Field("pagesOverridden"), "native paging restoration incomplete");
    }
}
