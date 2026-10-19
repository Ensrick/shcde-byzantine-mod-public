using System;

namespace ByzantineSelfTest
{
    // MainViewModel.IsMapEditorMode starts true even in the front end. It is diagnostic state,
    // not a menu-visibility predicate. Keep each prerequisite visible in bounded run snapshots.
    internal readonly struct GraphicsMenuSnapshot
    {
        internal readonly bool MenuLinked, ViewModelPresent, ViewModelLoaded, HudPresent, IngameUiPresent;
        internal readonly bool DirectorPresent, EditorDirectorPresent, GameMapPresent;
        internal readonly bool? IsMapEditorMode, SimulationRunning;

        internal GraphicsMenuSnapshot(bool menuLinked, bool viewModelPresent, bool viewModelLoaded,
            bool hudPresent, bool ingameUiPresent, bool directorPresent, bool editorDirectorPresent,
            bool gameMapPresent, bool? isMapEditorMode, bool? simulationRunning)
        {
            MenuLinked = menuLinked; ViewModelPresent = viewModelPresent; ViewModelLoaded = viewModelLoaded;
            HudPresent = hudPresent; IngameUiPresent = ingameUiPresent; DirectorPresent = directorPresent;
            EditorDirectorPresent = editorDirectorPresent; GameMapPresent = gameMapPresent;
            IsMapEditorMode = isMapEditorMode; SimulationRunning = simulationRunning;
        }

        internal bool Ready => MenuLinked && ViewModelPresent && ViewModelLoaded && HudPresent &&
            IngameUiPresent && DirectorPresent && EditorDirectorPresent && GameMapPresent && SimulationRunning == false;
    }

    internal enum GraphicsStartupStatus { Waiting, Passed, Failed }

    /// <summary>
    /// Passive qualification of an exact graphics-init log witness, sustained direct render-callback
    /// entries and continued Update progress.
    /// This proves neither completed Present calls nor rendered pixels, input or audio behavior.
    /// All times use one monotonic clock epoch. The enclosing run bounds startup before the menu exists.
    /// </summary>
    internal sealed class GraphicsStartupProgress
    {
        internal const int MinimumFrames = 60;
        internal const int MinimumLaterPresentCallbacks = 60;
        internal const double MinimumSeconds = 2;
        internal const double TimeoutSeconds = 30;
        internal const double MaximumPresentAgeSeconds = 1;
        private const string GraphicsSource = "UU-ImGUI API";
        private const string InitWitness = "idxgiswapchain_present_hook_impl: dx11 init ok";
        private const int MaximumFailureLength = 256;

        private readonly object gate = new object();
        private readonly double startedSeconds;
        private GraphicsStartupStatus status;
        private bool markerSeen, mainMenuSeen, sampleSeen;
        private int markerFrame = -1, lastSampleFrame = -1, lastCountedFrame = -1, framesAfterMarker;
        private double markerSeconds = -1, firstMenuSeconds = -1, lastSampleSeconds, secondsAfterMarker;
        private int presentCallbacks, presentThreadId, lastPresentFrame = -1;
        private long swapChain;
        private double firstPresentSeconds = -1, lastPresentSeconds = -1, lastObservedPresentSeconds = -1, presentSeconds;
        private string failureReason = "";

        internal GraphicsStartupProgress(double startedSeconds)
        {
            this.startedSeconds = startedSeconds;
            if (!ValidSeconds(startedSeconds)) Fail("Invalid graphics-startup clock origin.");
        }

        internal GraphicsStartupStatus Status { get { lock (gate) return status; } }
        internal bool MarkerSeen { get { lock (gate) return markerSeen; } }
        internal int MarkerFrame { get { lock (gate) return markerFrame; } }
        internal double MarkerSeconds { get { lock (gate) return markerSeconds; } }
        internal int FramesAfterMarker { get { lock (gate) return framesAfterMarker; } }
        internal double SecondsAfterMarker { get { lock (gate) return secondsAfterMarker; } }
        internal bool MainMenuSeen { get { lock (gate) return mainMenuSeen; } }
        internal string FailureReason { get { lock (gate) return failureReason; } }
        internal int PresentCallbacks { get { lock (gate) return presentCallbacks; } }
        internal int LaterPresentCallbacks { get { lock (gate) return Math.Max(0, presentCallbacks - 1); } }
        internal double PresentSeconds { get { lock (gate) return presentSeconds; } }
        internal int PresentThreadId { get { lock (gate) return presentThreadId; } }
        internal double LastPresentSeconds { get { lock (gate) return lastPresentSeconds; } }
        internal long SwapChain { get { lock (gate) return swapChain; } }

