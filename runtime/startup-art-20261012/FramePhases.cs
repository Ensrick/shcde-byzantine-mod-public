using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Threading;
using BepInEx.Logging;
using UnityEngine;

namespace ByzantineStartupArt
{
    /// <summary>
    /// PERF-02c (Units 0.1.77.4 / Preview 0.1.18.5) diagnostics: up to 82 ms of the failing S1 frames fell before the first
    /// art-phase row and was not attributed. These rows cover the plugins' own other Unity-thread work: each driver phase,
    /// the covered (Byzantine) share of the SetBodySprite hook per frame, the editor placement call and its native part,
    /// and managed GC collections observed between frames. A row is written only when a phase took ThresholdMs or more
    /// (GC rows whenever a collection count moved), so ordinary frames add no log lines.
    /// Format: "BZSTAT schema=1 kind=counter plugin=... utc=(start) event=frame-phase stage=... frame=... elapsed_ms=... ...".
    /// PERF-02d: timed phases also carry alloc_bytes (managed heap growth during the phase, "gc" when a collection ran
    /// inside it), and Units writes an alloc-frame row when the heap grew 8 MiB or more between two frames without a
    /// collection, so the next S1 shows who fills the heap between the full collections.
    /// PERF-02e: Units also writes one collector-mode row at install (Unity's GarbageCollector mode, whether the incremental
    /// collector is on and its per-frame time slice), so a GC row can be read as a blocking or a sliced collection.
    /// Units 0.1.77.8 / Preview 0.1.18.8 (cold S1 run-20261203-155841: five window frames of 245-519 ms spent inside one
    /// paint with no art row, each beside a simulation-tick gap of the same length): engine-wait and engine-hold rows sum,
    /// per frame, how long the Unity thread waited for and then held EngineInterface.threadLock (the game engine thread's
    /// lock, taken by every route read through EngineScope), and Units writes a hook-slow row with the phases of any
    /// single paint of 50 ms or more. Rows at 2 ms or more, as for the other stages.
    /// Unity thread only.
    /// </summary>
    internal static class FramePhases
    {
        internal const double ThresholdMs = 2.0;
        private static ManualLogSource log;
        private static string plugin;
        private static bool watchGc;
        private static int lastGen0 = -1, lastGen1, lastGen2;
        private static long coveredTicks, coveredFirst;
        private static int coveredPaints, coveredFrame = -1;
        private const long FrameAllocRowBytes = 8L << 20;
        private static long lastFrameHeap = -1;
        private static int lastFrameGc = -1;
        // Timed phases nest (place-call > place-native) but never interleave: a small stack of their heap and GC state.
        private static readonly long[] stackTicks = new long[8], stackHeap = new long[8];
        private static readonly int[] stackGc = new int[8];
        private static int depth;
        private static int unityThread = -1;
        private const double SlowPaintMs = 50.0;
        // EngineInterface.threadLock on the Unity thread since the last FrameBegin (EngineScope).
        private static long engineWait, engineHold, engineWaitMax, engineHoldMax, engineFirst;
        private static string engineWaitSite; // Preview 0.1.18.11: the method whose single wait was the longest this frame
        private static int engineEnters, engineFrame = -1;
        // Units 0.1.77.9 / Preview 0.1.18.10: route reads served from EngineRead's cache because the engine held its lock.
        private static int engineCached;
        private static long engineCachedFirst;
        // Covered paint time while none of this plugin's timed phases was open (so a row-time sum need not count it twice).
        private static long coveredOutside;

        internal static bool OnUnityThread => unityThread >= 0 && Thread.CurrentThread.ManagedThreadId == unityThread;

        internal static void Install(ManualLogSource source, string pluginName, bool observeGc)
        {
            log = source; plugin = pluginName; watchGc = observeGc;
            unityThread = Thread.CurrentThread.ManagedThreadId;
            if (!observeGc) return;
            try { EmitCollectorMode(); }
            catch (Exception error) { Emit("collector-mode", Stopwatch.GetTimestamp(), 0, "unavailable=" + error.GetType().Name); }
        }

