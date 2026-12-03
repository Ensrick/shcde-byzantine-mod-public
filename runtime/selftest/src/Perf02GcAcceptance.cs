// runtime/selftest/src/Perf02GcAcceptance.cs
//
// PURPOSE: The accepted PERF-02 frame rule with garbage-collection attribution (lead, 2026-11-27; definitions in
//          runtime/units/recipes/0.1.77.6-perf02e/README.md "Exact definitions for the S1 check", commit 4718166d;
//          reference implementation gc_acceptance_dryrun.py there, with its outputs gc-acceptance-153351.txt and
//          gc-acceptance-163333.txt as test vectors). Pure: no Unity, BepInEx, SE or game reference, so GuardTests
//          compiles this same file.
//
//   (1) Every Byzantine placement-window frame that holds no collection: at most the limit (100 ms).
//   (2) A window frame that holds a collection passes when (a) it is at most the limit after subtracting the run's own
//       GC cost, and (b) collections land in Byzantine windows at most twice as often per window-second as in stock
//       windows (stock count floored at one collection). Amended by the lead (commit c1bc06060, after the collector-
//       mode row of run-20261127-172740 read mode=Enabled incremental=true): (b) counts only the blocking collections,
//       those whose GC row matches a harness long-frame record (over 50 ms), each in that record's window; the
//       all-collection rates are reported for reference.
//   (3) Backstop: no Byzantine placement-window frame over 150 ms, collection or not; and (amendment b5b5a5c5) no other
//       frame of the placement phase (stock windows, between windows) over 150 ms that holds any of our rows (work
//       rows, ByzantineUnits alloc-frame rows, Byzantine* art-phase rows inside the frame); such a frame without our
//       rows is reported, not counted. Amended by the lead (2026-12-03, after run-20261203-165549 frame 5779, a stock
//       tab click of 174.0 ms holding 12.5 ms of our rows): such a frame counts only when our rows' time pushes it over
//       (frame time minus the sum of our rows' elapsed_ms is under the backstop) or our rows are at least half of the
//       frame; otherwise it is reported with both numbers. Our rows' time is startup-perf's exact definition
//       (runtime/units/recipes/0.1.77.9-engine-reads/README.md "PERF-02 rule (3) amended", dry run commit 97bfbbfb):
//       the top-level Units/Preview phases of the frame (driver-panel, driver-refresh, driver-late, driver-menu,
//       tab-click, place-call), plus hook-covered (its outside_ms when the row has one, else all of it, an upper
//       bound), plus the top-level (parent_id=0) art rows of CataphractTest and IconBearerController inside the frame;
//       not engine-wait/hold, alloc-frame, nested phases (place-native, tab-native) or other art rows, which lie inside
//       those. Such a top-level art row without elapsed_ms keeps the frame counted (missing evidence never passes).
//       Which rows make a frame hold "our rows" is unchanged. Byzantine placement-window frames are unchanged (lead,
//       2026-12-03): over 150 ms they FAIL (3) as before; their our-rows time is recorded for reference.
//   The placement call (call_ms) and the stock-baseline rules stay in ScenarioS1.Perf02.
//   Units 0.1.77.8 / Preview 0.1.18.8 rows (lead and startup-perf, 2026-12-03; record
//   runtime/units/recipes/0.1.77.8-cold/README.md): engine-wait and engine-hold (the Unity thread's per-frame wait for
//   and hold of EngineInterface.threadLock, matched by their lock_frame= field) and hook-slow (a Units paint of 50 ms
//   or more, by frame=) are our work for (3) and attribution. Only hook-slow counts when a GC frame is tested for
//   GC-only: a full collection stops every managed thread, so a lock wait or hold spanning the pause is inflated by it.
//
// Inputs: the harness's long frames (over 50 ms, every window including -1), the placement windows, and the
// ByzantineUnits/ByzantinePreview "event=frame-phase" BZSTAT rows of the BepInEx log (uncapped).
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace ByzantineSelfTest
{
    internal sealed class Perf02Frame
    {
        public int Frame;           // the harness's Update count of the record
        public int UnityFrame = -1; // Time.frameCount at that Update (-1: not recorded, e.g. runs before 0.1.21)
        public int IntervalFrame;   // the harness's previous Update (the measured interval)
        public int Window;          // placement window in progress during the measured frame
        public double DtMs, SwMs, ScriptMs;
        public double UtcS = double.NaN;   // frame_utc: the end of the measured interval
        public double Ms => Math.Max(DtMs, SwMs);
        /// <summary>Unity frame number of the measured interval: the GC row of Unity frame F reports collections during
        /// F-1, which is the interval of the record taken at the Update of frame F.</summary>
        public int RecordUnityFrame => UnityFrame >= 0 ? UnityFrame : Frame;
    }

    internal sealed class Perf02Window
    {
        public int Index;
        public string Label, Group;
        public double StartS, WindowS;
        public bool Error;
        public bool Stock => Group == "stock";
    }

    internal sealed class Perf02PhaseRow
    {
        public string Plugin, Stage, Rest;
        public double UtcS;
        public int Frame, PaintFrame = -1, LockFrame = -1, Enters = -1;
        public double ElapsedMs;
        public double MaxWaitMs = -1, MaxHoldMs = -1;   // engine-wait / engine-hold detail: the largest single wait and hold
        public double OutsideMs = -1;                   // hook-covered outside_ms (Units 0.1.77.9 / Preview 0.1.18.10): paint time outside our phases
        public int Gen2;
        public long HeapBytes = -1, AllocBytes = -1;
        public bool EngineLock => Stage == "engine-wait" || Stage == "engine-hold";
        /// <summary>The Unity frame the work belongs to: its frame field, the paint frame for hook-covered, the lock frame for
        /// engine-wait and engine-hold (written at the next FrameBegin).</summary>
        public int WorkFrame => Stage == "hook-covered" && PaintFrame >= 0 ? PaintFrame : EngineLock && LockFrame >= 0 ? LockFrame : Frame;
    }

    /// <summary>A Byzantine* "event=art-phase" row: a Unity-thread art operation (no frame field; its utc is the start).</summary>
    internal sealed class Perf02ArtRow
    {
        public string Plugin, Stage;
        public double UtcS;
        public double ElapsedMs = -1;   // its elapsed_ms (-1: the row carries none)
        public int ParentId = -1;       // its parent_id (0: a top-level operation; -1: the row carries none)
        public string Name => Plugin.Replace("Byzantine", "") + ":" + Stage;
    }

    internal enum Perf02Outcome { Pass, Fail, Incomplete }

    /// <summary>
    /// One editor tab click of the S1 tab-click baseline (lead, 2026-11-27; measurement only, never a gate): the click's
    /// Unity frame, that frame's record (captured whatever its length), the longest of the next frames, whether a GC row
    /// matched it, the Units 0.1.77.7 tab-click / tab-native rows of that frame (elapsed and alloc_bytes), our own share
    /// of a Byzantine click (tab-click minus tab-native) and every other row of ours in the frame.
    /// </summary>
    internal sealed class Perf02TabClick
    {
        public string Which, Tab, PreState, PostState, Error;
        public bool PreStateSame = true;
        public int UnityFrame = -1;
        public Perf02Frame Frame;
        public double NextMaxMs = -1;
        public int NextFrames, GcCollections;
        public double TabClickMs = -1, TabNativeMs = -1;
        public long TabClickAlloc = -1, TabNativeAlloc = -1;
        public string TabClickDetail;
        public readonly List<string> OurRows = new List<string>();
        public bool TabRowsPresent => TabClickMs >= 0;
        /// <summary>Our own share: tab-click minus the game's calls inside it (tab-native, Byzantine only); -1 without a tab-click row.</summary>
        public double OurShareMs => TabClickMs < 0 ? -1 : TabClickMs - Math.Max(0, TabNativeMs);

        public string Describe()
        {
            if (Error != null) return $"{Which} ({Tab}): not measured: {Error}";
            var s = new System.Text.StringBuilder();
            s.Append(Which).Append(" (").Append(Tab).Append(") frame ").Append(UnityFrame).Append(": ");
            s.Append(Frame == null ? "frame not captured" : string.Format(CultureInfo.InvariantCulture, "{0:0.0} ms (dt {1:0.0}, sw {2:0.0}, script {3:0.0})", Frame.Ms, Frame.DtMs, Frame.SwMs, Frame.ScriptMs));
            if (NextMaxMs >= 0) s.Append(string.Format(CultureInfo.InvariantCulture, ", next {0} frames max {1:0.0} ms", NextFrames, NextMaxMs));
            s.Append(GcCollections > 0 ? $", GC in the frame ({GcCollections})" : ", no GC in the frame");
            if (!TabRowsPresent) s.Append(", no tab-click row (handler under 2 ms, or Units older than 0.1.77.7)");
            else
            {
                s.Append(string.Format(CultureInfo.InvariantCulture, ", tab-click {0:0.0} ms", TabClickMs));
                if (TabClickAlloc >= 0) s.Append(string.Format(CultureInfo.InvariantCulture, " ({0} bytes)", TabClickAlloc));
                if (TabNativeMs >= 0) s.Append(string.Format(CultureInfo.InvariantCulture, ", tab-native {0:0.0} ms{1}", TabNativeMs, TabNativeAlloc >= 0 ? $" ({TabNativeAlloc} bytes)" : ""));
                if (OurShareMs >= 0 && TabNativeMs >= 0) s.Append(string.Format(CultureInfo.InvariantCulture, ", our share {0:0.0} ms", OurShareMs));
            }
            s.Append("; our rows: ").Append(OurRows.Count == 0 ? "none" : string.Join(", ", OurRows));
            if (!PreStateSame) s.Append("; PRE-STATE DIFFERS: ").Append(PreState);
            if (PostState != null) s.Append("; after: ").Append(PostState);
            return s.ToString();
        }
    }

    /// <summary>EngineSummary's result: engine-wait against engine-hold per run, per Byzantine window, and hook-slow rows.</summary>
    internal sealed class Perf02EngineSummary
    {
        public sealed class StageTotals
        {
            public string Stage, MaxPlugin;
            public int Rows, MaxFrame = -1;
            public double TotalMs, MaxMs = -1, MaxSingleMs = -1;
            public readonly List<string> ByPlugin = new List<string>();
        }
        public sealed class WindowMax { public int Index; public string Label; public double MaxWaitMs, MaxHoldMs, WaitMs, HoldMs; }
        public readonly List<StageTotals> Stages = new List<StageTotals>();
        public readonly List<WindowMax> Windows = new List<WindowMax>();
        public readonly List<string> HookSlow = new List<string>();
        public StageTotals Wait => Stages.FirstOrDefault(x => x.Stage == "engine-wait");
        public StageTotals Hold => Stages.FirstOrDefault(x => x.Stage == "engine-hold");
        public bool Present => Stages.Any(x => x.Rows > 0) || HookSlow.Count > 0;

        public string Text()
        {
            if (!Present) return "engine-lock rows absent (Units older than 0.1.77.8 / Preview older than 0.1.18.8, or no frame of 2 ms or more), no hook-slow row";
            string One(StageTotals t) => t.Rows == 0 ? $"{t.Stage}: none"
                : string.Format(CultureInfo.InvariantCulture, "{0}: {1:0.0} ms in {2} frames, max {3:0.0} ms (frame {4}, {5}), largest single {6} {7:0.0} ms [{8}]", t.Stage, t.TotalMs, t.Rows, t.MaxMs, t.MaxFrame,
                    t.MaxPlugin.Replace("Byzantine", ""), t.Stage == "engine-wait" ? "wait" : "hold", t.MaxSingleMs, string.Join("; ", t.ByPlugin));
            double w = Wait.TotalMs, h = Hold.TotalMs;
            string share = w + h > 0 ? string.Format(CultureInfo.InvariantCulture, "; wait {0:0}% of wait+hold", 100 * w / (w + h)) : "";
            var top = Windows.OrderByDescending(x => Math.Max(x.MaxWaitMs, x.MaxHoldMs)).Take(5)
                .Select(x => string.Format(CultureInfo.InvariantCulture, "#{0} {1} wait max {2:0.0} hold max {3:0.0}", x.Index, x.Label, x.MaxWaitMs, x.MaxHoldMs));
            return $"{One(Wait)} | {One(Hold)}{share}; Byzantine windows with engine-lock rows: {Windows.Count}" + (Windows.Count > 0 ? " (largest: " + string.Join(", ", top) + ")" : "")
                + $"; hook-slow rows: {HookSlow.Count}; rows of 2 ms or more per frame only (totals are lower bounds)";
        }
    }

    internal sealed class Perf02FrameVerdict
    {
        public int Window, UnityFrame;
        public string Label, Rule, Detail;
        public double Ms, AfterCostMs = -1;
        public double OurMs = -1;   // (3) frames: our rows' time by the amendment's definition (-1: not computed)
        public Perf02Outcome Outcome;
        public bool OutsideByzantineWindows;   // amendment b5b5a5c5: a stock-window or between-window frame
        public override string ToString() => (OutsideByzantineWindows ? $"frame {UnityFrame} {Label} {Ms:0.0} ms" : $"#{Window} {Label} frame {Ms:0.0} ms")
            + $": {Outcome.ToString().ToUpperInvariant()} {Rule} {Detail}".TrimEnd();
    }

    internal sealed class Perf02GcResult
    {
        public bool EvidencePresent;
        public string Evidence;
        public int UnitsRows, GcRowsInPhase, CollectionsInPhase, LongGcRows;
        public double CostMs = -1;
        public int CostFrames;
        public int ByzCollections, StockCollections, ByzHeld, StockHeld, ByzWindows, StockWindows;   // blocking collections (amended (2b))
        public int AllByzCollections, AllStockCollections;                                         // every collection, by the GC row's utc window (reference)
        public double ByzSeconds, StockSeconds, ByzRate = -1, StockRate = -1, StockRateFloored = -1, Ratio = -1;
        public bool RateMeasurable, RateOk;
        public int FrameNumberMismatches;
        public readonly List<Perf02FrameVerdict> Verdicts = new List<Perf02FrameVerdict>();
        public readonly List<string> LongGcFrames = new List<string>();
        /// <summary>Placement-phase frames over the backstop outside the Byzantine windows with none of our rows: reported only.</summary>
        public readonly List<string> Reported = new List<string>();

        /// <summary>FAIL on any failing frame; otherwise INCOMPLETE on an incomplete frame or missing GC evidence (never PASS on
        /// missing evidence); otherwise PASS.</summary>
        public Perf02Outcome Outcome => Verdicts.Any(v => v.Outcome == Perf02Outcome.Fail) ? Perf02Outcome.Fail
            : !EvidencePresent || Verdicts.Any(v => v.Outcome == Perf02Outcome.Incomplete) ? Perf02Outcome.Incomplete : Perf02Outcome.Pass;

        public string RateText => !EvidencePresent ? "(2b) not evaluated: " + Evidence
            : !RateMeasurable ? "(2b) not measurable (no completed stock or Byzantine window)"
            : string.Format(CultureInfo.InvariantCulture, "(2b) Byzantine windows {0} blocking collections in {1:0.0} s = {2:0.000}/s ({3}/{4} windows); stock {5} in {6:0.0} s = {7:0.000}/s, floored {8:0.000}/s ({9}/{10} windows): ratio {11:0.00}, limit 2 -> {12}",
                ByzCollections, ByzSeconds, ByzRate, ByzHeld, ByzWindows, StockCollections, StockSeconds, StockRate, StockRateFloored, StockHeld, StockWindows, Ratio, RateOk ? "PASS" : "FAIL");

        public string AllRateText => !EvidencePresent || !RateMeasurable ? "" : string.Format(CultureInfo.InvariantCulture,
            "all collections (reference, not judged): Byzantine windows {0} = {1:0.000}/s, stock {2} = {3:0.000}/s",
            AllByzCollections, AllByzCollections / ByzSeconds, AllStockCollections, AllStockCollections / StockSeconds);

        public string CostText => !EvidencePresent ? "run GC cost not evaluated"
            : CostMs < 0 ? "run GC cost not measurable in this run (no GC-only frame over 50 ms in the placement phase)"
            : string.Format(CultureInfo.InvariantCulture, "run GC cost {0:0.0} ms (median of {1} GC-only frame(s) over 50 ms in the placement phase)", CostMs, CostFrames);
    }

    internal static class Perf02Gc
    {
        public const double LongFrameMs = 50, WorkMs = 2, RateLimit = 2;
        // tab-click / tab-native: Units 0.1.77.7 rows for the editor tab click (c1bc06060).
        public static readonly string[] WorkStages = { "driver-panel", "driver-refresh", "driver-late", "driver-menu", "hook-covered", "place-call", "place-native", "tab-click", "tab-native",
            "engine-wait", "engine-hold", "hook-slow" };
        private static readonly Regex Row = new Regex(@"BZSTAT schema=1 kind=counter plugin=(\S+) utc=(\S+) event=frame-phase stage=(\S+) frame=(\d+) elapsed_ms=(\S+)(.*)", RegexOptions.CultureInvariant);
        private static readonly Regex Gen2 = new Regex(@"\bgen2=\+(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Heap = new Regex(@"\bheap_bytes=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Paint = new Regex(@"\bpaint_frame=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Alloc = new Regex(@"\balloc_bytes=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex LockFrameRx = new Regex(@"\block_frame=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex ArtElapsed = new Regex(@"\belapsed_ms=([0-9.]+)", RegexOptions.CultureInvariant);
        private static readonly Regex ArtParent = new Regex(@"\bparent_id=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex OutsideRx = new Regex(@"\boutside_ms=([0-9.]+)", RegexOptions.CultureInvariant);
        /// <summary>The top-level phases whose time is ours for the (3) amendment (nested place-native/tab-native lie inside).</summary>
        public static readonly string[] TopStages = { "driver-panel", "driver-refresh", "driver-late", "driver-menu", "tab-click", "place-call" };
        /// <summary>Plugins with no frame-phase rows whose top-level art rows are added to our time.</summary>
        public static readonly string[] PhaselessArtPlugins = { "ByzantineCataphractTest", "ByzantineIconBearerController" };

        /// <summary>
        /// Our rows' time in one frame for the (3) amendment (startup-perf's definition, 97bfbbfb): top-level Units/Preview
        /// phases plus hook-covered (outside_ms, else all of it) of its interval, plus the top-level art rows of the
        /// phaseless plugins inside [start, end]. <paramref name="untimed"/> counts such art rows without elapsed_ms.
        /// </summary>
        public static double OurMs(IList<Perf02PhaseRow> intervalWork, IList<Perf02ArtRow> arts, double startUtc, double endUtc, out int untimed)
        {
            double sum = 0;
            foreach (var o in intervalWork ?? new List<Perf02PhaseRow>())
            {
                if (o.Plugin != "ByzantineUnits" && o.Plugin != "ByzantinePreview") continue;
                if (Array.IndexOf(TopStages, o.Stage) >= 0) sum += o.ElapsedMs;
                else if (o.Stage == "hook-covered") sum += o.OutsideMs >= 0 ? o.OutsideMs : o.ElapsedMs;
            }
            var top = (arts ?? new List<Perf02ArtRow>()).Where(a => Array.IndexOf(PhaselessArtPlugins, a.Plugin) >= 0 && a.ParentId == 0 && startUtc <= a.UtcS && a.UtcS <= endUtc).ToList();
            untimed = top.Count(a => a.ElapsedMs < 0);
            return sum + top.Where(a => a.ElapsedMs >= 0).Sum(a => a.ElapsedMs);
        }
        private static readonly Regex EntersRx = new Regex(@"\benters=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex MaxWaitRx = new Regex(@"\bmax_wait_ms=([0-9.]+)", RegexOptions.CultureInvariant);
        private static readonly Regex MaxHoldRx = new Regex(@"\bmax_hold_ms=([0-9.]+)", RegexOptions.CultureInvariant);
        private static readonly Regex Art = new Regex(@"plugin=(Byzantine\S+) .*?utc=(\S+) .*?event=art-phase stage=(\S+)", RegexOptions.CultureInvariant);

        /// <summary>One Byzantine* art-phase row, or null.</summary>
        public static Perf02ArtRow ParseArt(string text)
        {
            if (string.IsNullOrEmpty(text) || text.IndexOf("event=art-phase", StringComparison.Ordinal) < 0) return null;
            Match m = Art.Match(text);
            if (!m.Success) return null;
            double utc = UtcSeconds(m.Groups[2].Value);
            if (double.IsNaN(utc)) return null;
            var a = new Perf02ArtRow { Plugin = m.Groups[1].Value, Stage = m.Groups[3].Value, UtcS = utc };
            Match e = ArtElapsed.Match(text, m.Index + m.Length);
            if (e.Success && double.TryParse(e.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double ms)) a.ElapsedMs = ms;
            Match p = ArtParent.Match(text, m.Index + m.Length);
            if (p.Success && int.TryParse(p.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int pid)) a.ParentId = pid;
            return a;
        }

        /// <summary>One frame-phase BZSTAT row, or null (also for a row whose numbers or utc do not parse).</summary>
        public static Perf02PhaseRow Parse(string text)
        {
            if (string.IsNullOrEmpty(text) || text.IndexOf("event=frame-phase", StringComparison.Ordinal) < 0) return null;
            Match m = Row.Match(text);
            if (!m.Success) return null;
            if (!int.TryParse(m.Groups[4].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int frame)) return null;
            if (!double.TryParse(m.Groups[5].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double ms)) return null;
            double utc = UtcSeconds(m.Groups[2].Value);
            if (double.IsNaN(utc)) return null;
            string rest = m.Groups[6].Value;
            var r = new Perf02PhaseRow { Plugin = m.Groups[1].Value, Stage = m.Groups[3].Value, Frame = frame, ElapsedMs = ms, UtcS = utc, Rest = rest.Trim() };
            Match g = Gen2.Match(rest);
            if (g.Success && int.TryParse(g.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int n)) r.Gen2 = n;
            Match h = Heap.Match(rest);
            if (h.Success && long.TryParse(h.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out long hb)) r.HeapBytes = hb;
            Match p = Paint.Match(rest);
            if (p.Success && int.TryParse(p.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int pf)) r.PaintFrame = pf;
            Match al = Alloc.Match(rest);
            if (al.Success && long.TryParse(al.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out long ab)) r.AllocBytes = ab;
            Match lf = LockFrameRx.Match(rest);
            if (lf.Success && int.TryParse(lf.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int lfv)) r.LockFrame = lfv;
            Match en = EntersRx.Match(rest);
            if (en.Success && int.TryParse(en.Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int env)) r.Enters = env;
            Match mw = MaxWaitRx.Match(rest);
            if (mw.Success && double.TryParse(mw.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double mwv)) r.MaxWaitMs = mwv;
            Match mh = MaxHoldRx.Match(rest);
            if (mh.Success && double.TryParse(mh.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double mhv)) r.MaxHoldMs = mhv;
            Match om = OutsideRx.Match(rest);
            if (om.Success && double.TryParse(om.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double omv)) r.OutsideMs = omv;
            return r;
        }

        /// <summary>Seconds since 1970 of an ISO-8601 UTC stamp ("...Z", any fraction length); NaN when unreadable.</summary>
        public static double UtcSeconds(string s)
        {
            if (string.IsNullOrEmpty(s)) return double.NaN;
            if (!DateTime.TryParse(s, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out DateTime d)) return double.NaN;
            return (d - new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc)).TotalSeconds;
        }

        public static Perf02GcResult Evaluate(IList<Perf02Frame> frames, IList<Perf02Window> windows, IList<Perf02PhaseRow> rows, double limitMs, double backstopMs,
            IList<Perf02ArtRow> arts = null)
        {
            var r = new Perf02GcResult();
            frames = frames ?? new List<Perf02Frame>();
            windows = windows ?? new List<Perf02Window>();
            rows = rows ?? new List<Perf02PhaseRow>();
            arts = arts ?? new List<Perf02ArtRow>();
            r.FrameNumberMismatches = frames.Count(f => f.UnityFrame >= 0 && f.UnityFrame != f.Frame);
            r.UnitsRows = rows.Count(x => x.Plugin == "ByzantineUnits");
            var mode = rows.FirstOrDefault(x => x.Plugin == "ByzantineUnits" && x.Stage == "collector-mode");
            r.EvidencePresent = r.UnitsRows > 0;
            r.Evidence = mode != null ? "collector-mode " + mode.Rest
                : r.UnitsRows > 0 ? $"no collector-mode row (Units older than 0.1.77.6); {r.UnitsRows} ByzantineUnits frame-phase rows"
                : "ABSENT: no ByzantineUnits frame-phase row (Units absent, older than 0.1.77.4 or not loaded); the GC parts cannot be evaluated";

            var byz = windows.Where(w => !w.Stock && !w.Error).ToList();
            var stock = windows.Where(w => w.Stock && !w.Error).ToList();
            var work = new Dictionary<int, List<Perf02PhaseRow>>();
            foreach (var x in rows)
                if ((x.Plugin == "ByzantineUnits" || x.Plugin == "ByzantinePreview") && Array.IndexOf(WorkStages, x.Stage) >= 0 && x.ElapsedMs >= WorkMs)
                {
                    if (!work.TryGetValue(x.WorkFrame, out var l)) work[x.WorkFrame] = l = new List<Perf02PhaseRow>();
                    l.Add(x);
                }
            if (!r.EvidencePresent)
            {
                // Every Byzantine window frame over the limit is judged by (1) alone; never PASS on missing evidence.
                foreach (var w in byz)
                    foreach (var f in frames.Where(f => f.Window == w.Index && f.Ms > limitMs))
                        r.Verdicts.Add(new Perf02FrameVerdict { Window = w.Index, Label = w.Label, UnityFrame = f.RecordUnityFrame - 1, Ms = f.Ms, Outcome = Perf02Outcome.Fail,
                            Rule = f.Ms > backstopMs ? "(3)" : "(1)", Detail = f.Ms > backstopMs ? $"over {backstopMs:0} ms" : "GC evidence absent, judged by (1) alone" });
                OutsideBackstop(r, frames, windows, byz, rows, arts, work, backstopMs);
                return r;
            }

            var byRecordFrame = new Dictionary<int, Perf02Frame>();
            foreach (var f in frames) byRecordFrame[f.RecordUnityFrame] = f;
            int WindowOf(double t)
            {
                foreach (var w in windows) if (w.StartS <= t && t <= w.StartS + w.WindowS) return w.Index;
                return -1;
            }
            double first = windows.Count == 0 ? double.MaxValue : windows.Min(w => w.StartS);
            double last = windows.Count == 0 ? double.MinValue : windows.Max(w => w.StartS + w.WindowS);
            var phaseGc = rows.Where(x => x.Plugin == "ByzantineUnits" && x.Stage == "gc" && first <= x.UtcS && x.UtcS <= last)
                .Select(x => new { Row = x, Rec = byRecordFrame.TryGetValue(x.Frame, out var f) ? f : null, Win = WindowOf(x.UtcS) }).ToList();
            r.GcRowsInPhase = phaseGc.Count;
            r.CollectionsInPhase = phaseGc.Sum(g => g.Row.Gen2);
            var longGc = phaseGc.Where(g => g.Rec != null).ToList();
            r.LongGcRows = longGc.Count;
            var gcOnly = new List<double>();
            foreach (var g in longGc)
            {
                var ours = work.TryGetValue(g.Row.Frame - 1, out var l) ? l : new List<Perf02PhaseRow>();
                // GC-only ignores engine-wait/engine-hold (inflated by the collection's own pause); they are still named.
                bool only = ours.All(o => o.EngineLock);
                if (only) gcOnly.Add(g.Rec.Ms);
                string named = string.Join(", ", ours.Select(o => string.Format(CultureInfo.InvariantCulture, "{0}:{1} {2:0.0}", o.Plugin.Replace("Byzantine", ""), o.Stage, o.ElapsedMs)));
                r.LongGcFrames.Add(string.Format(CultureInfo.InvariantCulture, "frame {0} window {1} {2:0.0} ms heap {3} MiB, our rows: {4}", g.Row.Frame - 1, g.Win, g.Rec.Ms,
                    g.Row.HeapBytes >= 0 ? (g.Row.HeapBytes >> 20).ToString(CultureInfo.InvariantCulture) : "-",
                    ours.Count == 0 ? "none (GC-only)" : only ? named + " (GC-only: engine-lock rows only)" : named));
            }
            if (gcOnly.Count > 0) { r.CostMs = Median(gcOnly); r.CostFrames = gcOnly.Count; }

            var byzIds = new HashSet<int>(byz.Select(w => w.Index));
            var stockIds = new HashSet<int>(stock.Select(w => w.Index));
            r.ByzWindows = byz.Count; r.StockWindows = stock.Count;
            // Amended (2b): blocking collections only (the GC row matches a long-frame record), in that record's window.
            r.ByzCollections = longGc.Where(g => byzIds.Contains(g.Rec.Window)).Sum(g => g.Row.Gen2);
            r.StockCollections = longGc.Where(g => stockIds.Contains(g.Rec.Window)).Sum(g => g.Row.Gen2);
            r.ByzHeld = longGc.Where(g => byzIds.Contains(g.Rec.Window)).Select(g => g.Rec.Window).Distinct().Count();
            r.StockHeld = longGc.Where(g => stockIds.Contains(g.Rec.Window)).Select(g => g.Rec.Window).Distinct().Count();
            r.AllByzCollections = phaseGc.Where(g => byzIds.Contains(g.Win)).Sum(g => g.Row.Gen2);
            r.AllStockCollections = phaseGc.Where(g => stockIds.Contains(g.Win)).Sum(g => g.Row.Gen2);
            r.ByzSeconds = byz.Sum(w => w.WindowS); r.StockSeconds = stock.Sum(w => w.WindowS);
            r.RateMeasurable = r.ByzSeconds > 0 && r.StockSeconds > 0;
            if (r.RateMeasurable)
            {
                r.ByzRate = r.ByzCollections / r.ByzSeconds;
                r.StockRate = r.StockCollections / r.StockSeconds;
                r.StockRateFloored = Math.Max(r.StockCollections, 1) / r.StockSeconds;   // twice a zero rate is zero
                r.Ratio = r.ByzRate / r.StockRateFloored;
                r.RateOk = r.ByzRate <= RateLimit * r.StockRateFloored;
            }

            foreach (var w in byz)
                foreach (var f in frames.Where(f => f.Window == w.Index))
                {
                    double ms = f.Ms;
                    if (ms <= limitMs) continue;
                    var v = new Perf02FrameVerdict { Window = w.Index, Label = w.Label, UnityFrame = f.RecordUnityFrame - 1, Ms = ms };
                    bool held = longGc.Any(g => ReferenceEquals(g.Rec, f));
                    if (ms > backstopMs)
                    {
                        v.Outcome = Perf02Outcome.Fail; v.Rule = "(3)"; v.Detail = $"over {backstopMs:0} ms";
                        if (!double.IsNaN(f.UtcS)) v.OurMs = OurMs(work.TryGetValue(f.RecordUnityFrame - 1, out var fw) ? fw : null, arts, f.UtcS - ms / 1000.0, f.UtcS, out _);
                    }
                    else if (!held) { v.Outcome = Perf02Outcome.Fail; v.Rule = "(1)"; v.Detail = "no collection in this frame"; }
                    else if (r.CostMs < 0) { v.Outcome = Perf02Outcome.Incomplete; v.Rule = "(2a)"; v.Detail = "run GC cost not measurable"; }
                    else if (ms - r.CostMs > limitMs) { v.Outcome = Perf02Outcome.Fail; v.Rule = "(2a)"; v.AfterCostMs = ms - r.CostMs; v.Detail = string.Format(CultureInfo.InvariantCulture, "{0:0.0} ms after the GC cost", v.AfterCostMs); }
                    else if (!r.RateMeasurable) { v.Outcome = Perf02Outcome.Incomplete; v.Rule = "(2b)"; v.AfterCostMs = ms - r.CostMs; v.Detail = "window GC rate not measurable"; }
                    else if (!r.RateOk) { v.Outcome = Perf02Outcome.Fail; v.Rule = "(2b)"; v.AfterCostMs = ms - r.CostMs; v.Detail = string.Format(CultureInfo.InvariantCulture, "{0:0.0} ms after the GC cost, but window GC rate {1:0.00}x stock", v.AfterCostMs, r.Ratio); }
                    else { v.Outcome = Perf02Outcome.Pass; v.Rule = "(2)"; v.AfterCostMs = ms - r.CostMs; v.Detail = string.Format(CultureInfo.InvariantCulture, "{0:0.0} ms after the GC cost", v.AfterCostMs); }
                    r.Verdicts.Add(v);
                }
            OutsideBackstop(r, frames, windows, byz, rows, arts, work, backstopMs);
            return r;
        }

        /// <summary>
        /// The engine-lock A/B measurement (lead, 2026-12-03): per run, engine-wait (we waited for the engine thread's lock)
        /// against engine-hold (we held it), totals and maxima per plugin, the largest single wait and hold, per Byzantine
        /// window the largest rows, and every hook-slow row. Rows exist only at 2 ms or more per frame, so totals are lower
        /// bounds. Measurement only.
        /// </summary>
        public static Perf02EngineSummary EngineSummary(IList<Perf02PhaseRow> rows, IList<Perf02Window> windows)
        {
            rows = rows ?? new List<Perf02PhaseRow>();
            windows = windows ?? new List<Perf02Window>();
            var s = new Perf02EngineSummary();
            var ours = rows.Where(x => x.Plugin == "ByzantineUnits" || x.Plugin == "ByzantinePreview").ToList();
            foreach (var stage in new[] { "engine-wait", "engine-hold" })
            {
                var st = ours.Where(x => x.Stage == stage).ToList();
                var t = new Perf02EngineSummary.StageTotals { Stage = stage, Rows = st.Count, TotalMs = st.Sum(x => x.ElapsedMs) };
                var top = st.OrderByDescending(x => x.ElapsedMs).FirstOrDefault();
                if (top != null) { t.MaxMs = top.ElapsedMs; t.MaxFrame = top.WorkFrame; t.MaxPlugin = top.Plugin; }
                t.MaxSingleMs = st.Count == 0 ? -1 : st.Max(x => stage == "engine-wait" ? x.MaxWaitMs : x.MaxHoldMs);
                foreach (var p in st.GroupBy(x => x.Plugin).OrderBy(gp => gp.Key, StringComparer.Ordinal))
                    t.ByPlugin.Add(string.Format(CultureInfo.InvariantCulture, "{0} {1:0.0} ms in {2} frames (max {3:0.0})", p.Key.Replace("Byzantine", ""), p.Sum(x => x.ElapsedMs), p.Count(), p.Max(x => x.ElapsedMs)));
                s.Stages.Add(t);
            }
            var byz = windows.Where(w => !w.Stock && !w.Error).ToList();
            foreach (var w in byz)
            {
                var inside = ours.Where(x => x.EngineLock && w.StartS <= x.UtcS && x.UtcS <= w.StartS + w.WindowS).ToList();
                if (inside.Count == 0) continue;
                double MaxOf(string stage) => inside.Where(x => x.Stage == stage).Select(x => x.ElapsedMs).DefaultIfEmpty(0).Max();
                s.Windows.Add(new Perf02EngineSummary.WindowMax { Index = w.Index, Label = w.Label, MaxWaitMs = MaxOf("engine-wait"), MaxHoldMs = MaxOf("engine-hold"),
                    WaitMs = inside.Where(x => x.Stage == "engine-wait").Sum(x => x.ElapsedMs), HoldMs = inside.Where(x => x.Stage == "engine-hold").Sum(x => x.ElapsedMs) });
            }
            s.HookSlow.AddRange(ours.Where(x => x.Stage == "hook-slow").Select(x => string.Format(CultureInfo.InvariantCulture, "frame {0} {1:0.0} ms {2}", x.Frame, x.ElapsedMs, x.Rest)));
            return s;
        }

        /// <summary>The S1 tab-click baseline (Perf02TabClick) for one click of Unity frame <paramref name="clickFrame"/>: its
        /// record (interval = the click frame, captured at the next Update), the next frames, the GC row of frame click+1, the
        /// tab rows and our other rows of the click frame (work rows by frame, alloc-frame rows of click+1, art rows inside).</summary>
        public static Perf02TabClick MeasureClick(string which, string tab, int clickFrame, Perf02Frame frame, IList<Perf02Frame> next,
            IList<Perf02PhaseRow> rows, IList<Perf02ArtRow> arts)
        {
            rows = rows ?? new List<Perf02PhaseRow>();
            arts = arts ?? new List<Perf02ArtRow>();
            var c = new Perf02TabClick { Which = which, Tab = tab, UnityFrame = clickFrame, Frame = frame };
            if (next != null && next.Count > 0) { c.NextFrames = next.Count; c.NextMaxMs = next.Max(f => f.Ms); }
            c.GcCollections = rows.Where(x => x.Plugin == "ByzantineUnits" && x.Stage == "gc" && x.Frame == clickFrame + 1).Sum(x => x.Gen2);
            string detail = which == "stock" ? "tab=stock" : "tab=byzantine";
            bool Ours(Perf02PhaseRow x) => x.Plugin == "ByzantineUnits" && x.Frame == clickFrame && (string.IsNullOrEmpty(x.Rest) || x.Rest.Contains(detail));
            var click = rows.FirstOrDefault(x => x.Stage == "tab-click" && Ours(x));
            if (click != null) { c.TabClickMs = click.ElapsedMs; c.TabClickAlloc = click.AllocBytes; c.TabClickDetail = click.Rest; }
            var native = rows.FirstOrDefault(x => x.Stage == "tab-native" && Ours(x));
            if (native != null) { c.TabNativeMs = native.ElapsedMs; c.TabNativeAlloc = native.AllocBytes; }
            foreach (var x in rows)
            {
                // Other work rows of the click frame (the tab rows are reported in their own fields above).
                bool workRow = (x.Plugin == "ByzantineUnits" || x.Plugin == "ByzantinePreview") && Array.IndexOf(WorkStages, x.Stage) >= 0 && x.ElapsedMs >= WorkMs
                    && x.WorkFrame == clickFrame && x.Stage != "tab-click" && x.Stage != "tab-native";
                bool allocRow = x.Plugin == "ByzantineUnits" && x.Stage == "alloc-frame" && x.Frame == clickFrame + 1;
                if (workRow) c.OurRows.Add(string.Format(CultureInfo.InvariantCulture, "{0}:{1} {2:0.0}", x.Plugin.Replace("Byzantine", ""), x.Stage, x.ElapsedMs));
                if (allocRow) c.OurRows.Add(string.Format(CultureInfo.InvariantCulture, "{0}:alloc-frame {1} MiB", x.Plugin.Replace("Byzantine", ""), x.AllocBytes >= 0 ? x.AllocBytes >> 20 : 0));
            }
            if (frame != null && !double.IsNaN(frame.UtcS))
            {
                double start = frame.UtcS - frame.Ms / 1000.0;
                c.OurRows.AddRange(arts.Where(a => start <= a.UtcS && a.UtcS <= frame.UtcS).Select(a => a.Name).Distinct().OrderBy(n => n, StringComparer.Ordinal));
            }
            return c;
        }

        /// <summary>
        /// Amendment b5b5a5c5 of (3): a placement-phase frame over the backstop outside the Byzantine windows (a stock window
        /// or between windows) FAILs when it holds any of our rows: work rows of its interval, ByzantineUnits alloc-frame
        /// rows (written at frame F for growth during F-1, like the GC row) and Byzantine* art-phase rows whose utc lies in
        /// [frame_utc - frame length, frame_utc]; without any it is reported, not counted. Lead amendment 2026-12-03: with
        /// our rows it counts only when frame time minus our rows' summed elapsed_ms is under the backstop, or our rows are
        /// at least half of the frame (an art row without elapsed_ms keeps it counted); otherwise reported with both numbers.
        /// </summary>
        private static void OutsideBackstop(Perf02GcResult r, IList<Perf02Frame> frames, IList<Perf02Window> windows, List<Perf02Window> byz,
            IList<Perf02PhaseRow> rows, IList<Perf02ArtRow> arts, Dictionary<int, List<Perf02PhaseRow>> work, double backstopMs)
        {
            if (windows.Count == 0) return;
            double first = windows.Min(w => w.StartS), last = windows.Max(w => w.StartS + w.WindowS);
            var byzIds = new HashSet<int>(byz.Select(w => w.Index));
            var alloc = new Dictionary<int, List<Perf02PhaseRow>>();
            foreach (var x in rows.Where(x => x.Plugin == "ByzantineUnits" && x.Stage == "alloc-frame"))
            {
                if (!alloc.TryGetValue(x.Frame - 1, out var l)) alloc[x.Frame - 1] = l = new List<Perf02PhaseRow>();
                l.Add(x);
            }
            foreach (var f in frames)
            {
                double ms = f.Ms;
                if (ms <= backstopMs || byzIds.Contains(f.Window) || double.IsNaN(f.UtcS) || f.UtcS < first || f.UtcS > last) continue;
                int interval = f.RecordUnityFrame - 1;
                var names = new List<string>();
                if (work.TryGetValue(interval, out var wl)) names.AddRange(wl.Select(o => string.Format(CultureInfo.InvariantCulture, "{0}:{1} {2:0.0}", o.Plugin.Replace("Byzantine", ""), o.Stage, o.ElapsedMs)));
                if (alloc.TryGetValue(interval, out var al)) names.AddRange(al.Select(o => string.Format(CultureInfo.InvariantCulture, "{0}:alloc-frame {1} MiB", o.Plugin.Replace("Byzantine", ""), o.AllocBytes >= 0 ? o.AllocBytes >> 20 : 0)));
                double start = f.UtcS - ms / 1000.0;
                var inside = arts.Where(a => start <= a.UtcS && a.UtcS <= f.UtcS).ToList();
                names.AddRange(inside.Select(a => a.Name).Distinct().OrderBy(n => n, StringComparer.Ordinal));
                var w = windows.FirstOrDefault(x => x.Index == f.Window);
                string where = w != null ? $"window {f.Window} ({w.Label}, {(w.Stock ? "stock" : "placement error")})" : "between windows";
                if (names.Count == 0)
                {
                    r.Reported.Add(string.Format(CultureInfo.InvariantCulture, "frame {0} {1} {2:0.0} ms: reported, not counted (none of our rows)", interval, where, ms));
                    continue;
                }
                double oursMs = OurMs(wl, inside, start, f.UtcS, out int untimed);
                double without = ms - oursMs;
                bool pushes = without < backstopMs, half = oursMs >= ms / 2;
                string numbers = string.Format(CultureInfo.InvariantCulture, "our rows {0:0.0} ms, {1:0.0} ms without them", oursMs, without)
                    + (untimed > 0 ? $", {untimed} art row(s) without elapsed_ms" : "");
                if (pushes || half || untimed > 0)
                {
                    string why = untimed > 0 ? "our rows' time is not fully known" : pushes ? $"our rows push it over {backstopMs:0} ms" : "our rows are at least half of the frame";
                    r.Verdicts.Add(new Perf02FrameVerdict { Window = f.Window, Label = where, UnityFrame = interval, Ms = ms, Outcome = Perf02Outcome.Fail, Rule = "(3)", OurMs = oursMs,
                        OutsideByzantineWindows = true, Detail = $"over {backstopMs:0} ms with our rows: " + string.Join(", ", names) + $" ({numbers}; {why})" });
                }
                else r.Reported.Add(string.Format(CultureInfo.InvariantCulture, "frame {0} {1} {2:0.0} ms: reported, not counted ({3}: still over {4:0} ms without them, and under half of the frame): {5}",
                    interval, where, ms, numbers, backstopMs, string.Join(", ", names)));
            }
        }

        private static double Median(List<double> v)
        {
            var s = v.OrderBy(x => x).ToList();
            int n = s.Count;
            return n % 2 == 1 ? s[n / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
        }
    }
}