        /// <summary>Safe for the render-thread log callback; unrelated lines have no effect.</summary>
        internal void ObserveLog(string source, string level, string text, int frame, double seconds)
        {
            if (!string.Equals(source, GraphicsSource, StringComparison.Ordinal)) return;
            bool error = string.Equals(level, "Error", StringComparison.Ordinal) ||
                string.Equals(level, "Fatal", StringComparison.Ordinal);
            bool witness = string.Equals(level, "Info", StringComparison.Ordinal) &&
                string.Equals(text, InitWitness, StringComparison.Ordinal);
            if (!error && !witness) return;

            lock (gate)
            {
                if (status == GraphicsStartupStatus.Failed) return;
                if (error)
                {
                    // Bound before concatenation: log payloads can be arbitrarily large.
                    string detail = text ?? "(no text)";
                    if (detail.Length > 192) detail = detail.Substring(0, 192);
                    Fail(GraphicsSource + " " + level + ": " + detail);
                    return;
                }
                if (frame < 0 || !ValidSeconds(seconds) || seconds < startedSeconds)
                {
                    Fail("Invalid graphics-init witness frame or clock.");
                    return;
                }
                // The first witness is immutable, including across repeated hook log lines.
                if (markerSeen) return;
                if (mainMenuSeen && seconds - firstMenuSeconds >= TimeoutSeconds)
                {
                    Fail("Graphics-init witness missing for 30 seconds after main-menu readiness.");
                    return;
                }
                markerSeen = true;
                markerFrame = lastCountedFrame = frame;
                markerSeconds = seconds;
            }
        }

        /// <summary>
        /// Managed test convenience: feeds the same snapshot validator one observation at a time.
        /// Do not call this locking method on the render callback; the adapter writes atomic fields only.
        /// </summary>
        internal void ObservePresent(int threadId, long swapChain, int unityFrame, double seconds, bool reentrant = false)
        {
            lock (gate)
            {
                if (status == GraphicsStartupStatus.Failed || !markerSeen) return;
                int count = presentCallbacks;
                if (count == 0 || unityFrame > lastPresentFrame) count = count == int.MaxValue ? count : count + 1;
                ObservePresentSnapshotCore(threadId, swapChain, count, unityFrame,
                    presentCallbacks == 0 ? seconds : firstPresentSeconds, seconds, reentrant);
            }
        }

        /// <summary>
        /// Main-thread consumption of a coherent atomic-field snapshot from the existing render callback.
        /// Count means distinct Unity frames, including the first callback. Jumps during a blocked main
        /// thread are legitimate. No callback replay, draw call or claim that Present returned is made.
        /// </summary>
        internal void ObservePresentSnapshot(int threadId, long swapChain, int callbackCount, int unityFrame,
            double firstSeconds, double lastSeconds, bool invalid = false)
        {
            lock (gate)
            {
                if (status == GraphicsStartupStatus.Failed || !markerSeen) return;
                ObservePresentSnapshotCore(threadId, swapChain, callbackCount, unityFrame, firstSeconds, lastSeconds, invalid);
            }
        }

