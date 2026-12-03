using System;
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
        private static int engineEnters, engineFrame = -1;

        internal static void Install(ManualLogSource source, string pluginName, bool observeGc)
        {
            log = source; plugin = pluginName; watchGc = observeGc;
            unityThread = Thread.CurrentThread.ManagedThreadId;
            if (!observeGc) return;
            try
            {
                Emit("collector-mode", Stopwatch.GetTimestamp(), 0,
                    "mode=" + UnityEngine.Scripting.GarbageCollector.GCMode +
                    " incremental=" + (UnityEngine.Scripting.GarbageCollector.isIncremental ? "true" : "false") +
                    " slice_ns=" + UnityEngine.Scripting.GarbageCollector.incrementalTimeSliceNanoseconds.ToString(CultureInfo.InvariantCulture) +
                    " heap_bytes=" + GC.GetTotalMemory(false).ToString(CultureInfo.InvariantCulture));
            }
            catch (Exception error) { Emit("collector-mode", Stopwatch.GetTimestamp(), 0, "unavailable=" + error.GetType().Name); }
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
            coveredTicks += Stopwatch.GetTimestamp() - start;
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
                if (ms >= ThresholdMs) Emit("hook-covered", coveredFirst, ms, "paints=" + coveredPaints + " paint_frame=" + coveredFrame);
                coveredTicks = 0; coveredPaints = 0;
            }
            coveredFrame = frame;
            if (engineEnters > 0)
            {
                double wait = engineWait * 1000.0 / Stopwatch.Frequency, hold = engineHold * 1000.0 / Stopwatch.Frequency;
                string detail = "enters=" + engineEnters + " lock_frame=" + engineFrame +
                    " max_wait_ms=" + (engineWaitMax * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture) +
                    " max_hold_ms=" + (engineHoldMax * 1000.0 / Stopwatch.Frequency).ToString("0.###", CultureInfo.InvariantCulture);
                if (wait >= ThresholdMs) Emit("engine-wait", engineFirst, wait, detail);
                if (hold >= ThresholdMs) Emit("engine-hold", engineFirst, hold, detail);
                engineWait = engineHold = engineWaitMax = engineHoldMax = 0; engineEnters = 0;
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

        /// <summary>EngineScope, any thread: one use of the engine lock; only the Unity thread's are summed.</summary>
        internal static void EngineLock(long requested, long acquired, long released)
        {
            if (log == null || Thread.CurrentThread.ManagedThreadId != unityThread) return;
            long wait = acquired - requested, hold = released - acquired;
            if (engineEnters == 0) engineFirst = requested;
            engineEnters++; engineWait += wait; engineHold += hold;
            if (wait > engineWaitMax) engineWaitMax = wait;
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

        private EngineScope(object gate, long requested, long acquired)
        {
            this.gate = gate; this.requested = requested; this.acquired = acquired;
        }

        internal static EngineScope Enter(object gate)
        {
            long requested = Stopwatch.GetTimestamp();
            Monitor.Enter(gate);
            return new EngineScope(gate, requested, Stopwatch.GetTimestamp());
        }

        public void Dispose()
        {
            long released = Stopwatch.GetTimestamp();
            Monitor.Exit(gate);
            FramePhases.EngineLock(requested, acquired, released);
        }
    }
}
