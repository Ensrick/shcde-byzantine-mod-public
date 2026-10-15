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
        private static readonly Stopwatch Clock = Stopwatch.StartNew();

        private static long _lastUpdate, _thisUpdate;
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
            long now = Clock.ElapsedTicks;
            _frame++;
            double sw = _lastUpdate == 0 ? 0 : (now - _lastUpdate) * 1000.0 / Stopwatch.Frequency;
            double dt = Time.unscaledDeltaTime * 1000.0;
            _lastUpdate = now;
            _thisUpdate = now;
            if (_frame > 1 && (dt > LongFrameMs || sw > LongFrameMs))
            {
                var r = new FrameRecord { Frame = _frame, Utc = Evidence.Utc(), DeltaMs = dt, StopwatchMs = sw, ScriptMs = _lastScriptMs, Window = _lastWindow };
                lock (Sync)
                {
                    if (Frames.Count < MaxFrames) Frames.Add(r);
                    else FramesCapped = true;
                }
            }
            _tick?.Invoke();
        }

        /// <summary>Called at the end of LateUpdate while set (S1's ghost probe samples the editor cursor there).</summary>
        internal static Action LateTick;

        private void LateUpdate()
        {
            _lastScriptMs = (Clock.ElapsedTicks - _thisUpdate) * 1000.0 / Stopwatch.Frequency;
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
    }
}
