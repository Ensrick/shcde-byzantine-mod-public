using System;

namespace ByzantineSelfTest.GuardTests
{
    /// <summary>Direct offline tests of the production BCL state, with no Unity or BepInEx stand-ins.</summary>
    internal static class GraphicsStartupTests
    {
        private const string Source = "UU-ImGUI API";
        private const string Witness = "idxgiswapchain_present_hook_impl: dx11 init ok";
        private static int passed, failed;

        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            MenuReadiness();
            ExactWitness();
            Progress();
            DirectPresent();
            PresentSnapshots();
            Deadlines();
            InvalidSamples();
            Errors();
            Console.WriteLine($"GraphicsStartupTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }

        private static void T(string name, bool ok)
        {
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} GRAPHICS {name}");
        }

        private static void MenuReadiness()
        {
            // The installed MainViewModel initializes this public field true before any map exists.
            var frontendDefault = new GraphicsMenuSnapshot(true, true, true, true, true, true, true, true, true, false);
            var nonEditor = new GraphicsMenuSnapshot(true, true, true, true, true, true, true, true, false, false);
            T("frontend default editor flag true does not block ready menu", frontendDefault.Ready && frontendDefault.IsMapEditorMode == true);
            T("editor flag is diagnostic only for both values", nonEditor.Ready == frontendDefault.Ready);
            for (int missing = 0; missing < 8; missing++)
            {
                var flags = new[] { true, true, true, true, true, true, true, true };
                flags[missing] = false;
                var state = new GraphicsMenuSnapshot(flags[0], flags[1], flags[2], flags[3], flags[4], flags[5], flags[6], flags[7], true, false);
                T("missing menu prerequisite remains false " + missing, !state.Ready);
            }
            T("running simulation refuses menu readiness", !new GraphicsMenuSnapshot(true, true, true, true, true, true, true, true, true, true).Ready);
            T("unknown simulation refuses menu readiness", !new GraphicsMenuSnapshot(true, true, true, true, true, true, true, true, null, null).Ready);
        }

        private static GraphicsStartupProgress Marked()
        {
            var state = new GraphicsStartupProgress(0);
            state.ObserveLog(Source, "Info", Witness, 10, 1);
            return state;
        }

        private static GraphicsStartupStatus Sixty(GraphicsStartupProgress state, bool menu = true, double elapsed = 2,
            bool present = true)
        {
            GraphicsStartupStatus status = GraphicsStartupStatus.Waiting;
            if (present) state.ObservePresent(7, 0x1234, 10, 1);
            for (int i = 1; i <= 60; i++)
            {
                double seconds = 1 + elapsed * i / 60;
                if (present) state.ObservePresent(7, 0x1234, 10 + i, seconds);
                status = state.Sample(menu, 10 + i, seconds);
            }
            return status;
        }

        private static void ExactWitness()
        {
            foreach (var line in new[] {
                ("Other", "Info", Witness), ("uu-imgui api", "Info", Witness),
                (Source, "Warning", Witness), (Source, "info", Witness),
                (Source, "Info", Witness + " "), (Source, "Info", "prefix " + Witness),
                (Source, "Info", "idxgiswapchain_present_hook_impl: DX11 init ok"),
                ((string)null, "Info", Witness), (Source, "Info", (string)null)
            })
            {
                var state = new GraphicsStartupProgress(0);
                state.ObserveLog(line.Item1, line.Item2, line.Item3, 10, 1);
                T("nonexact source/level/text ignored: " + line, !state.MarkerSeen && state.Status == GraphicsStartupStatus.Waiting);
            }
            var marked = Marked();
            T("exact witness records first frame/time, without passing", marked.MarkerSeen && marked.MarkerFrame == 10 &&
                marked.MarkerSeconds == 1 && marked.Status == GraphicsStartupStatus.Waiting);
            marked.ObserveLog(Source, "Info", Witness, 100, 20);
            T("duplicate witness cannot reset original frame/time", marked.MarkerFrame == 10 && marked.MarkerSeconds == 1);
            T("duplicate witness cannot postpone original deadline", marked.Sample(true, 101, 31) == GraphicsStartupStatus.Failed);
        }

