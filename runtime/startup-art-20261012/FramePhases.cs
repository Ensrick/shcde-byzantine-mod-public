using System;
using System.Diagnostics;
using System.Globalization;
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

        internal static void Install(ManualLogSource source, string pluginName, bool observeGc)
        {
            log = source; plugin = pluginName; watchGc = observeGc;
        }

        internal static long Start() => Stopwatch.GetTimestamp();

        internal static void End(string stage, long start, string detail = null)
        {
            if (log == null) return;
            double ms = (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;
            if (ms >= ThresholdMs) Emit(stage, start, ms, detail);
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
            if (!watchGc) return;
            int gen0 = GC.CollectionCount(0), gen1 = GC.CollectionCount(1), gen2 = GC.CollectionCount(2);
            if (lastGen0 >= 0 && (gen0 != lastGen0 || gen1 != lastGen1 || gen2 != lastGen2))
                Emit("gc", Stopwatch.GetTimestamp(), 0,
                    "gen0=+" + (gen0 - lastGen0) + " gen1=+" + (gen1 - lastGen1) + " gen2=+" + (gen2 - lastGen2) +
                    " heap_bytes=" + GC.GetTotalMemory(false).ToString(CultureInfo.InvariantCulture));
            lastGen0 = gen0; lastGen1 = gen1; lastGen2 = gen2;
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
