// Actual SelectionBar lifecycle calls through the declared managed hook/UI boundary.
// These checks do not establish real Noesis thread/lifetime or native dispatch safety.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using ByzantineUnits;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using SHCDESE.API;

internal static class SelectionBarLifecycleChecks
{
    internal static SelectionBarRuntimeChecks.Result Check(Action<bool, string> report)
    {
        var result = new SelectionBarRuntimeChecks.Result();
        void Case(string name, Action body)
        {
            result.TotalCases++;
            try { body(); report(true, name); }
            catch (Exception error)
            { result.FailedNames.Add(name); report(false, name + ": " + error.GetType().Name + ": " + error.Message); }
        }
        Case("lifecycle/leave-access-probe-failure-retains-owned-rollover", LeaveAccessFailure);
        Case("lifecycle/setup-access-probe-failure-still-runs-native-once", SetupAccessFailure);
        Case("lifecycle/dispatcher-access-cleanup-failure-retires-independent-hooks", () => CleanupAccessFailure(true));
        Case("lifecycle/hud-access-cleanup-failure-retires-independent-hooks", () => CleanupAccessFailure(false));
        Case("lifecycle/hud-replacement-retires-exact-buttons-and-stale-events", ReplaceHud);
        Case("lifecycle/dispose-restores-native-and-removes-all-owned-state", NormalDispose);
        foreach (string step in new[] { "hide", "left", "right", "enter", "leave", "remove",
            "rollover-text", "rollover-one", "rollover-two", "native", "hook-left", "hook-right", "hook-setup" })
        {
            string selected = step;
            Case("lifecycle/cleanup-failure-continues-and-retries/" + selected, () => CleanupFailure(selected));
        }
        Case("lifecycle/reentrant-dispose-defers-until-hook-return", ReentrantDispose);
        Case("lifecycle/native-only-reentrant-dispose-defers-until-hook-return", NativeOnlyReentrantDispose);
        Case("lifecycle/rollover-retry-preserves-intervening-native-hover", ForeignRolloverDuringRetry);
        Case("lifecycle/rollover-rehover-rearms-partially-restored-fields", RehoverDuringRetry);
        Case("lifecycle/rollover-rehover-captures-new-native-baseline", RehoverAfterNativeTakeover);
        Case("lifecycle/rollover-preserves-native-visibility-only-takeover", ForeignVisibilityOnly);
        Case("lifecycle/off-thread-dispose-uses-saved-owner-dispatcher", OffThreadDispose);
        Case("lifecycle/faulted-later-setup-retries-native-restoration", RetryFaultRestore);
        Case("lifecycle/partial-event-subscription-rolls-back", () => PartialButton("subscription"));
        Case("lifecycle/partial-parent-insertion-rolls-back", () => PartialButton("insertion"));
        return result;
    }

    private static void Require(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }

    private static Button[] Owned(HUD_Troops hud) => hud.Container.Children.OfType<Button>()
        .Where(button => !hud.Names.Values.Any(native => ReferenceEquals(native, button))).ToArray();

    private static Hook[] Hooks() => new[] { Hook.For("TroopsLeftClickCommand"),
        Hook.For("TroopsRightClickCommand"), Hook.For("SetupSelectedTroops") };

    private static void AddSecondKind(SelectionBarRuntimeChecks.Fixture f)
    {
        UnitVariant other = UnitCatalog.Variants.First(variant => variant.Chimp != f.Variant.Chimp);
        GameUnitManagerAPI.Instance.Set(3, 103, other.Chimp); f.Placement.Tags.Add(3, other);
        GameData.Instance.SetSelection(new[] { 1, 2, 3 }, new[] { f.Variant.Chimp, f.Variant.Chimp, other.Chimp });
        f.Setup(); Require(Owned(f.Hud).Length == 2, "fixture did not establish two actual custom groups");
    }