        private static void Progress()
        {
            var markerOnly = Marked();
            T("marker alone and same-frame sample cannot pass", markerOnly.Sample(true, 10, 1) == GraphicsStartupStatus.Waiting &&
                markerOnly.FramesAfterMarker == 0 && markerOnly.SecondsAfterMarker == 0);
            T("time without later frames cannot pass", markerOnly.Sample(true, 10, 3) == GraphicsStartupStatus.Waiting &&
                markerOnly.FramesAfterMarker == 0 && markerOnly.SecondsAfterMarker == 2);

            var frameOnly = Marked();
            T("sixty frames without two seconds cannot pass", Sixty(frameOnly, elapsed: 1) == GraphicsStartupStatus.Waiting &&
                frameOnly.FramesAfterMarker == 60);
            var ready = Marked();
            T("sixty later callbacks and Updates over two seconds with current menu pass", Sixty(ready) == GraphicsStartupStatus.Passed &&
                ready.FramesAfterMarker == 60 && ready.SecondsAfterMarker == 2 && ready.MainMenuSeen && ready.FailureReason == "" &&
                ready.PresentCallbacks == 61 && ready.LaterPresentCallbacks == 60 && ready.PresentSeconds == 2 &&
                ready.PresentThreadId == 7 && ready.SwapChain == 0x1234 && ready.LastPresentSeconds == 3);

            var lateMenu = Marked();
            T("Update progress without menu remains waiting", Sixty(lateMenu, menu: false) == GraphicsStartupStatus.Waiting && !lateMenu.MainMenuSeen);
            T("delayed current menu can qualify completed progress", lateMenu.Sample(true, 71, 3.1) == GraphicsStartupStatus.Passed && lateMenu.MainMenuSeen);
            var currentMenu = Marked();
            currentMenu.Sample(true, 10, 1);
            T("past menu readiness cannot replace current readiness", Sixty(currentMenu, menu: false) == GraphicsStartupStatus.Waiting && currentMenu.MainMenuSeen);

            var duplicateFrame = Marked();
            for (int i = 0; i < 60; i++) duplicateFrame.Sample(true, 11, 1.1 + i / 100.0);
            T("repeated sampling of one later frame counts once", duplicateFrame.Sample(true, 11, 3) == GraphicsStartupStatus.Waiting &&
                duplicateFrame.FramesAfterMarker == 1);
            var gap = Marked();
            gap.ObservePresent(7, 0x1234, 10, 1);
            for (int i = 1; i <= 30; i++)
            {
                gap.ObservePresent(7, 0x1234, 10 + i, 1 + i / 30.0);
                gap.Sample(true, 10 + i, 1 + i / 30.0);
            }
            gap.ObservePresent(7, 0x1234, 42, 2.1);
            T("frame gap restarts consecutive count", gap.Sample(true, 42, 2.1) == GraphicsStartupStatus.Waiting && gap.FramesAfterMarker == 1);
            GraphicsStartupStatus status = GraphicsStartupStatus.Waiting;
            for (int frame = 43; frame <= 101; frame++)
            {
                double seconds = 2.1 + (frame - 42) / 30.0;
                gap.ObservePresent(7, 0x1234, frame, seconds);
                status = gap.Sample(true, frame, seconds);
            }
            T("sixty consecutive samples after gap can qualify", status == GraphicsStartupStatus.Passed && gap.FramesAfterMarker == 60);
        }

