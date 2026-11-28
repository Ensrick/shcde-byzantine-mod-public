// runtime/selftest/src/SelfTestDriver.cs
//
// PURPOSE: The per-frame host of the self-test (a hidden object that survives scene loads) and the frame
//          and simulation-tick loggers (CONVENTIONS.md section 9.8, PERF-02):
//   - Update: Time.unscaledDeltaTime and an independent Stopwatch interval since the previous Update; a
//     frame over 50 ms is recorded with UTC, frame number, both measurements, the time from this
//     component's Update to its LateUpdate in the previous frame, and the S1 placement window that was
//     in progress during that previous frame (the placement call runs inside this component's Update).
//   - LateUpdate: stamps the end of the frame's script phase and the window still in progress.
//   - Simulation ticks (GameTimeManagerAPI.OnTick, the simulation thread): counted; a gap over 100 ms
//     between two ticks is recorded with the window in progress.
//
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed class FrameRecord
    {
        public int Frame;
        public string Utc;
        public double DeltaMs;       // Time.unscaledDeltaTime of this Update (the previous frame's length)
        public double StopwatchMs;   // Stopwatch between the two Updates
        public double ScriptMs;      // previous frame: this Update -> this LateUpdate
        public int Window;           // placement window in progress during the previous frame
        // Frame remains this driver's current Update count, not Unity frameCount.
        // The measured interval belongs to the preceding driver callback.
        public int IntervalFrame;
        // Time.frameCount at this Update (0.1.21): the BZSTAT frame-phase rows of Units/Preview carry Unity frame numbers,
        // and the PERF-02 GC acceptance matches them by it instead of assuming Frame == Time.frameCount.
        public int UnityFrame = -1;
        public string ClockDomain;
        public long ClockFrequency, IntervalStartTimestamp, IntervalEndTimestamp, PreviousLateUpdateTimestamp;
        public int IntervalStartThreadId, IntervalEndThreadId, PreviousLateUpdateThreadId;
        public bool IntervalClockValid, PreviousLateUpdateAvailable;
    }

    internal sealed class SimGap
    {
        public int Tick;
        public string Utc;
        public double GapMs;
        public int Window;
    }

    internal sealed class SelfTestDriver : MonoBehaviour
    {
        private static Action _tick;
        private static GameObject _host;

        internal const double LongFrameMs = 50.0;
        internal const double LongTickMs = 100.0;
        internal const int MaxFrames = 20000;
        internal const int MaxGaps = 5000;

        private static readonly object Sync = new object();
        private static readonly List<FrameRecord> Frames = new List<FrameRecord>(1024);
        private static readonly List<SimGap> Gaps = new List<SimGap>(256);
        // Frames asked for by Unity frame number (S1's tab-click baseline): recorded whatever their length.
        private static readonly HashSet<int> WatchFramesSet = new HashSet<int>();
        private static readonly Dictionary<int, FrameRecord> WatchedFramesMap = new Dictionary<int, FrameRecord>();
        private static readonly Stopwatch Clock = Stopwatch.StartNew();

        private static long _lastUpdate, _thisUpdate;
        private static int _lastUpdateThreadId;
        private static long _lastLateUpdateTimestamp;
        private static int _lastLateUpdateThreadId, _lastLateUpdateFrame;
        private static double _lastScriptMs;
        private static int _lastWindow = -1;
        private static int _frame;
        internal static volatile bool FramesCapped, GapsCapped;

        // Simulation thread.
        private static long _lastTickAt;
        private static volatile int _ticks;
        internal static int Ticks => _ticks;

        internal static void Run(Action tick)
        {
            _tick = tick;
            if (_host != null) return;
            _host = new GameObject("ByzantineSelfTest.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(_host);
            _host.AddComponent<SelfTestDriver>();
        }

        private void Update()
        {
            // Absolute Stopwatch time, sampled once at the original boundary;
            // the existing elapsed difference/frequency calculation is unchanged.
            long now = Stopwatch.GetTimestamp();
            int threadId = Thread.CurrentThread.ManagedThreadId;
            long previousUpdate = _lastUpdate;
            int previousThreadId = _lastUpdateThreadId;
            _frame++;
            double sw = _lastUpdate == 0 ? 0 : (now - _lastUpdate) * 1000.0 / Stopwatch.Frequency;
            double dt = Time.unscaledDeltaTime * 1000.0;
            _lastUpdate = now;
            _lastUpdateThreadId = threadId;
            _thisUpdate = now;
            bool watched = false;
            int measured = Time.frameCount - 1;   // the Unity frame this interval measured
            lock (Sync) if (WatchFramesSet.Count > 0 && WatchFramesSet.Remove(measured)) watched = true;
            if (_frame > 1 && (dt > LongFrameMs || sw > LongFrameMs || watched))
            {
                var r = new FrameRecord {
                    Frame = _frame, UnityFrame = Time.frameCount, Utc = Evidence.Utc(), DeltaMs = dt, StopwatchMs = sw, ScriptMs = _lastScriptMs, Window = _lastWindow,
                    IntervalFrame = _frame - 1, ClockDomain = "stopwatch-gettimestamp", ClockFrequency = Stopwatch.Frequency,
                    IntervalStartTimestamp = previousUpdate, IntervalEndTimestamp = now,
                    IntervalStartThreadId = previousThreadId, IntervalEndThreadId = threadId,
                    IntervalClockValid = previousUpdate > 0 && now >= previousUpdate && Stopwatch.Frequency > 0,
                    PreviousLateUpdateTimestamp = _lastLateUpdateTimestamp, PreviousLateUpdateThreadId = _lastLateUpdateThreadId,
                    PreviousLateUpdateAvailable = _lastLateUpdateFrame == _frame - 1 &&
                        _lastLateUpdateTimestamp >= previousUpdate && _lastLateUpdateTimestamp <= now
                };
                lock (Sync)
                {
                    if (watched) WatchedFramesMap[measured] = r;
                    if (dt > LongFrameMs || sw > LongFrameMs)
                    {
                        if (Frames.Count < MaxFrames) Frames.Add(r);
                        else FramesCapped = true;
                    }
                }
            }
            _tick?.Invoke();
        }

        /// <summary>Called at the end of LateUpdate while set (S1's ghost probe samples the editor cursor there).</summary>
        internal static Action LateTick;

        private void LateUpdate()
        {
            long now = Stopwatch.GetTimestamp();
            _lastScriptMs = (now - _thisUpdate) * 1000.0 / Stopwatch.Frequency;
            _lastLateUpdateTimestamp = now;
            _lastLateUpdateThreadId = Thread.CurrentThread.ManagedThreadId;
            _lastLateUpdateFrame = _frame;
            _lastWindow = LogCapture.Window;
            LateTick?.Invoke();
        }

        internal static int FrameNumber => _frame;

        /// <summary>GameTimeManagerAPI.OnTick handler (simulation thread).</summary>
        internal static void OnSimTick(int tick)
        {
            long now = Clock.ElapsedTicks;
            int n = ++_ticks;
            long last = _lastTickAt;
            _lastTickAt = now;
            if (last == 0) return;
            double gap = (now - last) * 1000.0 / Stopwatch.Frequency;
            if (gap <= LongTickMs) return;
            var g = new SimGap { Tick = n, Utc = Evidence.Utc(), GapMs = gap, Window = LogCapture.Window };
            lock (Sync)
            {
                if (Gaps.Count < MaxGaps) Gaps.Add(g);
                else GapsCapped = true;
            }
        }

        internal static List<FrameRecord> FramesSince(int index, out int next)
        {
            lock (Sync)
            {
                next = Frames.Count;
                return index >= Frames.Count ? new List<FrameRecord>() : Frames.GetRange(index, Frames.Count - index);
            }
        }

        internal static List<SimGap> GapsSince(int index, out int next)
        {
            lock (Sync)
            {
                next = Gaps.Count;
                return index >= Gaps.Count ? new List<SimGap>() : Gaps.GetRange(index, Gaps.Count - index);
            }
        }

        internal static List<FrameRecord> AllFrames() { lock (Sync) return new List<FrameRecord>(Frames); }

        /// <summary>Records the intervals of Unity frames first..first+count-1 whatever their length (the long-frame list is
        /// unchanged); read them with <see cref="WatchedFrame"/>.</summary>
        internal static void WatchFrames(int firstUnityFrame, int count)
        {
            lock (Sync) for (int i = 0; i < count; i++) WatchFramesSet.Add(firstUnityFrame + i);
        }

        /// <summary>The record whose interval measured Unity frame <paramref name="unityFrame"/>, or null.</summary>
        internal static FrameRecord WatchedFrame(int unityFrame)
        {
            lock (Sync) return WatchedFramesMap.TryGetValue(unityFrame, out FrameRecord r) ? r : null;
        }
    }
}
