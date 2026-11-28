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
//       rows is reported, not counted.
//   The placement call (call_ms) and the stock-baseline rules stay in ScenarioS1.Perf02.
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
        public int Frame, PaintFrame = -1;
        public double ElapsedMs;
        public int Gen2;
        public long HeapBytes = -1, AllocBytes = -1;
        /// <summary>The Unity frame the work belongs to: its frame field, the paint frame for hook-covered.</summary>
        public int WorkFrame => Stage == "hook-covered" && PaintFrame >= 0 ? PaintFrame : Frame;
    }

    /// <summary>A Byzantine* "event=art-phase" row: a Unity-thread art operation (no frame field; its utc is the start).</summary>
    internal sealed class Perf02ArtRow
    {
        public string Plugin, Stage;
        public double UtcS;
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

    internal sealed class Perf02FrameVerdict
    {
        public int Window, UnityFrame;
        public string Label, Rule, Detail;
        public double Ms, AfterCostMs = -1;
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
        public static readonly string[] WorkStages = { "driver-panel", "driver-refresh", "driver-late", "driver-menu", "hook-covered", "place-call", "place-native", "tab-click", "tab-native" };
        private static readonly Regex Row = new Regex(@"BZSTAT schema=1 kind=counter plugin=(\S+) utc=(\S+) event=frame-phase stage=(\S+) frame=(\d+) elapsed_ms=(\S+)(.*)", RegexOptions.CultureInvariant);
        private static readonly Regex Gen2 = new Regex(@"\bgen2=\+(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Heap = new Regex(@"\bheap_bytes=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Paint = new Regex(@"\bpaint_frame=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Alloc = new Regex(@"\balloc_bytes=(\d+)", RegexOptions.CultureInvariant);
        private static readonly Regex Art = new Regex(@"plugin=(Byzantine\S+) .*?utc=(\S+) .*?event=art-phase stage=(\S+)", RegexOptions.CultureInvariant);

        /// <summary>One Byzantine* art-phase row, or null.</summary>
        public static Perf02ArtRow ParseArt(string text)
        {
            if (string.IsNullOrEmpty(text) || text.IndexOf("event=art-phase", StringComparison.Ordinal) < 0) return null;
            Match m = Art.Match(text);
            if (!m.Success) return null;
            double utc = UtcSeconds(m.Groups[2].Value);
            return double.IsNaN(utc) ? null : new Perf02ArtRow { Plugin = m.Groups[1].Value, Stage = m.Groups[3].Value, UtcS = utc };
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
                if (ours.Count == 0) gcOnly.Add(g.Rec.Ms);
                r.LongGcFrames.Add(string.Format(CultureInfo.InvariantCulture, "frame {0} window {1} {2:0.0} ms heap {3} MiB, our rows: {4}", g.Row.Frame - 1, g.Win, g.Rec.Ms,
                    g.Row.HeapBytes >= 0 ? (g.Row.HeapBytes >> 20).ToString(CultureInfo.InvariantCulture) : "-",
                    ours.Count == 0 ? "none (GC-only)" : string.Join(", ", ours.Select(o => string.Format(CultureInfo.InvariantCulture, "{0}:{1} {2:0.0}", o.Plugin.Replace("Byzantine", ""), o.Stage, o.ElapsedMs)))));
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
                    if (ms > backstopMs) { v.Outcome = Perf02Outcome.Fail; v.Rule = "(3)"; v.Detail = $"over {backstopMs:0} ms"; }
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
        /// [frame_utc - frame length, frame_utc]; without any it is reported, not counted.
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
                names.AddRange(arts.Where(a => start <= a.UtcS && a.UtcS <= f.UtcS).Select(a => a.Name).Distinct().OrderBy(n => n, StringComparer.Ordinal));
                var w = windows.FirstOrDefault(x => x.Index == f.Window);
                string where = w != null ? $"window {f.Window} ({w.Label}, {(w.Stock ? "stock" : "placement error")})" : "between windows";
                if (names.Count > 0)
                    r.Verdicts.Add(new Perf02FrameVerdict { Window = f.Window, Label = where, UnityFrame = interval, Ms = ms, Outcome = Perf02Outcome.Fail, Rule = "(3)",
                        OutsideByzantineWindows = true, Detail = $"over {backstopMs:0} ms with our rows: " + string.Join(", ", names) });
                else r.Reported.Add(string.Format(CultureInfo.InvariantCulture, "frame {0} {1} {2:0.0} ms: reported, not counted (none of our rows)", interval, where, ms));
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