        private static void DirectPresent()
        {
            var early = new GraphicsStartupProgress(0);
            early.ObservePresent(7, 0x1234, 1, 0.1);
            T("callbacks before exact init witness are ignored", early.PresentCallbacks == 0 && early.Status == GraphicsStartupStatus.Waiting);
            var updatesOnly = Marked();
            T("marker plus continued Updates alone never passes", Sixty(updatesOnly, present: false) == GraphicsStartupStatus.Waiting &&
                updatesOnly.PresentCallbacks == 0);

            var sameFrame = Marked();
            sameFrame.ObservePresent(7, 0x1234, 10, 1);
            for (int i = 1; i <= 60; i++)
            {
                sameFrame.ObservePresent(7, 0x1234, 10, 1 + i / 30.0);
                sameFrame.Sample(true, 10 + i, 1 + i / 30.0);
            }
            T("same-frame callbacks neither count nor refresh evidence", sameFrame.Status == GraphicsStartupStatus.Waiting &&
                sameFrame.PresentCallbacks == 1 && sameFrame.LaterPresentCallbacks == 0 && sameFrame.LastPresentSeconds == 1);

            var fastAfterCensus = Marked();
            fastAfterCensus.ObservePresent(7, 0x1234, 10, 20);
            for (int i = 1; i <= 60; i++)
            {
                double seconds = 20 + i / 600.0;
                fastAfterCensus.ObservePresent(7, 0x1234, 10 + i, seconds);
                fastAfterCensus.Sample(true, 10 + i, seconds);
            }
            T("long pre-callback census cannot supply callback duration", fastAfterCensus.Status == GraphicsStartupStatus.Waiting &&
                fastAfterCensus.LaterPresentCallbacks == 60 && fastAfterCensus.PresentSeconds < 2);

            var stale = Marked();
            for (int i = 0; i <= 60; i++) stale.ObservePresent(7, 0x1234, 10 + i, 1 + i / 30.0);
            GraphicsStartupStatus status = GraphicsStartupStatus.Waiting;
            for (int i = 1; i <= 60; i++) status = stale.Sample(true, 70 + i, 4.1 + i / 30.0);
            T("old callbacks cannot qualify fresh Update progress", status == GraphicsStartupStatus.Waiting && stale.PresentSeconds == 2);

            var reentrant = Marked();
            reentrant.ObservePresent(7, 0x1234, 10, 1, true);
            T("reentrant direct callback fails", reentrant.Status == GraphicsStartupStatus.Failed);
            var threadChanged = Marked();
            threadChanged.ObservePresent(7, 0x1234, 10, 1);
            threadChanged.ObservePresent(8, 0x1234, 11, 1.1);
            T("changed callback thread fails", threadChanged.Status == GraphicsStartupStatus.Failed);
            var swapChanged = Marked();
            swapChanged.ObservePresent(7, 0x1234, 10, 1);
            swapChanged.ObservePresent(7, 0x5678, 11, 1.1);
            T("changed callback swap chain fails", swapChanged.Status == GraphicsStartupStatus.Failed);
            var zeroSwap = Marked();
            zeroSwap.ObservePresent(7, 0, 10, 1);
            T("zero callback swap chain fails", zeroSwap.Status == GraphicsStartupStatus.Failed);
            var invalidThread = Marked();
            invalidThread.ObservePresent(0, 0x1234, 10, 1);
            T("invalid callback thread fails", invalidThread.Status == GraphicsStartupStatus.Failed);
            var backwards = Marked();
            backwards.ObservePresent(7, 0x1234, 11, 1.1);
            backwards.ObservePresent(7, 0x1234, 10, 1.2);
            T("backwards callback frame fails", backwards.Status == GraphicsStartupStatus.Failed);
            var invalidClock = Marked();
            invalidClock.ObservePresent(7, 0x1234, 10, double.NaN);
            T("nonfinite callback clock fails", invalidClock.Status == GraphicsStartupStatus.Failed);
        }

        private static void PresentSnapshots()
        {
            var empty = Marked();
            empty.ObservePresentSnapshot(0, 0, 0, 0, 0, 0);
            T("empty initial collector snapshot waits", empty.Status == GraphicsStartupStatus.Waiting && empty.PresentCallbacks == 0);
            var jump = Marked();
            jump.ObservePresentSnapshot(7, 0x1234, 61, 70, 1, 3);
            T("coherent count jump preserves actual callback span", jump.Status == GraphicsStartupStatus.Waiting &&
                jump.PresentCallbacks == 61 && jump.LaterPresentCallbacks == 60 && jump.PresentSeconds == 2);
            GraphicsStartupStatus status = GraphicsStartupStatus.Waiting;
            for (int i = 1; i <= 60; i++) status = jump.Sample(true, 70 + i, 3 + i / 100.0);
            T("count jump plus continued Updates and fresh callback can qualify", status == GraphicsStartupStatus.Passed);
            var backwards = Marked();
            backwards.ObservePresentSnapshot(7, 0x1234, 10, 19, 1, 1.5);
            backwards.ObservePresentSnapshot(7, 0x1234, 9, 20, 1, 1.6);
            T("backwards snapshot callback count fails", backwards.Status == GraphicsStartupStatus.Failed);
            var reset = Marked();
            reset.ObservePresentSnapshot(7, 0x1234, 1, 10, 1, 1);
            reset.ObservePresentSnapshot(0, 0, 0, 0, 0, 0);
            T("collector count reset after first callback fails", reset.Status == GraphicsStartupStatus.Failed);
            var origin = Marked();
            origin.ObservePresentSnapshot(7, 0x1234, 1, 10, 1, 1);
            origin.ObservePresentSnapshot(7, 0x1234, 2, 11, 1.01, 1.1);
            T("changed first callback timestamp fails", origin.Status == GraphicsStartupStatus.Failed);
            var olderClock = Marked();
            olderClock.ObservePresentSnapshot(7, 0x1234, 2, 11, 1, 1.2);
            olderClock.ObservePresentSnapshot(7, 0x1234, 3, 12, 1, 1.1);
            T("backwards snapshot callback clock fails", olderClock.Status == GraphicsStartupStatus.Failed);
            var beforeMarker = Marked();
            beforeMarker.ObservePresentSnapshot(7, 0x1234, 2, 11, 0.9, 1.1);
            T("collector span beginning before exact witness fails", beforeMarker.Status == GraphicsStartupStatus.Failed);
            var fault = Marked();
            fault.ObservePresentSnapshot(7, 0x1234, 1, 10, 1, 1, true);
            T("collector fault bit fails qualification", fault.Status == GraphicsStartupStatus.Failed);
        }