        // 0.1.77.9: its own method, so a runtime without Unity's GarbageCollector (the offline checks) fails inside the try.
        [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
        private static void EmitCollectorMode()
        {
            Emit("collector-mode", Stopwatch.GetTimestamp(), 0,
                "mode=" + UnityEngine.Scripting.GarbageCollector.GCMode +
                " incremental=" + (UnityEngine.Scripting.GarbageCollector.isIncremental ? "true" : "false") +
                " slice_ns=" + UnityEngine.Scripting.GarbageCollector.incrementalTimeSliceNanoseconds.ToString(CultureInfo.InvariantCulture) +
                " heap_bytes=" + GC.GetTotalMemory(false).ToString(CultureInfo.InvariantCulture));
        }

        /// <summary>A timed phase (driver, placement): its start, heap and GC count; pair every Start with one End.</summary>
        internal static long Start()
        {
            long now = Stopwatch.GetTimestamp();
            if (log != null && depth < stackTicks.Length)
            {
                stackTicks[depth] = now; stackHeap[depth] = GC.GetTotalMemory(false); stackGc[depth] = GC.CollectionCount(0);
                depth++;
            }
            return now;
        }

        /// <summary>The hook's per-paint stamp: time only, no heap read.</summary>
        internal static long Stamp() => Stopwatch.GetTimestamp();

        internal static void End(string stage, long start, string detail = null)
        {
            if (log == null) return;
            double ms = (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;
            string alloc = null;
            while (depth > 0)
            {
                depth--;
                if (stackTicks[depth] != start) continue;
                alloc = GC.CollectionCount(0) != stackGc[depth] ? "alloc_bytes=gc"
                    : "alloc_bytes=" + (GC.GetTotalMemory(false) - stackHeap[depth]).ToString(CultureInfo.InvariantCulture);
                break;
            }
            if (ms >= ThresholdMs) Emit(stage, start, ms, alloc == null ? detail : detail == null ? alloc : detail + " " + alloc);
        }

        /// <summary>SetBodySprite hook, after its covered-file check: add this paint's time to the frame's total.</summary>
        internal static void AddCovered(long start)
        {
            if (log == null) return;
            if (coveredPaints == 0) coveredFirst = start;
            long spent = Stopwatch.GetTimestamp() - start;
            coveredTicks += spent;
            if (depth == 0) coveredOutside += spent;
            coveredPaints++;
        }

        /// <summary>Plugin driver, once per frame before its own work: flush the last frame's covered total and GC counts.</summary>
        internal static void FrameBegin()
        {
            if (log == null) return;
            int frame = Time.frameCount;
            if (coveredPaints > 0)
            {
                double ms = coveredTicks * 1000.0 / Stopwatch.Frequency;
                if (ms >= ThresholdMs) Emit("hook-covered", coveredFirst, ms, "paints=" + coveredPaints + " paint_frame=" + coveredFrame +
                    " outside_ms=" + (coveredOutside * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture));
                coveredTicks = 0; coveredPaints = 0; coveredOutside = 0;
            }
            coveredFrame = frame;
            if (engineEnters > 0)
            {
                double wait = engineWait * 1000.0 / Stopwatch.Frequency, hold = engineHold * 1000.0 / Stopwatch.Frequency;
                string detail = "enters=" + engineEnters + " lock_frame=" + engineFrame +
                    " max_wait_ms=" + (engineWaitMax * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture) +
                    " max_hold_ms=" + (engineHoldMax * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture) +
                    " max_wait_site=" + (engineWaitSite ?? "-");
                detail += " cached=" + engineCached;
                if (wait >= ThresholdMs) Emit("engine-wait", engineFirst, wait, detail);
                if (hold >= ThresholdMs) Emit("engine-hold", engineFirst, hold, detail);
                engineWait = engineHold = engineWaitMax = engineHoldMax = 0; engineEnters = 0; engineWaitSite = null;
            }
            if (engineCached > 0)
            {
                Emit("engine-cached", engineCachedFirst, 0, "reads=" + engineCached + " lock_frame=" + engineFrame);
                engineCached = 0;
            }
            engineFrame = frame;
            if (!watchGc) return;
            long heap = GC.GetTotalMemory(false);
            int collections = GC.CollectionCount(0);
            if (lastFrameHeap >= 0 && collections == lastFrameGc && heap - lastFrameHeap >= FrameAllocRowBytes)
                Emit("alloc-frame", Stopwatch.GetTimestamp(), 0, "alloc_bytes=" + (heap - lastFrameHeap).ToString(CultureInfo.InvariantCulture));
            lastFrameHeap = heap; lastFrameGc = collections;
            int gen0 = GC.CollectionCount(0), gen1 = GC.CollectionCount(1), gen2 = GC.CollectionCount(2);
            if (lastGen0 >= 0 && (gen0 != lastGen0 || gen1 != lastGen1 || gen2 != lastGen2))
                Emit("gc", Stopwatch.GetTimestamp(), 0,
                    "gen0=+" + (gen0 - lastGen0) + " gen1=+" + (gen1 - lastGen1) + " gen2=+" + (gen2 - lastGen2) +
                    " heap_bytes=" + GC.GetTotalMemory(false).ToString(CultureInfo.InvariantCulture));
            lastGen0 = gen0; lastGen1 = gen1; lastGen2 = gen2;
        }

        /// <summary>EngineRead, Unity thread: one route read served from the cache while the engine held its lock.</summary>
        internal static void EngineCached()
        {
            if (log == null || !OnUnityThread) return;
            if (engineCached == 0) engineCachedFirst = Stopwatch.GetTimestamp();
            engineCached++;
        }

        /// <summary>
        /// Units 0.1.77.9 / Preview 0.1.18.10, plugin Awake: the S1 read-delay hook agreed with stress-harness. The delay
        /// applies only in a maintained self-test launch (batch mode, BYZ_SELFTEST_RUN, -byz-run with that id, -byz-scenario,
        /// -byz-selftest; MamelukVoiceTest's ProbeEnabled gate without its S1 test) and only for an integer of 1 to 2000 ms in
        /// BYZ_SELFTEST_READ_DELAY_MS. One acknowledgement row per plugin: event=read-delay delay_ms=N gate=on|off|invalid.
        /// Returns the delay to apply (0 when off or invalid).
        /// </summary>
        internal static int ConfigureReadDelay(ManualLogSource source, string pluginName)
        {
            string raw = null, gate = "off";
            int delay = 0;
            try
            {
                raw = Environment.GetEnvironmentVariable("BYZ_SELFTEST_READ_DELAY_MS");
                string run = Environment.GetEnvironmentVariable("BYZ_SELFTEST_RUN");
                string[] args = Environment.GetCommandLineArgs();
                int at = Array.IndexOf(args, "-byz-run");
                bool selfTest = BatchMode() && !string.IsNullOrWhiteSpace(run) && at >= 0 && at + 1 < args.Length &&
                    args[at + 1] == run && Array.IndexOf(args, "-byz-scenario") >= 0 && Array.IndexOf(args, "-byz-selftest") >= 0;
                if (selfTest && !string.IsNullOrEmpty(raw))
                {
                    if (int.TryParse(raw, NumberStyles.None, CultureInfo.InvariantCulture, out int ms) && ms >= 1 && ms <= 2000)
                    { delay = ms; gate = "on"; }
                    else gate = "invalid";
                }
            }
            catch (Exception) { delay = 0; gate = "off"; }
            try
            {
                source?.LogInfo("BZSTAT schema=1 kind=counter plugin=" + pluginName + " utc=" +
                    DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffffffZ", CultureInfo.InvariantCulture) +
                    " event=read-delay delay_ms=" + delay.ToString(CultureInfo.InvariantCulture) + " gate=" + gate);
            }
            catch (Exception) { }
            return delay;
        }

        [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
        private static bool BatchMode() => Application.isBatchMode;

        /// <summary>EngineScope, any thread: one use of the engine lock; only the Unity thread's are summed.</summary>
        internal static void EngineLock(long requested, long acquired, long released, string site = null)
        {
            if (log == null || Thread.CurrentThread.ManagedThreadId != unityThread) return;
            long wait = acquired - requested, hold = released - acquired;
            if (engineEnters == 0) engineFirst = requested;
            engineEnters++; engineWait += wait; engineHold += hold;
            if (wait > engineWaitMax) { engineWaitMax = wait; engineWaitSite = site; }
            if (hold > engineHoldMax) engineHoldMax = hold;
        }

        /// <summary>
        /// Units paint hook: a paint of SlowPaintMs or more writes hook-slow with its phases (select: unit reads and slot
        /// choice; ready: usable and first-use checks; draw: frame sprite, resolve, material; standing: heraldry; rest).
        /// A phase the paint did not reach is "-".
        /// </summary>
        internal static void SlowPaint(long start, long select, long ready, long draw, long standing, string key)
        {
            if (log == null) return;
            long end = Stopwatch.GetTimestamp();
            double total = (end - start) * 1000.0 / Stopwatch.Frequency;
            if (total < SlowPaintMs) return;
            long last = start;
            string Part(long at)
            {
                if (at == 0) return "-";
                string ms = ((at - last) * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture);
                last = at;
                return ms;
            }
            string detail = "select_ms=" + Part(select) + " ready_ms=" + Part(ready) + " draw_ms=" + Part(draw) +
                " standing_ms=" + Part(standing);
            detail += " rest_ms=" + ((end - last) * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture) +
                " variant=" + (key ?? "-");
            Emit("hook-slow", start, total, detail);
        }

        private static void Emit(string stage, long start, double ms, string detail)
        {
            try
            {
                DateTime utc = DateTime.UtcNow.AddTicks(-(long)((Stopwatch.GetTimestamp() - start) * 10000000.0 / Stopwatch.Frequency));
                log.LogInfo("BZSTAT schema=1 kind=counter plugin=" + plugin + " utc=" + utc.ToString("yyyy-MM-ddTHH:mm:ss.fffffffZ", CultureInfo.InvariantCulture) +
                    " event=frame-phase stage=" + stage + " frame=" + Time.frameCount.ToString(CultureInfo.InvariantCulture) +
                    " elapsed_ms=" + ms.ToString("R", CultureInfo.InvariantCulture) + (detail == null ? "" : " " + detail));
            }
            catch (Exception) { }
        }
    }
}

namespace ByzantineStartupArt
{
    /// <summary>
    /// Units 0.1.77.8 / Preview 0.1.18.8: the same Monitor enter and exit as lock (EngineInterface.threadLock), timed, so
    /// FramePhases can tell a Unity frame that waited for the game engine thread from one that held its lock. using
    /// (EngineScope.Enter(engineLock)) replaces lock (engineLock) one for one; nothing else changes.
    /// </summary>
    internal struct EngineScope : IDisposable
    {
        private readonly object gate;
        private readonly long requested, acquired;
        private readonly bool nested;
        private readonly string site;

        private EngineScope(object gate, long requested, long acquired, bool nested, string site)
        {
            this.gate = gate; this.requested = requested; this.acquired = acquired; this.nested = nested; this.site = site;
        }

        // site: the calling method's name (compile-time constant), reported for the frame's longest single wait.
        internal static EngineScope Enter(object gate, [System.Runtime.CompilerServices.CallerMemberName] string site = null)
        {
            bool nested = Monitor.IsEntered(gate); // already held by this thread (an EngineRead wrapper): counted once there
            long requested = Stopwatch.GetTimestamp();
            Monitor.Enter(gate);
            return new EngineScope(gate, requested, Stopwatch.GetTimestamp(), nested, site);
        }

        public void Dispose()
        {
            long released = Stopwatch.GetTimestamp();
            Monitor.Exit(gate);
            if (!nested) FramePhases.EngineLock(requested, acquired, released, site);
        }
    }

    /// <summary>
    /// Units 0.1.77.9 / Preview 0.1.18.10 (warm S1 run-20261203-165549: the Unity thread waited 2,155 ms in 858 frames for
    /// EngineInterface.threadLock and held it 103 ms; the engine holds it, our paint waits): route reads that paint the
    /// unit's frame take the lock without waiting. When the engine holds it, the last value this read returned for the same
    /// unit within MaxStaleFrames is used instead (engine-cached rows count them); without one, the read waits as before.
    /// Other threads always wait, as before. Unity thread only for the cache.
    /// </summary>
    internal static class EngineRead
    {
        internal const int MaxStaleFrames = 30, MaxEntries = 4096;

        internal static long Key(int unitId, int global) => ((long)unitId << 32) | (uint)global;

        /// <summary>The Unity frame number (replaceable by the offline checks, which run without Unity).</summary>
        internal static Func<int> FrameSource = () => Time.frameCount;

        /// <summary>True: the caller now holds the lock (read, Put, then Exit). False: cached holds the value to use.</summary>
        internal static bool Enter<T>(object gate, EngineReadCache<T> cache, long key, out T cached, out long requested, out long acquired)
        {
            cached = default(T);
            requested = Stopwatch.GetTimestamp();
            if (Monitor.TryEnter(gate)) { acquired = Stopwatch.GetTimestamp(); return true; }
            if (FramePhases.OnUnityThread && cache.TryGet(key, out cached)) { FramePhases.EngineCached(); acquired = 0; return false; }
            Monitor.Enter(gate);
            acquired = Stopwatch.GetTimestamp();
            return true;
        }

        internal static void Exit(object gate, long requested, long acquired,
            [System.Runtime.CompilerServices.CallerMemberName] string site = null)
        {
            long released = Stopwatch.GetTimestamp();
            Monitor.Exit(gate);
            FramePhases.EngineLock(requested, acquired, released, site);
        }
    }

    /// <summary>The last value of one route read per unit, with the Unity frame it was read in (Unity thread only).</summary>
    internal sealed class EngineReadCache<T>
    {
        private struct Entry { internal T Value; internal int Frame; }
        private readonly Dictionary<long, Entry> entries = new Dictionary<long, Entry>();

        internal void Put(long key, T value)
        {
            if (!FramePhases.OnUnityThread) return;
            if (entries.Count >= EngineRead.MaxEntries && !entries.ContainsKey(key)) entries.Clear();
            entries[key] = new Entry { Value = value, Frame = EngineRead.FrameSource() };
        }

        internal bool TryGet(long key, out T value)
        {
            if (entries.TryGetValue(key, out Entry entry) && EngineRead.FrameSource() - entry.Frame <= EngineRead.MaxStaleFrames)
            { value = entry.Value; return true; }
            value = default(T);
            return false;
        }
    }
}