    private static void Hover(SelectionBarRuntimeChecks.Fixture f, Button button)
    {
        f.Vm.TroopsPanelRollover = "native-before-owned-hover";
        f.Hud.RefTroopsPanelRollover.Visibility = Visibility.Hidden;
        f.Hud.RefTroopsPanelRollover2.Visibility = Visibility.Visible;
        button.RaiseEnter();
        Require(f.Vm.TroopsPanelRollover != "native-before-owned-hover" &&
            f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Visible &&
            f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Hidden,
            "actual custom hover did not take rollover ownership");
    }

    private static void RestoredRollover(SelectionBarRuntimeChecks.Fixture f)
    {
        Require(f.Vm.TroopsPanelRollover == "native-before-owned-hover", "owned rollover text was not restored");
        Require(f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Hidden &&
            f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Visible, "owned rollover visibility snapshot was not restored");
    }

    private static void Detached(IEnumerable<Button> buttons)
    {
        foreach (Button button in buttons)
            Require(button.Parent == null && button.HandlerCount == 0, "owned button/one or more event handlers remain attached");
    }

    private static void Closed(Hook[] hooks)
    {
        Require(hooks.All(hook => hook.Disposed), "one or more physical hooks remain active after successful cleanup");
        Require(hooks.All(hook => !hook.DisposedWhileInvoking), "hook was disposed while its declared callback was active");
    }