        private static void Deadlines()
        {
            var noMarker = new GraphicsStartupProgress(0);
            T("pre-menu startup is left to enclosing run deadline", noMarker.Sample(false, 1, 100) == GraphicsStartupStatus.Waiting);
            T("first menu sample starts missing-witness deadline", noMarker.Sample(true, 2, 100) == GraphicsStartupStatus.Waiting && noMarker.MainMenuSeen);
            T("missing witness still waits before thirty seconds", noMarker.Sample(true, 3, 129.99) == GraphicsStartupStatus.Waiting);
            T("missing witness fails at thirty seconds after menu", noMarker.Sample(true, 4, 130) == GraphicsStartupStatus.Failed &&
                noMarker.FailureReason.Contains("missing"));
            var markerTimeout = Marked();
            T("marker without later progress times out", markerTimeout.Sample(true, 10, 31) == GraphicsStartupStatus.Failed);
            var lateWitness = new GraphicsStartupProgress(0);
            lateWitness.Sample(true, 1, 2);
            lateWitness.ObserveLog(Source, "Info", Witness, 2, 32);
            T("late witness cannot rescue expired menu deadline", lateWitness.Status == GraphicsStartupStatus.Failed && !lateWitness.MarkerSeen);
            var missingMenu = Marked();
            Sixty(missingMenu, menu: false);
            T("good frame progress without menu still has marker deadline", missingMenu.Sample(false, 71, 31) == GraphicsStartupStatus.Failed);
        }

        private static void InvalidSamples()
        {
            var backwardsFrame = Marked();
            backwardsFrame.Sample(true, 12, 1.2);
            T("backwards sampled frame fails", backwardsFrame.Sample(true, 11, 1.3) == GraphicsStartupStatus.Failed);
            var backwardsTime = Marked();
            backwardsTime.Sample(true, 11, 2);
            T("backwards sampled clock fails", backwardsTime.Sample(true, 12, 1.9) == GraphicsStartupStatus.Failed);
            T("sample before witness fails", Marked().Sample(true, 9, 1) == GraphicsStartupStatus.Failed);
            T("negative frame fails", new GraphicsStartupProgress(0).Sample(false, -1, 0) == GraphicsStartupStatus.Failed);
            T("sample before clock origin fails", new GraphicsStartupProgress(5).Sample(false, 1, 4) == GraphicsStartupStatus.Failed);
            foreach (double value in new[] { double.NaN, double.PositiveInfinity, double.NegativeInfinity, -1.0 })
            {
                T("invalid sample seconds fail: " + value, new GraphicsStartupProgress(0).Sample(false, 1, value) == GraphicsStartupStatus.Failed);
                var marker = new GraphicsStartupProgress(0);
                marker.ObserveLog(Source, "Info", Witness, 1, value);
                T("invalid witness seconds fail without throwing: " + value, marker.Status == GraphicsStartupStatus.Failed);
                T("invalid constructor clock fails without throwing: " + value, new GraphicsStartupProgress(value).Status == GraphicsStartupStatus.Failed);
            }
        }

        private static void Errors()
        {
            var before = new GraphicsStartupProgress(0);
            before.ObserveLog(Source, "Error", new string('x', 10000), 0, 0);
            string firstReason = before.FailureReason;
            before.ObserveLog(Source, "Fatal", "second error", 1, 1);
            T("graphics error before witness fails with bounded first reason", before.Status == GraphicsStartupStatus.Failed &&
                firstReason.Length > 0 && firstReason.Length <= 256 && before.FailureReason == firstReason);
            var after = Marked();
            after.ObserveLog(Source, "Fatal", "render failure", 11, 1.1);
            T("graphics fatal after witness fails", after.Status == GraphicsStartupStatus.Failed && after.FailureReason.Contains("render failure"));
            T("failure remains terminal after otherwise valid progress", Sixty(after) == GraphicsStartupStatus.Failed);
            var unrelated = Marked();
            unrelated.ObserveLog("Other", "Error", "ordinary unrelated error", 11, 1.1);
            unrelated.ObserveLog(Source, "Warning", "ordinary graphics warning", 11, 1.1);
            T("unrelated errors and graphics warnings do not fail this narrow gate", Sixty(unrelated) == GraphicsStartupStatus.Passed);
            unrelated.ObserveLog(Source, "Error", "later graphics failure", 71, 3.1);
            T("observed graphics error overrides earlier qualification", unrelated.Status == GraphicsStartupStatus.Failed);
        }
    }
}