        private void ObservePresentSnapshotCore(int threadId, long swapChain, int callbackCount, int unityFrame,
            double firstSeconds, double lastSeconds, bool invalid)
        {
            if (invalid)
            {
                Fail("Graphics render callback reported reentry or invalid collection state.");
                return;
            }
            if (callbackCount == 0 && presentCallbacks == 0) return;
            if (threadId <= 0 || swapChain == 0 || callbackCount <= 0 || unityFrame < markerFrame ||
                callbackCount > (long)unityFrame - markerFrame + 1 || !ValidSeconds(firstSeconds) ||
                !ValidSeconds(lastSeconds) || firstSeconds < markerSeconds || lastSeconds < firstSeconds)
            {
                Fail("Graphics render snapshot supplied an invalid identity, count, frame or clock.");
                return;
            }
            if (presentCallbacks > 0)
            {
                if (threadId != presentThreadId || swapChain != this.swapChain || firstSeconds != firstPresentSeconds)
                {
                    Fail("Graphics render snapshot changed thread, swap-chain or first-callback identity.");
                    return;
                }
                if (callbackCount < presentCallbacks || unityFrame < lastPresentFrame || lastSeconds < lastObservedPresentSeconds ||
                    (callbackCount == presentCallbacks && unityFrame != lastPresentFrame) ||
                    (callbackCount > presentCallbacks && (unityFrame <= lastPresentFrame ||
                        (long)callbackCount - presentCallbacks > (long)unityFrame - lastPresentFrame)))
                {
                    Fail("Graphics render snapshot count, frame or clock moved backwards or became inconsistent.");
                    return;
                }
                lastObservedPresentSeconds = lastSeconds;
                if (callbackCount == presentCallbacks) return;
            }
            else
            {
                presentThreadId = threadId;
                this.swapChain = swapChain;
                firstPresentSeconds = firstSeconds;
            }
            presentCallbacks = callbackCount;
            lastPresentFrame = unityFrame;
            lastPresentSeconds = lastObservedPresentSeconds = lastSeconds;
            presentSeconds = lastSeconds - firstPresentSeconds;
        }

        /// <summary>Call once per Unity Update, without throttling. Duplicate frames never count twice.</summary>
        internal GraphicsStartupStatus Sample(bool mainMenuReady, int frame, double seconds)
        {
            lock (gate)
            {
                if (status == GraphicsStartupStatus.Failed) return status;
                if (frame < 0 || !ValidSeconds(seconds) || seconds < startedSeconds ||
                    (sampleSeen && (frame < lastSampleFrame || seconds < lastSampleSeconds)))
                {
                    Fail("Graphics-startup samples moved backwards or supplied an invalid frame or clock.");
                    return status;
                }
                sampleSeen = true;
                lastSampleFrame = frame;
                lastSampleSeconds = seconds;
                if (mainMenuReady && !mainMenuSeen)
                {
                    mainMenuSeen = true;
                    firstMenuSeconds = seconds;
                }
                if (status == GraphicsStartupStatus.Passed) return status;
                if (!markerSeen)
                {
                    if (mainMenuSeen && seconds - firstMenuSeconds >= TimeoutSeconds)
                        Fail("Graphics-init witness missing for 30 seconds after main-menu readiness.");
                    return status;
                }
                if (frame < markerFrame || seconds < markerSeconds)
                {
                    Fail("Graphics-startup sample precedes the graphics-init witness.");
                    return status;
                }
                secondsAfterMarker = seconds - markerSeconds;
                if (secondsAfterMarker >= TimeoutSeconds)
                {
                    Fail("Graphics startup lacked qualified Update/menu progress within 30 seconds of its witness.");
                    return status;
                }
                if (frame > markerFrame && frame > lastCountedFrame)
                {
                    framesAfterMarker = (long)frame == (long)lastCountedFrame + 1 ? framesAfterMarker + 1 : 1;
                    lastCountedFrame = frame;
                }
                // A render-thread observation can race slightly ahead of this Update's timestamp.
                // Wait for the next Update instead of treating that cross-thread ordering as backwards time.
                bool freshPresent = presentCallbacks > 0 && seconds >= lastPresentSeconds &&
                    seconds - lastPresentSeconds <= MaximumPresentAgeSeconds;
                if (mainMenuReady && framesAfterMarker >= MinimumFrames && secondsAfterMarker >= MinimumSeconds &&
                    presentCallbacks - 1 >= MinimumLaterPresentCallbacks && presentSeconds >= MinimumSeconds && freshPresent)
                    status = GraphicsStartupStatus.Passed;
                return status;
            }
        }

        private static bool ValidSeconds(double value) =>
            !double.IsNaN(value) && !double.IsInfinity(value) && value >= 0;

        // Caller holds gate, except construction before the object becomes observable.
        private void Fail(string reason)
        {
            if (status == GraphicsStartupStatus.Failed) return;
            failureReason = reason.Length <= MaximumFailureLength ? reason : reason.Substring(0, MaximumFailureLength);
            status = GraphicsStartupStatus.Failed;
        }
    }
}