    private static void LeaveAccessFailure()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button button = Owned(f.Hud)[0]; Hover(f, button);
        MouseEventHandler leave = button.LeaveHandlers; int injected = 0;
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        {
            if (ReferenceEquals(target, f.Hud) && name == "CheckAccess")
            { injected++; throw new ApplicationException("fixture-owned-leave-access"); }
        };
        try { leave(button, new MouseEventArgs()); }
        finally { SelectionBarBoundary.BeforeOperation = null; }
        Require(injected > 0 && f.Vm.TroopsPanelRollover != "native-before-owned-hover", "failed leave access discarded owned rollover state");
        leave(button, new MouseEventArgs()); RestoredRollover(f);
    }

    private static void SetupAccessFailure()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); int before = f.Hud.NativeSetupCount, injected = 0;
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        {
            if (ReferenceEquals(target, f.Hud) && name == "CheckAccess" && injected++ == 0)
                throw new ApplicationException("fixture-setup-access");
        };
        try { f.Setup(); }
        finally { SelectionBarBoundary.BeforeOperation = null; }
        Require(injected > 0 && f.Hud.NativeSetupCount == before + 1, "failed optional access probe skipped or repeated native setup");
    }

    private static void CleanupAccessFailure(bool dispatcherFailure)
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Hook[] hooks = Hooks(); Button[] buttons = Owned(f.Hud);
        Dispatcher dispatcher = f.Hud.Dispatcher; int probes = 0, injected = 0;
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        {
            if (name != "CheckAccess") return;
            bool fail = dispatcherFailure ? ReferenceEquals(target, dispatcher) && ++probes == 2 : ReferenceEquals(target, f.Hud);
            if (fail) { injected++; throw new ApplicationException("fixture-cleanup-access"); }
        };
        try
        {
            f.Bar.Dispose();
            Require(injected > 0, "cleanup access fault not exercised");
            Require(hooks[0].DisposeAttempts > 0 && hooks[1].DisposeAttempts > 0, "access probe prevented independent click-hook cleanup");
            Require(hooks[2].DisposeAttempts == 0 && (bool)f.Field("pagesOverridden"), "failed cleanup probe released pending setup continuation");
        }
        finally { SelectionBarBoundary.BeforeOperation = null; }
        f.Bar.Dispose(); dispatcher.Drain(); Detached(buttons); Closed(hooks);
        Require(!(bool)f.Field("pagesOverridden"), "later disposal did not retry pending native restoration");
    }

    private static void ReplaceHud()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); AddSecondKind(f);
        Button[] oldButtons = Owned(f.Hud); Button first = oldButtons[0]; Hover(f, first);
        MouseButtonEventHandler staleLeft = first.LeftHandlers, staleRight = first.RightHandlers;
        MouseEventHandler staleEnter = first.EnterHandlers, staleLeave = first.LeaveHandlers;
        f.Hud.Pages = 4; f.Hud.CurrentPage = 3;
        var next = new HUD_Troops(); f.Vm.HUDTroopPanel = next;
        Hook.For("SetupSelectedTroops").Invoke(next);
        f.Hud.Dispatcher.Drain();
        Detached(oldButtons);
        Require(f.Hud.Pages == 1 && f.Hud.CurrentPage == 0, "retired HUD retained overridden paging");
        RestoredRollover(f);
        Require(Owned(next).Length == 2 && Owned(next).All(button => button.HandlerCount == 4),
            "replacement HUD did not receive independent live buttons");

        f.Vm.TroopsPanelRollover = "new-hud-native-text";
        next.RefTroopsPanelRollover.Visibility = Visibility.Hidden;
        next.RefTroopsPanelRollover2.Visibility = Visibility.Visible;
        int actions = EngineInterface.GameActions.Count + EngineInterface.SelectionChanges.Count;
        var left = new MouseButtonEventArgs(); var right = new MouseButtonEventArgs();
        staleLeft?.Invoke(first, left); staleRight?.Invoke(first, right);
        staleEnter?.Invoke(first, new MouseEventArgs()); staleLeave?.Invoke(first, new MouseEventArgs());
        Require(!left.Handled && !right.Handled, "retired captured handler still consumes input");
        Require(EngineInterface.GameActions.Count + EngineInterface.SelectionChanges.Count == actions,
            "retired captured handler still dispatches selection");
        Require(f.Vm.TroopsPanelRollover == "new-hud-native-text" &&
            next.RefTroopsPanelRollover.Visibility == Visibility.Hidden && next.RefTroopsPanelRollover2.Visibility == Visibility.Visible,
            "retired handler changed current HUD rollover");
        Require(f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Hidden &&
            f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Visible, "retired handler changed retired HUD rollover");
    }

    private static void NormalDispose()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); AddSecondKind(f);
        Button[] buttons = Owned(f.Hud); Hover(f, buttons[0]); Hook[] hooks = Hooks();
        f.Hud.Pages = 3; f.Hud.CurrentPage = 2;
        int before = f.Hud.NativeSetupCount; long start = SelectionBarBoundary.Operations.Last().Sequence;
        Dispatcher dispatcher = f.Hud.Dispatcher;
        f.Bar.Dispose(); dispatcher.Drain();
        Detached(buttons); Closed(hooks); RestoredRollover(f);
        Require(f.Hud.Pages == 1 && f.Hud.CurrentPage == 0 && f.Hud.NativeSetupCount > before,
            "normal disposal did not reset and invoke native layout");
        long restore = SelectionBarBoundary.Operations.First(operation => operation.Sequence > start &&
            ReferenceEquals(operation.Target, f.Hud) && operation.Name == "NativeSetup.Return").Sequence;
        long release = SelectionBarBoundary.Operations.First(operation => operation.Sequence > start &&
            ReferenceEquals(operation.Target, hooks[2]) && operation.Name == "Dispose").Sequence;
        Require(restore < release, "setup hook was released before native restoration was attempted");
        int[] counts = hooks.Select(hook => hook.DisposeCount).ToArray();
        f.Bar.Dispose(); dispatcher.Drain();
        Require(hooks.Select(hook => hook.DisposeCount).SequenceEqual(counts), "successful repeated disposal disposed hooks twice");
    }

    private static void CleanupFailure(string step)
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); AddSecondKind(f);
        Button[] buttons = Owned(f.Hud); Button selected = buttons[0]; Hover(f, selected);
        Hook[] hooks = Hooks(); Dispatcher dispatcher = f.Hud.Dispatcher;
        f.Hud.Pages = 3; f.Hud.CurrentPage = 2; int injected = 0;
        long start = SelectionBarBoundary.Operations.Last().Sequence;
        bool Matches(object target, string name)
        {
            switch (step)
            {
                case "hide": return ReferenceEquals(target, selected) && name == "Visibility.set";
                case "left": return ReferenceEquals(target, selected) && name == "PreviewMouseLeftButtonDown.remove";
                case "right": return ReferenceEquals(target, selected) && name == "PreviewMouseRightButtonDown.remove";
                case "enter": return ReferenceEquals(target, selected) && name == "MouseEnter.remove";
                case "leave": return ReferenceEquals(target, selected) && name == "MouseLeave.remove";
                case "remove": return ReferenceEquals(target, f.Hud.Container) && name == "Children.Remove";
                case "rollover-text": return ReferenceEquals(target, f.Vm) && name == "TroopsPanelRollover.set";
                case "rollover-one": return ReferenceEquals(target, f.Hud.RefTroopsPanelRollover) && name == "Visibility.set";
                case "rollover-two": return ReferenceEquals(target, f.Hud.RefTroopsPanelRollover2) && name == "Visibility.set";
                case "native": return ReferenceEquals(target, f.Hud) && name == "NativeSetup.Enter";
                case "hook-left": return ReferenceEquals(target, hooks[0]) && name == "Dispose";
                case "hook-right": return ReferenceEquals(target, hooks[1]) && name == "Dispose";
                case "hook-setup": return ReferenceEquals(target, hooks[2]) && name == "Dispose";
                default: throw new InvalidOperationException("Unknown lifecycle fixture step.");
            }
        }
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        { if (Matches(target, name)) { injected++; throw new ApplicationException("fixture-cleanup-" + step); } };
        try
        {
            f.Bar.Dispose(); dispatcher.Drain();
            Require(injected > 0, "selected cleanup failure was not exercised");
            Require(hooks[0].DisposeAttempts > 0 && hooks[1].DisposeAttempts > 0,
                "a failed cleanup step prevented independent click-hook cleanup");
            Require(SelectionBarBoundary.Operations.Any(operation => operation.Sequence > start && ReferenceEquals(operation.Target, f.Hud) &&
                operation.Name == "NativeSetup.Enter"), "failed cleanup prevented native layout restoration attempt");
            if (step == "native") Require(hooks[2].DisposeAttempts == 0, "setup trampoline released despite pending native restoration");
            else Require(hooks[2].DisposeAttempts > 0, "failed cleanup prevented independent setup-hook cleanup");
            if (step != "remove") Detached(buttons.Skip(1));
            else Require(buttons.All(button => button.HandlerCount == 0), "parent removal failure stopped independent event cleanup");
            if (step != "left" && step != "right" && step != "enter" && step != "leave")
                Require(selected.HandlerCount == 0, "unrelated cleanup failure stopped this button's event cleanup");
        }
        finally { SelectionBarBoundary.BeforeOperation = null; }
        f.Bar.Dispose(); dispatcher.Drain();
        Detached(buttons); Closed(hooks); RestoredRollover(f);
        Require(f.Hud.Pages == 1 && f.Hud.CurrentPage == 0, "retry did not restore native page inputs");
    }

    private static void ReentrantDispose()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button[] buttons = Owned(f.Hud);
        Hook[] hooks = Hooks(); Dispatcher dispatcher = f.Hud.Dispatcher;
        bool entered = false, premature = false, queued = false;
        EngineInterface.OnSelectionChanged = _ =>
        {
            entered = true; f.Bar.Dispose();
            premature = hooks.Any(hook => hook.DisposeAttempts != 0) || buttons.Any(button => button.Parent == null);
            queued = dispatcher.PendingCount > 0;
        };
        f.Click(true);
        Require(entered && !queued && dispatcher.PendingCount > 0 && !premature, "reentrant disposal did not defer cleanup beyond its active callback");
        Require(hooks.All(hook => hook.ActiveInvocations == 0 && hook.DisposeAttempts == 0),
            "physical hooks were released before the invoking frame returned");
        dispatcher.Drain(); Detached(buttons); Closed(hooks);
        Require(EngineInterface.SelectionChanges.Count == 1 && f.Vm.NativeLeftCount == 0,
            "reentrant stop duplicated or broadened the in-flight selection action");
    }

    private static void NativeOnlyReentrantDispose()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(initialSetup: false);
        Hook[] hooks = Hooks(); Dispatcher dispatcher = f.Hud.Dispatcher;
        GameData.Instance.SetSelection(Array.Empty<int>(), Array.Empty<int>());
        f.Hud.OnNativeSetup = _ => f.Bar.Dispose();
        f.Setup();
        Require(f.Field("owner") == null && dispatcher.PendingCount > 0 &&
            hooks.All(hook => hook.DisposeAttempts == 0), "ownerless callback released a hook before returning");
        dispatcher.Drain(); Closed(hooks);
    }

    private static void ForeignRolloverDuringRetry()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button button = Owned(f.Hud)[0]; Hover(f, button);
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        { if (ReferenceEquals(target, f.Hud.RefTroopsPanelRollover) && name == "Visibility.set") throw new ApplicationException("fixture-rollover-retry"); };
        button.RaiseLeave(); SelectionBarBoundary.BeforeOperation = null;
        f.Vm.TroopsPanelRollover = "foreign-after-partial-restore";
        f.Hud.RefTroopsPanelRollover.Visibility = Visibility.Visible;
        f.Hud.RefTroopsPanelRollover2.Visibility = Visibility.Hidden;
        f.Bar.Dispose(); f.Hud.Dispatcher.Drain();
        Require(f.Vm.TroopsPanelRollover == "foreign-after-partial-restore" &&
            f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Visible && f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Hidden,
            "cleanup retry overwrote an intervening foreign rollover");
    }

    private static void RehoverDuringRetry()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button button = Owned(f.Hud)[0]; Hover(f, button);
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        { if (ReferenceEquals(target, f.Hud.RefTroopsPanelRollover) && name == "Visibility.set") throw new ApplicationException("fixture-rollover-retry"); };
        button.RaiseLeave(); SelectionBarBoundary.BeforeOperation = null;
        button.RaiseEnter(); button.RaiseLeave(); RestoredRollover(f);
    }

    private static void RehoverAfterNativeTakeover()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button button = Owned(f.Hud)[0]; Hover(f, button);
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        { if (ReferenceEquals(target, f.Hud.RefTroopsPanelRollover) && name == "Visibility.set") throw new ApplicationException("fixture-rollover-retry"); };
        button.RaiseLeave(); SelectionBarBoundary.BeforeOperation = null;
        f.Vm.TroopsPanelRollover = "native-new-baseline";
        f.Hud.RefTroopsPanelRollover.Visibility = Visibility.Visible;
        f.Hud.RefTroopsPanelRollover2.Visibility = Visibility.Visible;
        button.RaiseEnter(); button.RaiseLeave();
        Require(f.Vm.TroopsPanelRollover == "native-new-baseline" &&
            f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Visible && f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Visible,
            "new owned hover reused a stale native baseline");
    }

    private static void ForeignVisibilityOnly()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button button = Owned(f.Hud)[0]; Hover(f, button);
        f.Hud.RefTroopsPanelRollover.Visibility = Visibility.Collapsed;
        f.Hud.RefTroopsPanelRollover2.Visibility = Visibility.Collapsed;
        f.Bar.Dispose(); f.Hud.Dispatcher.Drain();
        Require(f.Vm.TroopsPanelRollover == "native-before-owned-hover", "owned text did not restore");
        Require(f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Collapsed &&
            f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Collapsed,
            "cleanup overwrote foreign visibility while native retained our tooltip text");
    }

    private static void OffThreadDispose()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button[] buttons = Owned(f.Hud);
        Hook[] hooks = Hooks(); Dispatcher dispatcher = f.Hud.Dispatcher;
        f.Vm.TroopsPanelRollover = "foreign-without-custom-hover";
        f.Hud.RefTroopsPanelRollover.Visibility = Visibility.Visible;
        f.Hud.RefTroopsPanelRollover2.Visibility = Visibility.Hidden;
        Exception workerError = null; int workerThread = -1;
        long start = SelectionBarBoundary.Operations.Last().Sequence;
        var worker = new Thread(() =>
        {
            workerThread = Thread.CurrentThread.ManagedThreadId;
            try { f.Bar.Dispose(); } catch (Exception error) { workerError = error; }
        }) { IsBackground = true };
        worker.Start(); Require(worker.Join(TimeSpan.FromSeconds(2)), "off-thread disposal blocked instead of queueing");
        Require(workerError == null, "off-thread disposal attempted guarded UI access");
        Require(dispatcher.PendingCount > 0 && hooks.All(hook => hook.DisposeAttempts == 0),
            "off-thread disposal did not defer to the saved UI owner");
        Require(!SelectionBarBoundary.Operations.Any(operation => operation.Sequence > start &&
            operation.ThreadId == workerThread && operation.Target is DependencyObject), "off-thread disposal touched a Noesis object");
        Require(buttons.All(button => ReferenceEquals(button.Parent, f.Hud.Container)), "off-thread disposal removed UI before owner drain");
        dispatcher.Drain(); Detached(buttons); Closed(hooks);
        Require(f.Vm.TroopsPanelRollover == "foreign-without-custom-hover" &&
            f.Hud.RefTroopsPanelRollover.Visibility == Visibility.Visible && f.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Hidden,
            "cleanup changed a foreign/native rollover without ever owning a hover");
    }

    private static void RetryFaultRestore()
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); int before = f.Hud.NativeSetupCount;
        var primary = new ApplicationException("fixture-first-layout");
        f.Hud.OnOperation = name => { if (name == "HideAllSelectedTroopsNumbers") throw primary; };
        f.Hud.OnNativeSetup = hud =>
        { if (hud.NativeSetupCount == before + 2) throw new ApplicationException("fixture-first-native-restore"); };
        f.Setup(); Require((bool)f.Field("faulted") && (bool)f.Field("pagesOverridden"), "failed native restore was not retained as pending");
        f.Hud.OnOperation = null; f.Hud.OnNativeSetup = null;
        f.Hud.Pages = 4; f.Hud.CurrentPage = 3;
        int after = f.Hud.NativeSetupCount; f.Setup();
        Require(f.Hud.NativeSetupCount > after && f.Hud.Pages == 1 && f.Hud.CurrentPage == 0 &&
            !(bool)f.Field("pagesOverridden"), "later faulted setup did not service native restoration retry");
        Require(ReferenceEquals(f.Field("firstFault"), primary), "retry replaced the original layout fault");
    }

    private static void PartialButton(string stage)
    {
        using var f = new SelectionBarRuntimeChecks.Fixture(); Button[] old = Owned(f.Hud);
        var next = new HUD_Troops(); f.Vm.HUDTroopPanel = next;
        Button partial = null; int injected = 0;
        SelectionBarBoundary.BeforeOperation = (target, name) =>
        {
            if (target is Button button && !old.Any(item => ReferenceEquals(item, button)) &&
                !next.Names.Values.Any(item => ReferenceEquals(item, button)) &&
                !f.Hud.Names.Values.Any(item => ReferenceEquals(item, button)) &&
                !ReferenceEquals(button, next.Page1) && !ReferenceEquals(button, next.Page2) &&
                !ReferenceEquals(button, f.Hud.Page1) && !ReferenceEquals(button, f.Hud.Page2)) partial = button;
            bool fail = stage == "subscription"
                ? target is Button && name == "PreviewMouseRightButtonDown.add"
                : ReferenceEquals(target, next.Container) && name == "Children.Insert";
            if (fail) { injected++; throw new ApplicationException("fixture-partial-" + stage); }
        };
        try
        {
            Hook.For("SetupSelectedTroops").Invoke(next);
            f.Hud.Dispatcher.Drain();
            Require(injected > 0 && partial != null, "partial button construction failure was not exercised");
            Require(partial.Parent == null && partial.HandlerCount == 0, "partially constructed button retained a parent or event subscription");
            Require(Owned(next).Length == 0, "partial button was published into its parent");
            Detached(old);
        }
        finally { SelectionBarBoundary.BeforeOperation = null; }
    }
}
