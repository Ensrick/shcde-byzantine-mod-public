// tools/selftest/GuardTests/Perf02GcTests.cs
//
// PURPOSE: Offline proof of the accepted PERF-02 frame rule with GC attribution (runtime/selftest/src/Perf02GcAcceptance.cs)
//          against the reference implementation's own outputs (runtime/units/recipes/0.1.77.6-perf02e/
//          gc-acceptance-153351.txt and gc-acceptance-163333.txt). The fixtures in GuardTests/fixtures hold the inputs of
//          those two S1 runs (every long frame and placement row of result.jsonl, and the frame-phase rows of
//          LogOutput.log the rule reads, extracted by a read-only script); synthetic cases cover each rule branch.
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;

namespace ByzantineSelfTest.GuardTests
{
    internal static class Perf02GcTests
    {
        private static int _passed, _failed;

        internal static (int Passed, int Failed) Run()
        {
            Parsing();
            Run153351();
            Run163333();
            Run172740();
            Run165549();
            Run155841();
            Branches();
            TabClicks();
            EngineRows();
            Console.WriteLine($"Perf02GcTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} PERF02-GC {name}{(detail.Length > 0 ? ": " + detail : "")}");
        }

        private static string Fixture(string name)
        {
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null; dir = dir.Parent)
            {
                string p = Path.Combine(dir.FullName, "tools", "selftest", "GuardTests", "fixtures", name);
                if (File.Exists(p)) return p;
            }
            return null;
        }

        private static double Num(object o) => o is double d ? d : Convert.ToDouble(o, CultureInfo.InvariantCulture);

        private static (List<Perf02Frame> Frames, List<Perf02Window> Windows, List<Perf02PhaseRow> Rows, int UnitsRows, List<Perf02ArtRow> Arts) Load(string name)
        {
            string path = Fixture(name);
            T("fixture " + name + " found", path != null);
            if (path == null) return (new List<Perf02Frame>(), new List<Perf02Window>(), new List<Perf02PhaseRow>(), 0, new List<Perf02ArtRow>());
            var root = (Dictionary<string, object>)S2Json.Parse(File.ReadAllText(path));
            var frames = ((List<object>)root["frames"]).Cast<Dictionary<string, object>>().Select(f => new Perf02Frame
            {
                Frame = (int)Num(f["frame"]), IntervalFrame = (int)Num(f["driver_interval"]), Window = (int)Num(f["window"]), DtMs = Num(f["dt_ms"]), SwMs = Num(f["sw_ms"]),
                UtcS = Perf02Gc.UtcSeconds((string)f["frame_utc"]),
            }).ToList();
            var windows = ((List<object>)root["placements"]).Cast<Dictionary<string, object>>().Select(w => new Perf02Window
            {
                Index = (int)Num(w["i"]), Label = (string)w["label"], Group = (string)w["group"], StartS = Perf02Gc.UtcSeconds((string)w["start_utc"]),
                WindowS = Num(w["window_s"]), Error = (string)w["error"] != "-",
            }).ToList();
            var rows = ((List<object>)root["phase_rows"]).Cast<string>().Select(Perf02Gc.Parse).ToList();
            T("fixture " + name + ": every kept frame-phase row parses", rows.All(r => r != null), $"{rows.Count(r => r == null)} unparsed");
            var arts = ((List<object>)root["art_rows"]).Cast<string>().Select(Perf02Gc.ParseArt).ToList();
            T("fixture " + name + ": every kept art row parses", arts.All(a => a != null));
            return (frames, windows, rows.Where(r => r != null).ToList(), (int)Num(root["units_frame_phase_rows"]), arts.Where(a => a != null).ToList());
        }

        private static void Parsing()
        {
            var gc = Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:35:46.1234567Z event=frame-phase stage=gc frame=7372 elapsed_ms=0 gen0=+1 gen1=+1 gen2=+1 heap_bytes=1067450368");
            T("gc row: plugin, stage, frame, gen2, heap", gc != null && gc.Plugin == "ByzantineUnits" && gc.Stage == "gc" && gc.Frame == 7372 && gc.Gen2 == 1 && gc.HeapBytes == 1067450368);
            var hook = Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:35:46.1Z event=frame-phase stage=hook-covered frame=7372 elapsed_ms=99.1 paint_frame=7371 paints=26");
            T("hook-covered work belongs to its paint frame", hook != null && hook.WorkFrame == 7371 && hook.ElapsedMs == 99.1);
            T("collector-mode is its own stage (never a gc row)", Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:00:00Z event=frame-phase stage=collector-mode frame=1 elapsed_ms=0 mode=Enabled incremental=true slice_ns=3000000 heap_bytes=1").Stage == "collector-mode");
            T("not a frame-phase row: null", Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:00:00Z event=alloc-frame frame=1 elapsed_ms=0") == null && Perf02Gc.Parse(null) == null);
            T("utc with seven fraction digits and with none", Math.Abs(Perf02Gc.UtcSeconds("2026-11-27T22:35:46.1234567Z") - Perf02Gc.UtcSeconds("2026-11-27T22:35:46Z") - 0.1234567) < 1e-6);
            var art = Perf02Gc.ParseArt("[Info   :Byzantine units] BZSTAT schema=1 kind=counter plugin=ByzantineUnits ver=0.1.77.5+cafbb68e tick=1882 utc=2026-11-27T22:35:07.9381234Z event=art-phase stage=first-use-step unit=Vanguard elapsed_ms=12.3");
            T("art row: plugin, stage and utc from a full log line", art != null && art.Name == "Units:first-use-step" && Math.Abs(art.UtcS - Perf02Gc.UtcSeconds("2026-11-27T22:35:07.9381234Z")) < 1e-9);
            T("art row: a non-Byzantine plugin or another event is not an art row", Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=Other utc=2026-11-27T22:00:00Z event=art-phase stage=x") == null
                && Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:00:00Z event=frame-phase stage=gc frame=1 elapsed_ms=0") == null);
            var alloc = Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T22:34:37.5444274Z event=frame-phase stage=alloc-frame frame=7 elapsed_ms=0 alloc_bytes=13844480");
            T("alloc-frame row: alloc_bytes", alloc != null && alloc.Stage == "alloc-frame" && alloc.AllocBytes == 13844480);
            var f = new Perf02Frame { Frame = 10, UnityFrame = 12 };
            T("a record matches GC rows by Time.frameCount when recorded, else by the harness frame", f.RecordUnityFrame == 12 && new Perf02Frame { Frame = 10 }.RecordUnityFrame == 10);
        }

        private static void Run153351()
        {
            var (frames, windows, rows, unitsRows, arts) = Load("perf02-gc-153351.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150, arts);
            T("153351: evidence present without a collector-mode row (Units 0.1.77.4)", r.EvidencePresent && r.Evidence.StartsWith("no collector-mode row") && unitsRows == 655, r.Evidence);
            T("153351: 29 collections from 29 gc rows in the placement phase, 3 in frames over 50 ms", r.CollectionsInPhase == 29 && r.GcRowsInPhase == 29 && r.LongGcRows == 3,
                $"{r.CollectionsInPhase}/{r.GcRowsInPhase}/{r.LongGcRows}");
            T("153351: run GC cost not measurable (no GC-only frame)", r.CostMs < 0 && r.CostText.Contains("not measurable"), r.CostText);
            T("153351 (amended 2b): 3 blocking collections in 23.5 s = 0.128/s vs stock 0, floored 0.055/s, ratio 2.31, FAIL", r.ByzCollections == 3 && r.StockCollections == 0 && Math.Abs(r.ByzRate - 0.128) < 0.0005
                && Math.Abs(r.StockRateFloored - 0.055) < 0.0006 && Math.Abs(r.Ratio - 2.31) < 0.005 && !r.RateOk && r.ByzHeld == 3 && r.StockHeld == 0 && r.ByzWindows == 39 && r.StockWindows == 30, r.RateText);
            T("153351: the all-collection rates (the 4718166d rule) stay reported: 26 vs 3", r.AllByzCollections == 26 && r.AllStockCollections == 3 && r.AllRateText.Contains("26 = 1.108/s, stock 3 = 0.166/s"), r.AllRateText);
            var v50 = r.Verdicts.FirstOrDefault(v => v.Window == 50);
            var v67 = r.Verdicts.FirstOrDefault(v => v.Window == 67);
            T("153351: #50 Cataphract 132.6 ms INCOMPLETE (2a), cost not measurable", v50 != null && v50.Label == "Cataphract" && Math.Abs(v50.Ms - 132.6) < 0.05 && v50.Outcome == Perf02Outcome.Incomplete && v50.Rule == "(2a)", v50?.ToString() ?? "missing");
            T("153351: #67 Hoplite 111.4 ms FAIL (1), no collection", v67 != null && v67.Label == "Hoplite" && Math.Abs(v67.Ms - 111.4) < 0.05 && v67.Outcome == Perf02Outcome.Fail && v67.Rule == "(1)", v67?.ToString() ?? "missing");
            T("153351: exactly those two frames judged, outcome FAIL", r.Verdicts.Count == 2 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
            T("153351 (amendment b5b5a5c5): no placement-phase frame outside the Byzantine windows is over 150 ms", r.Verdicts.All(v => !v.OutsideByzantineWindows) && r.Reported.Count == 0, string.Join("; ", r.Reported));
        }

        private static void Run163333()
        {
            var (frames, windows, rows, unitsRows, arts) = Load("perf02-gc-163333.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150, arts);
            T("163333: evidence present (709 ByzantineUnits frame-phase rows)", r.EvidencePresent && unitsRows == 709, r.Evidence);
            T("163333: 26 collections from 25 gc rows in the placement phase, 6 in frames over 50 ms", r.CollectionsInPhase == 26 && r.GcRowsInPhase == 25 && r.LongGcRows == 6,
                $"{r.CollectionsInPhase}/{r.GcRowsInPhase}/{r.LongGcRows}");
            T("163333: run GC cost 89.2 ms from one GC-only frame (8309, window 49)", Math.Abs(r.CostMs - 89.2) < 0.05 && r.CostFrames == 1
                && r.LongGcFrames.Any(l => l.StartsWith("frame 8309 window 49 89.2 ms") && l.EndsWith("none (GC-only)")), r.CostText);
            T("163333: frame 5641 (between windows) is a long GC frame with Units driver-refresh, not judged", r.LongGcFrames.Any(l => l.StartsWith("frame 5641 window -1 178.8 ms") && l.Contains("Units:driver-refresh 30.4")),
                string.Join(" | ", r.LongGcFrames));
            T("163333 (amended 2b): 5 blocking collections = 0.213/s vs floored 0.055/s, ratio 3.85, FAIL", r.ByzCollections == 5 && r.StockCollections == 0 && Math.Abs(r.ByzRate - 0.213) < 0.0005
                && Math.Abs(r.StockRateFloored - 0.055) < 0.0006 && Math.Abs(r.Ratio - 3.85) < 0.005 && !r.RateOk && r.ByzHeld == 5 && r.StockHeld == 0 && r.AllByzCollections == 20 && r.AllStockCollections == 3, r.RateText);
            var v42 = r.Verdicts.FirstOrDefault(v => v.Window == 42 && !v.OutsideByzantineWindows);
            T("163333: #42 Sentinel 146.1 ms -> 56.9 ms after the cost passes (2a) and (3) but FAILs (2b) at 3.85x", v42 != null && v42.Label == "Sentinel" && Math.Abs(v42.Ms - 146.1) < 0.05
                && Math.Abs(v42.AfterCostMs - 56.9) < 0.05 && v42.Outcome == Perf02Outcome.Fail && v42.Rule == "(2b)" && v42.Detail.EndsWith("window GC rate 3.85x stock"), v42?.ToString() ?? "missing");
            var v5641 = r.Verdicts.FirstOrDefault(v => v.OutsideByzantineWindows);
            T("163333 (amendment b5b5a5c5): frame 5641 between windows, 178.8 ms, FAIL (3) with our rows named as in the dry run",
                v5641 != null && v5641.UnityFrame == 5641 && v5641.Label == "between windows" && Math.Abs(v5641.Ms - 178.8) < 0.05 && v5641.Outcome == Perf02Outcome.Fail && v5641.Rule == "(3)"
                && v5641.Detail.Contains("our rows: Preview:driver-menu 4.5, Units:driver-refresh 30.4, TeamHeraldry:capture, Units:capture, Units:context, Units:first-use-step"), v5641?.ToString() ?? "missing");   // the dry run prints the first six
            T("163333 (amended (3)): frame 5641 stays counted, our rows push it over 150 ms", v5641 != null && v5641.Detail.EndsWith("ms without them; our rows push it over 150 ms)")
                && v5641.Detail.Contains("(our rows 34.9 ms, 143.9 ms without them") && Math.Abs(v5641.OurMs - 34.9) < 0.05, v5641?.Detail ?? "missing");   // driver-menu 4.5 + driver-refresh 30.4
            T("163333: #42 and frame 5641 judged, outcome FAIL", r.Verdicts.Count == 2 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
            T("163333: the reference's (2b) line is reproduced", r.RateText == "(2b) Byzantine windows 5 blocking collections in 23.5 s = 0.213/s (5/39 windows); stock 0 in 18.1 s = 0.000/s, floored 0.055/s (0/30 windows): ratio 3.85, limit 2 -> FAIL", r.RateText);
        }

        /// <summary>run-20261127-172740 (Units 0.1.77.6 with the collector-mode row): the vector of the amended (2b).</summary>
        private static void Run172740()
        {
            var (frames, windows, rows, unitsRows, arts) = Load("perf02-gc-172740.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150, arts);
            T("172740: collector-mode evidence (incremental GC)", r.Evidence == "collector-mode mode=Enabled incremental=true slice_ns=3000000 heap_bytes=307085312" && unitsRows == 732, r.Evidence);
            T("172740: 17 collections from 17 gc rows in the placement phase, 3 in frames over 50 ms", r.CollectionsInPhase == 17 && r.GcRowsInPhase == 17 && r.LongGcRows == 3, $"{r.CollectionsInPhase}/{r.GcRowsInPhase}/{r.LongGcRows}");
            T("172740: run GC cost 52.5 ms from one GC-only frame (10032, window 60)", Math.Abs(r.CostMs - 52.5) < 0.05 && r.CostFrames == 1
                && r.LongGcFrames.Any(l => l.StartsWith("frame 10032 window 60 52.5 ms") && l.EndsWith("none (GC-only)")), r.CostText);
            T("172740: the reference's amended (2b) line: 2 blocking in 23.5 s = 0.085/s vs floored 0.055/s, 1.54x PASS",
                r.RateText == "(2b) Byzantine windows 2 blocking collections in 23.5 s = 0.085/s (2/39 windows); stock 0 in 18.1 s = 0.000/s, floored 0.055/s (0/30 windows): ratio 1.54, limit 2 -> PASS" && r.RateOk, r.RateText);
            var v49 = r.Verdicts.FirstOrDefault(v => v.Window == 49 && !v.OutsideByzantineWindows);
            T("172740: #49 Cataphract 108.7 ms FAIL (1), no collection", v49 != null && v49.Label == "Cataphract" && Math.Abs(v49.Ms - 108.7) < 0.05 && v49.Outcome == Perf02Outcome.Fail && v49.Rule == "(1)", v49?.ToString() ?? "missing");
            // Lead amendment 2026-12-03: frame 5627 (the first Byzantine tab click, 243.1 ms) held 8.9 ms of our rows: reported now.
            T("172740 (amended (3)): frame 5627 between windows 243.1 ms is reported, not counted: our rows 8.9 ms, 234.2 ms without them",
                !r.Verdicts.Any(v => v.OutsideByzantineWindows) && r.Reported.Any(l => l == "frame 5627 between windows 243.1 ms: reported, not counted (our rows 8.9 ms, 234.2 ms without them: still over 150 ms without them, and under half of the frame): Preview:driver-menu 4.5, Preview:hook-covered 4.4"),
                string.Join(" | ", r.Reported));
            T("172740: only #49 judged now, outcome still FAIL (1)", r.Verdicts.Count == 1 && r.Verdicts[0].Window == 49 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
        }

        // Units 0.1.77.8 / Preview 0.1.18.8 rows (0.1.25): engine-wait/engine-hold by lock_frame, hook-slow by frame; both are our work
        // for (3) and attribution; only hook-slow disqualifies a GC-only frame (lead and startup-perf, 2026-12-03).
        private static void EngineRows()
        {
            Perf02PhaseRow Row(string plugin, string stage, int frame, double ms, string rest, double utc = 0) =>
                Perf02Gc.Parse($"BZSTAT schema=1 kind=counter plugin={plugin} utc={DateTimeOffset.FromUnixTimeMilliseconds((long)(utc * 1000)).UtcDateTime:yyyy-MM-ddTHH:mm:ss.fffffffZ} event=frame-phase stage={stage} frame={frame} elapsed_ms={ms.ToString(CultureInfo.InvariantCulture)} {rest}");
            var hold = Row("ByzantineUnits", "engine-hold", 101, 30.5, "enters=4 lock_frame=100 max_wait_ms=0.4 max_hold_ms=21.25");
            T("engine rows: parsed with lock_frame, enters and the largest single wait/hold; the work frame is lock_frame",
                hold != null && hold.EngineLock && hold.LockFrame == 100 && hold.WorkFrame == 100 && hold.Frame == 101 && hold.Enters == 4 && hold.MaxWaitMs == 0.4 && hold.MaxHoldMs == 21.25 && hold.ElapsedMs == 30.5);
            var slow = Row("ByzantineUnits", "hook-slow", 205, 61.2, "select_ms=50.1 ready_ms=- draw_ms=8 standing_ms=- rest_ms=3.1 variant=byzantine:hoplite");
            T("engine rows: hook-slow is keyed by frame= (written inside the paint)", slow != null && !slow.EngineLock && slow.WorkFrame == 205 && Array.IndexOf(Perf02Gc.WorkStages, "hook-slow") >= 0);
            T("engine rows: an engine row without lock_frame falls back to frame=", Row("ByzantinePreview", "engine-wait", 90, 5, "enters=1").WorkFrame == 90);

            // GC-only: a GC frame holding only engine-lock rows stays GC-only (the pause inflates the lock); hook-slow disqualifies it.
            var windows = new List<Perf02Window>
            {
                new Perf02Window { Index = 0, Label = "Archer", Group = "stock", StartS = 0, WindowS = 10 },
                new Perf02Window { Index = 1, Label = "Sentinel", Group = "units", StartS = 10, WindowS = 10 },
            };
            var frames = new List<Perf02Frame> { new Perf02Frame { Frame = 101, Window = 0, DtMs = 60, SwMs = 60 }, new Perf02Frame { Frame = 201, Window = 1, DtMs = 140, SwMs = 140 } };
            var engineOnly = new List<Perf02PhaseRow> { Gc(101, 1), Row("ByzantineUnits", "engine-wait", 101, 12, "enters=2 lock_frame=100 max_wait_ms=11 max_hold_ms=0.2"),
                Row("ByzantinePreview", "engine-hold", 101, 4, "enters=1 lock_frame=100 max_wait_ms=0 max_hold_ms=4"), Gc(201, 11), Work(200, 30) };
            var a = Perf02Gc.Evaluate(frames, windows, engineOnly, 100, 150);
            T("engine rows: a GC frame with engine-wait/engine-hold rows only is still GC-only: cost 60 ms from it, named", a.CostMs == 60 && a.CostFrames == 1
                && a.LongGcFrames.Any(l => l.StartsWith("frame 100 window 0 60.0 ms") && l.EndsWith("our rows: Units:engine-wait 12.0, Preview:engine-hold 4.0 (GC-only: engine-lock rows only)")), string.Join(" | ", a.LongGcFrames));
            var withSlow = new List<Perf02PhaseRow>(engineOnly) { Row("ByzantineUnits", "hook-slow", 100, 52, "select_ms=50 ready_ms=- draw_ms=- standing_ms=- rest_ms=2 variant=x") };
            var b = Perf02Gc.Evaluate(frames, windows, withSlow, 100, 150);
            T("engine rows: hook-slow in that frame makes it ours (not GC-only): no cost frame, the GC frame (2a) INCOMPLETE", b.CostMs < 0 && b.CostFrames == 0
                && b.Verdicts.Any(v => v.Rule == "(2a)" && v.Outcome == Perf02Outcome.Incomplete), b.CostText);

            // (3) beyond the windows: an engine-hold written at frame 401 for lock frame 400 attributes to 400 only.
            var w3 = new List<Perf02Window>
            {
                new Perf02Window { Index = 0, Label = "Archer", Group = "stock", StartS = 0, WindowS = 10 },
                new Perf02Window { Index = 1, Label = "Sentinel", Group = "units", StartS = 30, WindowS = 10 },
            };
            var f3 = new List<Perf02Frame>
            {
                new Perf02Frame { Frame = 401, Window = -1, DtMs = 240, SwMs = 245, UtcS = 20.5 },   // between windows: measured frame 400
                new Perf02Frame { Frame = 402, Window = -1, DtMs = 200, SwMs = 200, UtcS = 20.8 },   // measured frame 401: no row of ours
            };
            var r3 = Perf02Gc.Evaluate(f3, w3, new List<Perf02PhaseRow> { Gc(5, 0.5), Row("ByzantineUnits", "engine-hold", 401, 230, "enters=1 lock_frame=400 max_wait_ms=0.1 max_hold_ms=230", 20.3) }, 100, 150);
            var v400 = r3.Verdicts.FirstOrDefault(v => v.UnityFrame == 400);
            T("engine rows: an engine-hold names frame 400 by lock_frame (it holds our rows) but is not our time (amended (3)): reported",
                v400 == null && r3.Reported.Any(l => l.StartsWith("frame 400 between windows 245.0 ms: reported, not counted (our rows 0.0 ms, 245.0 ms without them") && l.EndsWith("): Units:engine-hold 230.0")),
                string.Join(" | ", r3.Reported));
            T("engine rows: the row's write frame (401) is not attributed: that frame is only reported", !r3.Verdicts.Any(v => v.UnityFrame == 401) && r3.Reported.Any(l => l.Contains("401")), string.Join(" | ", r3.Reported));

            // The A/B MEASURE: totals and maxima of wait vs hold, per Byzantine window, hook-slow rows.
            var rows = new List<Perf02PhaseRow>
            {
                Row("ByzantineUnits", "engine-wait", 11, 240, "enters=3 lock_frame=10 max_wait_ms=238.5 max_hold_ms=0.3", 12),
                Row("ByzantineUnits", "engine-hold", 11, 2.5, "enters=3 lock_frame=10 max_wait_ms=238.5 max_hold_ms=1.2", 12),
                Row("ByzantinePreview", "engine-wait", 21, 9, "enters=1 lock_frame=20 max_wait_ms=9 max_hold_ms=0.1", 15),
                Row("ByzantineUnits", "engine-hold", 31, 6, "enters=1 lock_frame=30 max_wait_ms=0 max_hold_ms=6", 3),   // stock window: totals only
                slow,
            };
            var s = Perf02Gc.EngineSummary(rows, windows);
            T("engine summary: wait 249.0 ms in 2 frames (max 240 at frame 10, single 238.5) vs hold 8.5 ms in 2 frames",
                s.Present && s.Wait.Rows == 2 && s.Wait.TotalMs == 249 && s.Wait.MaxMs == 240 && s.Wait.MaxFrame == 10 && s.Wait.MaxSingleMs == 238.5 && s.Hold.Rows == 2 && s.Hold.TotalMs == 8.5 && s.Hold.MaxSingleMs == 6, s.Text());
            T("engine summary: per Byzantine window maxima (stock windows excluded), every hook-slow row",
                s.Windows.Count == 1 && s.Windows[0].Index == 1 && s.Windows[0].MaxWaitMs == 240 && s.Windows[0].MaxHoldMs == 2.5 && s.Windows[0].WaitMs == 249 && s.HookSlow.Count == 1 && s.HookSlow[0].StartsWith("frame 205 61.2 ms select_ms=50.1"), s.Text());
            T("engine summary: the MEASURE text gives both stages, the wait share, windows and hook-slow count",
                s.Text().StartsWith("engine-wait: 249.0 ms in 2 frames, max 240.0 ms (frame 10, Units), largest single wait 238.5 ms [Preview 9.0 ms in 1 frames (max 9.0); Units 240.0 ms in 1 frames (max 240.0)] | engine-hold: 8.5 ms in 2 frames")
                && s.Text().Contains("; wait 97% of wait+hold; Byzantine windows with engine-lock rows: 1 (largest: #1 Sentinel wait max 240.0 hold max 2.5); hook-slow rows: 1"), s.Text());
            var none = Perf02Gc.EngineSummary(new List<Perf02PhaseRow> { Gc(5, 1), Work(4, 3) }, windows);
            T("engine summary: runs before Units 0.1.77.8 say the rows are absent", !none.Present && none.Text().StartsWith("engine-lock rows absent"), none.Text());
        }

        // The S1 tab-click baseline (0.1.23, measurement only): Perf02Gc.MeasureClick on the reference frame and on each field.
        private static void TabClicks()
        {
            var (frames, _, rows, _, arts) = Load("perf02-gc-172740.json");
            var rec = frames.FirstOrDefault(f => f.RecordUnityFrame == 5628);
            var next = frames.Where(f => f.RecordUnityFrame > 5628 && f.RecordUnityFrame <= 5638).ToList();
            var c = Perf02Gc.MeasureClick("byzantine-first", "Place Byzantine Troops", 5627, rec, next, rows, arts);
            T("tab-click 172740: first Byzantine click frame 5627 is 243.1 ms with a GC, before Units 0.1.77.7 no tab rows (reported absent, not failed)",
                c.Frame != null && Math.Abs(c.Frame.Ms - 243.1) < 0.05 && c.GcCollections == 1 && !c.TabRowsPresent && c.OurShareMs < 0, c.Describe());
            T("tab-click 172740: our rows of the frame are the reference's 8.9 ms (Preview driver-menu 4.5, hook-covered 4.4 by paint_frame)",
                string.Join(", ", c.OurRows) == "Preview:driver-menu 4.5, Preview:hook-covered 4.4", string.Join(", ", c.OurRows));
            T("tab-click 172740: description names the absent row without failing", c.Describe().Contains("no tab-click row (handler under 2 ms, or Units older than 0.1.77.7)")
                && c.Describe().StartsWith("byzantine-first (Place Byzantine Troops) frame 5627: 243.1 ms"), c.Describe());

            Perf02PhaseRow Tab(string stage, int frame, double ms, string tab, long alloc) =>
                Perf02Gc.Parse($"BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-11-27T23:00:00.0000000Z event=frame-phase stage={stage} frame={frame} elapsed_ms={ms.ToString(CultureInfo.InvariantCulture)} {tab} alloc_bytes={alloc}");
            var f100 = new Perf02Frame { Frame = 101, UnityFrame = 101, DtMs = 180, SwMs = 182.5, ScriptMs = 150, UtcS = 1000.2 };
            var synth = new List<Perf02PhaseRow>
            {
                Tab("tab-click", 100, 30.0, "tab=byzantine", 4096), Tab("tab-native", 100, 21.5, "tab=byzantine", 1024),
                Tab("tab-click", 100, 3.0, "tab=stock", 0), Tab("tab-click", 99, 50.0, "tab=byzantine", 0),
                Gc(101, 1000.2, 2), Gc(100, 1000.0, 5),
                Work(100, 4.0, "driver-menu"), Work(100, 1.0, "driver-late"), Work(101, 9.0),
                new Perf02PhaseRow { Plugin = "ByzantineUnits", Stage = "alloc-frame", Frame = 101, AllocBytes = 3L << 20 },
            };
            var sArts = new List<Perf02ArtRow> { new Perf02ArtRow { Plugin = "ByzantineHeraldry", Stage = "upload", UtcS = 1000.1 }, new Perf02ArtRow { Plugin = "ByzantineHeraldry", Stage = "late", UtcS = 1000.3 } };
            var b = Perf02Gc.MeasureClick("byzantine-second", "Place Byzantine Troops", 100, f100,
                new List<Perf02Frame> { new Perf02Frame { DtMs = 20, SwMs = 22 }, new Perf02Frame { DtMs = 61, SwMs = 60 } }, synth, sArts);
            T("tab-click synthetic: Byzantine tab-click 30.0 and tab-native 21.5 of the click frame give our share 8.5; the frame-99 row is ignored",
                b.TabClickMs == 30.0 && b.TabClickAlloc == 4096 && b.TabNativeMs == 21.5 && b.TabNativeAlloc == 1024 && Math.Abs(b.OurShareMs - 8.5) < 1e-9, b.Describe());
            T("tab-click synthetic: GC counted from the row of the next frame only (blocking convention); next frames max 61",
                b.GcCollections == 2 && b.NextFrames == 2 && b.NextMaxMs == 61, b.Describe());
            T("tab-click synthetic: other rows = work rows of the click frame at 2 ms or more, alloc-frame of the next frame, art rows inside the interval; tab rows not repeated",
                string.Join(", ", b.OurRows) == "Units:driver-menu 4.0, Units:alloc-frame 3 MiB, Heraldry:upload", string.Join(", ", b.OurRows));
            T("tab-click synthetic: frame fields dt/sw/script carried into the description",
                b.Describe().StartsWith("byzantine-second (Place Byzantine Troops) frame 100: 182.5 ms (dt 180.0, sw 182.5, script 150.0), next 2 frames max 61.0 ms, GC in the frame (2), tab-click 30.0 ms (4096 bytes), tab-native 21.5 ms (1024 bytes), our share 8.5 ms"), b.Describe());
            var s = Perf02Gc.MeasureClick("stock", "RadioButtonMEBedouin", 100, f100, null, synth, sArts);
            T("tab-click synthetic: a stock click takes only the tab=stock row, no tab-native and no share line",
                s.TabClickMs == 3.0 && s.TabNativeMs < 0 && !s.Describe().Contains("our share"), s.Describe());
            var none = Perf02Gc.MeasureClick("stock", "RadioButtonMEBedouin", 500, null, new List<Perf02Frame>(), synth, sArts);
            T("tab-click synthetic: an uncaptured frame and no rows are described, never thrown",
                none.Frame == null && !none.TabRowsPresent && none.OurRows.Count == 0 && none.Describe().Contains("frame not captured") && none.Describe().Contains("our rows: none"), none.Describe());
            var err = new Perf02TabClick { Which = "stock", Tab = "-", Error = "HUD_Main unavailable" };
            T("tab-click synthetic: a click that could not run reports why", err.Describe() == "stock (-): not measured: HUD_Main unavailable", err.Describe());
            b.PreStateSame = false; b.PreState = "MEMode 1, SubMode 50"; b.PostState = "MEMode 1, SubMode 51";
            T("tab-click synthetic: a differing pre-state and the post-state are named", b.Describe().Contains("; PRE-STATE DIFFERS: MEMode 1, SubMode 50; after: MEMode 1, SubMode 51"), b.Describe());
        }

        // run-20261203-155841 (the cold run, Units 0.1.77.7): startup-perf's vector for the (3) amendment (gc-acceptance-155841.txt).
        private static void Run155841()
        {
            var (frames, windows, rows, _, arts) = Load("perf02-gc-155841.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150, arts);
            string Win(int i) { var v = r.Verdicts.FirstOrDefault(x => x.Window == i && !x.OutsideByzantineWindows); return v == null ? "missing" : string.Format(CultureInfo.InvariantCulture, "{0} {1} {2:0.0} ours {3:0.0}", v.Rule, v.Outcome, v.Ms, v.OurMs); }
            T("155841: the five window stalls FAIL (3) with our rows as in the dry run (#34 1025.9, #37 490.6, #40 1029.1, #43 580.1, #46 571.7)",
                Win(34) == "(3) Fail 518.3 ours 1025.9" && Win(37) == "(3) Fail 248.3 ours 490.6" && Win(40) == "(3) Fail 519.0 ours 1029.1" && Win(43) == "(3) Fail 296.8 ours 580.1" && Win(46) == "(3) Fail 290.0 ours 571.7",
                string.Join(" | ", new[] { 34, 37, 40, 43, 46 }.Select(Win)));
            T("155841: #42 Sentinel 126.1 ms FAIL (1)", Win(42) == "(1) Fail 126.1 ours -1.0", Win(42));
            var v6090 = r.Verdicts.FirstOrDefault(v => v.OutsideByzantineWindows && v.UnityFrame == 6090);
            T("155841: frame 6090 between windows 475.7 ms stays counted (Preview driver-refresh 472.6 ms)", v6090 != null && Math.Abs(v6090.Ms - 475.7) < 0.05 && Math.Abs(v6090.OurMs - 472.6) < 0.05
                && v6090.Detail.Contains("Preview:driver-refresh 472.6") && v6090.Detail.EndsWith("(our rows 472.6 ms, 3.0 ms without them; our rows push it over 150 ms)"), v6090?.Detail ?? "missing");
            T("155841: frame 5620 (stock tab, 222.9 ms, our rows 5.3 ms) is reported, 217.6 ms without them",
                r.Reported.Any(l => l.StartsWith("frame 5620 between windows 222.9 ms: reported, not counted (our rows 5.3 ms, 217.6 ms without them")), string.Join(" | ", r.Reported));
            T("155841: frame 6344 (454.8 ms, none of our rows) is reported", r.Reported.Any(l => l == "frame 6344 between windows 454.8 ms: reported, not counted (none of our rows)"), string.Join(" | ", r.Reported));
            T("155841: exactly those seven frames judged, outcome FAIL", r.Verdicts.Count == 7 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
        }

        // run-20261203-165549 (harness 0.1.25, Units 0.1.77.8): its only judged frame was 5779, the stock Bedouin tab click.
        private static void Run165549()
        {
            var (frames, windows, rows, unitsRows, arts) = Load("perf02-gc-165549.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150, arts);
            T("165549: collector-mode evidence present, engine-lock rows parsed", r.EvidencePresent && rows.Any(x => x.Stage == "engine-wait" && x.LockFrame >= 0), r.Evidence);
            T("165549 (amended (3), startup-perf vector): frame 5779 (stock tab click, 174.0 ms) is reported: our rows 6.3 ms (hook-covered; engine-wait lies inside), 167.7 ms without them",
                r.Reported.Any(l => l == "frame 5779 between windows 174.0 ms: reported, not counted (our rows 6.3 ms, 167.7 ms without them: still over 150 ms without them, and under half of the frame): Units:hook-covered 6.3, Units:engine-wait 6.2"),
                string.Join(" | ", r.Reported));
            T("165549 (amended (3)): no frame judged, the GC rule PASSes", r.Verdicts.Count == 0 && r.Outcome == Perf02Outcome.Pass, string.Join("; ", r.Verdicts));
            T("165549: frame 5779 holds exactly the rows the run's own FAIL (3) named (Units:hook-covered 6.3, Units:engine-wait 6.2); 850 Units rows",
                r.Reported.Count(l => l.StartsWith("frame 5779 ")) == 1 && r.Reported.Any(l => l.EndsWith("): Units:hook-covered 6.3, Units:engine-wait 6.2")) && unitsRows == 850);
        }

        private static Perf02PhaseRow Gc(int frame, double utc, int gen2 = 1) => new Perf02PhaseRow { Plugin = "ByzantineUnits", Stage = "gc", Frame = frame, UtcS = utc, Gen2 = gen2, HeapBytes = 1 << 30 };
        private static Perf02PhaseRow Work(int frame, double ms, string stage = "driver-refresh") => new Perf02PhaseRow { Plugin = "ByzantineUnits", Stage = stage, Frame = frame, UtcS = 0, ElapsedMs = ms };

        private static void Branches()
        {
            // Windows: 0 stock (10 s), 1 Byzantine (10 s), 2 Byzantine (10 s); a GC-only long frame sets the cost to 60 ms.
            var windows = new List<Perf02Window>
            {
                new Perf02Window { Index = 0, Label = "Archer", Group = "stock", StartS = 0, WindowS = 10 },
                new Perf02Window { Index = 1, Label = "Sentinel", Group = "units", StartS = 10, WindowS = 10 },
                new Perf02Window { Index = 2, Label = "Hoplite", Group = "units", StartS = 20, WindowS = 10 },
            };
            var frames = new List<Perf02Frame>
            {
                new Perf02Frame { Frame = 101, Window = 0, DtMs = 60, SwMs = 60 },    // GC-only, stock window: the cost
                new Perf02Frame { Frame = 201, Window = 1, DtMs = 140, SwMs = 135 },  // GC + our work: 140 - 60 = 80 -> (2)
                new Perf02Frame { Frame = 202, Window = 1, DtMs = 120, SwMs = 110 },  // no GC -> (1)
                new Perf02Frame { Frame = 301, Window = 2, DtMs = 151, SwMs = 151 },  // backstop (3)
                new Perf02Frame { Frame = 302, Window = 2, DtMs = 90, SwMs = 99 },    // under the limit: not judged
            };
            var rows = new List<Perf02PhaseRow> { Gc(101, 1), Gc(201, 11), Work(200, 30), Gc(301, 21), Work(300, 10) };
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150);
            T("branches: GC cost from the GC-only frame", r.CostMs == 60 && r.CostFrames == 1, r.CostText);
            T("branches: rate 2 in 20 s = 0.1/s vs stock 1 in 10 s = 0.1/s passes (2b)", r.RateOk && Math.Abs(r.ByzRate - 0.1) < 1e-9 && Math.Abs(r.StockRateFloored - 0.1) < 1e-9, r.RateText);
            string Of(int frame) => r.Verdicts.FirstOrDefault(v => v.UnityFrame == frame - 1)?.Rule + " " + r.Verdicts.FirstOrDefault(v => v.UnityFrame == frame - 1)?.Outcome;
            T("branches: GC frame 80 ms after the cost passes (2)", Of(201) == "(2) Pass", Of(201));
            T("branches: a frame without a collection fails (1)", Of(202) == "(1) Fail", Of(202));
            T("branches: over 150 ms fails (3) even with a collection", Of(301) == "(3) Fail", Of(301));
            T("branches: frames at or under the limit are not judged; the outcome is FAIL", r.Verdicts.Count == 3 && r.Outcome == Perf02Outcome.Fail);

            var big = new List<Perf02Frame> { frames[0], new Perf02Frame { Frame = 201, Window = 1, DtMs = 170, SwMs = 145 } };
            T("branches: max(dt, sw) is judged (170 ms -> (3))", Perf02Gc.Evaluate(big, windows, rows, 100, 150).Verdicts.Single().Rule == "(3)");
            var heavy = new List<Perf02Frame> { frames[0], new Perf02Frame { Frame = 201, Window = 1, DtMs = 149, SwMs = 149 } };
            T("branches: 149 - 60 = 89 passes (2a); 165 - 60 would fail (2a) but is (3) first",
                Perf02Gc.Evaluate(heavy, windows, rows, 100, 150).Verdicts.Single().Rule == "(2)" && Perf02Gc.Evaluate(heavy, windows, rows, 40, 150).Verdicts.Single().Rule == "(2a)");
            var many = new List<Perf02PhaseRow> { Gc(101, 1), Gc(201, 11, 3), Work(200, 30), Gc(301, 21), Work(300, 10) };
            var rateFail = Perf02Gc.Evaluate(frames, windows, many, 100, 150);
            T("branches: 4 Byzantine collections in 20 s = 0.2/s, 2x the floored stock 0.1/s, still passes (limit is <=)", rateFail.RateOk && Math.Abs(rateFail.Ratio - 2) < 1e-9, rateFail.RateText);
            var more = new List<Perf02PhaseRow> { Gc(101, 1), Gc(201, 11, 4), Work(200, 30), Gc(301, 21), Work(300, 10) };
            var over = Perf02Gc.Evaluate(frames, windows, more, 100, 150);
            T("branches: 5 in 20 s = 0.25/s > 2 x 0.1/s fails (2b) for the GC frame", !over.RateOk && over.Verdicts.Any(v => v.Rule == "(2b)" && v.Outcome == Perf02Outcome.Fail), over.RateText);
            var noStockGc = Perf02Gc.Evaluate(frames, windows, new List<Perf02PhaseRow> { Gc(201, 11), Work(200, 30) }, 100, 150);
            T("branches: no stock collection floors the stock count at one", noStockGc.StockCollections == 0 && Math.Abs(noStockGc.StockRateFloored - 0.1) < 1e-9);
            T("branches: without a GC-only frame the GC frame is INCOMPLETE (2a), the outcome FAIL from (1)/(3)",
                noStockGc.CostMs < 0 && noStockGc.Verdicts.Any(v => v.Rule == "(2a)" && v.Outcome == Perf02Outcome.Incomplete) && noStockGc.Outcome == Perf02Outcome.Fail);
            var onlyIncomplete = Perf02Gc.Evaluate(new List<Perf02Frame> { new Perf02Frame { Frame = 201, Window = 1, DtMs = 140, SwMs = 140 } }, windows,
                new List<Perf02PhaseRow> { Gc(201, 11), Work(200, 30) }, 100, 150);
            T("branches: an INCOMPLETE frame alone makes the outcome INCOMPLETE", onlyIncomplete.Outcome == Perf02Outcome.Incomplete);
            var none = Perf02Gc.Evaluate(frames, windows, new List<Perf02PhaseRow>(), 100, 150);
            T("branches: no ByzantineUnits frame-phase row: evidence ABSENT, frames judged by (1)/(3) alone", !none.EvidencePresent && none.Evidence.StartsWith("ABSENT")
                && none.Verdicts.Count == 3 && none.Verdicts.All(v => v.Outcome == Perf02Outcome.Fail) && none.Outcome == Perf02Outcome.Fail);
            var noneClean = Perf02Gc.Evaluate(new List<Perf02Frame> { frames[4] }, windows, new List<Perf02PhaseRow>(), 100, 150);
            T("branches: missing evidence never PASSes, even with no frame over the limit (INCOMPLETE)", noneClean.Verdicts.Count == 0 && noneClean.Outcome == Perf02Outcome.Incomplete);
            var clean = Perf02Gc.Evaluate(new List<Perf02Frame> { frames[4] }, windows, rows, 100, 150);
            T("branches: evidence present and no frame over the limit: PASS", clean.Verdicts.Count == 0 && clean.Outcome == Perf02Outcome.Pass);
            var erroring = new List<Perf02Window>(windows) { new Perf02Window { Index = 3, Label = "Cataphract", Group = "units", StartS = 30, WindowS = 10, Error = true } };
            var withErr = Perf02Gc.Evaluate(new List<Perf02Frame>(frames) { new Perf02Frame { Frame = 401, Window = 3, DtMs = 300, SwMs = 300 } }, erroring, rows, 100, 150);
            T("branches: a window with a placement error is not judged and not in the rates", withErr.Verdicts.All(v => v.Window != 3) && withErr.ByzWindows == 2);
            // Amendment b5b5a5c5: placement-phase frames over 150 ms outside the Byzantine windows.
            var outside = new List<Perf02Frame>
            {
                new Perf02Frame { Frame = 151, Window = 0, DtMs = 160, SwMs = 160, UtcS = 5 },     // stock window, our alloc-frame row only (0 ms) -> reported
                new Perf02Frame { Frame = 251, Window = -1, DtMs = 170, SwMs = 170, UtcS = 20 },   // between windows, a 25 ms art row inside pushes it over -> FAIL (3)
                new Perf02Frame { Frame = 252, Window = -1, DtMs = 155, SwMs = 155, UtcS = 21 },   // between windows, none of our rows -> reported
                new Perf02Frame { Frame = 900, Window = -1, DtMs = 400, SwMs = 400, UtcS = 99 },   // after the placement phase -> ignored
                new Perf02Frame { Frame = 252 + 1000, Window = -1, DtMs = 140, SwMs = 140, UtcS = 22 }, // under the backstop -> ignored
            };
            var outsideRows = new List<Perf02PhaseRow> { Gc(101, 1), new Perf02PhaseRow { Plugin = "ByzantineUnits", Stage = "alloc-frame", Frame = 151, UtcS = 5, AllocBytes = 32813056 } };
            var outsideArts = new List<Perf02ArtRow> { new Perf02ArtRow { Plugin = "ByzantineCataphractTest", Stage = "first-use", UtcS = 19.9, ElapsedMs = 25, ParentId = 0 }, new Perf02ArtRow { Plugin = "ByzantineUnits", Stage = "capture", UtcS = 20.5, ElapsedMs = 90 } };
            var ob = Perf02Gc.Evaluate(outside, windows, outsideRows, 100, 150, outsideArts);
            var stockFrame = ob.Verdicts.FirstOrDefault(v => v.UnityFrame == 150);
            var betweenFrame = ob.Verdicts.FirstOrDefault(v => v.UnityFrame == 250);
            T("backstop (amended (3)): a stock-window frame with only our alloc-frame row (assigned to F-1, no time) is reported with both numbers", stockFrame == null
                && ob.Reported.Contains("frame 150 window 0 (Archer, stock) 160.0 ms: reported, not counted (our rows 0.0 ms, 160.0 ms without them: still over 150 ms without them, and under half of the frame): Units:alloc-frame 31 MiB"), string.Join("; ", ob.Reported));
            T("backstop: a between-window frame FAILs (3) when its art row's time pushes it over (an art row outside its interval is not counted)", betweenFrame != null && betweenFrame.Label == "between windows"
                && betweenFrame.Detail == "over 150 ms with our rows: CataphractTest:first-use (our rows 25.0 ms, 145.0 ms without them; our rows push it over 150 ms)", betweenFrame?.ToString() ?? "missing");
            T("backstop: a frame over 150 ms without our rows is reported, not counted", ob.Reported.Count == 2 && ob.Reported[1].StartsWith("frame 251 between windows 155.0 ms: reported, not counted (none of our rows)"), string.Join("; ", ob.Reported));
            T("backstop: frames after the placement phase or under 150 ms are ignored", ob.Verdicts.Count == 1 && ob.Outcome == Perf02Outcome.Fail, string.Join("; ", ob.Verdicts));
            // The amendment's two counting reasons and its evidence guard.
            var amendWin = new List<Perf02Window> { new Perf02Window { Index = 0, Label = "Archer", Group = "stock", StartS = 0, WindowS = 10 }, new Perf02Window { Index = 1, Label = "Sentinel", Group = "units", StartS = 30, WindowS = 10 } };
            Perf02Frame Between(int frame, double ms, double utc) => new Perf02Frame { Frame = frame, Window = -1, DtMs = ms, SwMs = ms, UtcS = utc };
            var half = Perf02Gc.Evaluate(new List<Perf02Frame> { Between(601, 400, 20) }, amendWin, new List<Perf02PhaseRow> { Gc(5, 1), Work(600, 120, "place-call"), Work(600, 90, "hook-covered") }, 100, 150);
            T("amended (3): our rows at least half of the frame count even when the rest is over 150 ms (400 ms, ours 210)", half.Verdicts.Count == 1
                && half.Verdicts[0].Detail.EndsWith("(our rows 210.0 ms, 190.0 ms without them; our rows are at least half of the frame)"), half.Verdicts.FirstOrDefault()?.Detail ?? string.Join("; ", half.Reported));
            var under = Perf02Gc.Evaluate(new List<Perf02Frame> { Between(601, 400, 20) }, amendWin, new List<Perf02PhaseRow> { Gc(5, 1), Work(600, 199.9, "place-call") }, 100, 150);
            T("amended (3): just under half and over 150 ms without them is reported (400 ms, ours 199.9)", under.Verdicts.Count == 0 && under.Reported.Count == 1 && under.Outcome == Perf02Outcome.Pass, string.Join("; ", under.Reported));
            var edge = Perf02Gc.Evaluate(new List<Perf02Frame> { Between(601, 160, 20) }, amendWin, new List<Perf02PhaseRow> { Gc(5, 1), Work(600, 10.1, "driver-menu") }, 100, 150);
            T("amended (3): 160 ms with 10.1 ms of ours is 149.9 without them: pushed over, counted", edge.Verdicts.Count == 1 && edge.Verdicts[0].Detail.Contains("our rows push it over 150 ms"), edge.Verdicts.FirstOrDefault()?.Detail ?? "");
            var untimed = Perf02Gc.Evaluate(new List<Perf02Frame> { Between(601, 300, 20) }, amendWin, new List<Perf02PhaseRow> { Gc(5, 1) },
                100, 150, new List<Perf02ArtRow> { new Perf02ArtRow { Plugin = "ByzantineIconBearerController", Stage = "upload", UtcS = 19.9, ParentId = 0 } });
            T("amended (3): an art row without elapsed_ms keeps the frame counted (missing evidence never passes)", untimed.Verdicts.Count == 1
                && untimed.Verdicts[0].Detail.EndsWith("(our rows 0.0 ms, 300.0 ms without them, 1 art row(s) without elapsed_ms; our rows' time is not fully known)"), untimed.Verdicts.FirstOrDefault()?.Detail ?? "");
            // startup-perf's exact definition of our rows' time (97bfbbfb).
            var top = new List<Perf02PhaseRow>
            {
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=place-call frame=10 elapsed_ms=40 item=1 alloc_bytes=0"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=place-native frame=10 elapsed_ms=35 item=1 alloc_bytes=0"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantinePreview utc=2026-12-03T22:00:00Z event=frame-phase stage=hook-covered frame=11 elapsed_ms=20 paints=3 paint_frame=10 outside_ms=7.5"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=hook-covered frame=11 elapsed_ms=9 paints=2 paint_frame=10"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=engine-wait frame=11 elapsed_ms=30 enters=2 lock_frame=10 max_wait_ms=29 max_hold_ms=0.1"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=hook-slow frame=10 elapsed_ms=60 select_ms=50 ready_ms=- draw_ms=- standing_ms=- rest_ms=10 variant=x"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=tab-native frame=10 elapsed_ms=12 tab=byzantine"),
                Perf02Gc.Parse("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=tab-click frame=10 elapsed_ms=15 tab=byzantine"),
            };
            var topArts = new List<Perf02ArtRow>
            {
                Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineCataphractTest utc=1970-01-01T00:00:01.5Z event=art-phase stage=first-use operation_id=9 parent_id=0 result=ok elapsed_ms=11"),
                Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineCataphractTest utc=1970-01-01T00:00:01.5Z event=art-phase stage=upload operation_id=10 parent_id=9 result=ok elapsed_ms=10"),
                Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=1970-01-01T00:00:01.5Z event=art-phase stage=first-use-step operation_id=3 parent_id=0 result=ok elapsed_ms=13"),
                Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineIconBearerController utc=1970-01-01T00:00:03Z event=art-phase stage=draw operation_id=1 parent_id=0 result=ok elapsed_ms=50"),
            };
            double ourMs = Perf02Gc.OurMs(top.Where(x => x.WorkFrame == 10).ToList(), topArts, 1.0, 2.0, out int topUntimed);
            T("our rows' time: top-level place-call 40 + tab-click 15 + hook-covered outside_ms 7.5 (Preview) + hook-covered 9 (no outside_ms) + CataphractTest top-level art 11 = 82.5",
                Math.Abs(ourMs - 82.5) < 1e-9 && topUntimed == 0, ourMs.ToString(CultureInfo.InvariantCulture));
            T("our rows' time leaves out nested phases (place-native, tab-native), engine-wait, hook-slow, nested and Units art rows, and rows outside the frame",
                top.Count(x => x != null) == 8 && topArts.All(a => a != null) && topArts[1].ParentId == 9 && topArts[0].ParentId == 0 && top[2].OutsideMs == 7.5 && top[3].OutsideMs < 0);
            // Units 0.1.77.10 / Preview 0.1.18.12 (Codex 817459f3b): art rows gain clock_domain, clock_frequency, start/end_timestamp and
            // start/end_thread_id after payload_bytes; unknown keys are ignored, elapsed_ms and parent_id still read.
            var monotonic = Perf02Gc.ParseArt("[Info   :Byzantine animation preview] BZSTAT schema=1 kind=counter plugin=ByzantinePreview ver=0.1.18.12+abc tick=812 utc=2026-12-03T23:50:01.1234567Z phase=ready "
                + "event=art-phase stage=upload_call asset=ByzantinePreview_Hoplite_body_page0 operation_id=245 parent_id=0 result=ok elapsed_ms=24.6313 clock_valid=1 slow=0 bytes=0 payload_bytes=16646144 "
                + "clock_domain=stopwatch-gettimestamp clock_frequency=10000000 start_timestamp=123456789012 end_timestamp=123457035325 start_thread_id=1 end_thread_id=1 reason=- frame_observed=0 pixels_observed=0");
            T("art rows with the monotonic endpoint fields parse: stage, utc, elapsed_ms and parent_id read, the new keys ignored",
                monotonic != null && monotonic.Stage == "upload_call" && monotonic.Plugin == "ByzantinePreview" && monotonic.ElapsedMs == 24.6313 && monotonic.ParentId == 0
                && Math.Abs(monotonic.UtcS - Perf02Gc.UtcSeconds("2026-12-03T23:50:01.1234567Z")) < 1e-9);
            var unknownClock = Perf02Gc.ParseArt("BZSTAT schema=1 kind=fault plugin=ByzantinePreview utc=2026-12-03T23:50:01Z event=art-phase stage=upload asset=x operation_id=3 parent_id=2 result=ok elapsed_ms=unknown clock_valid=0 slow=0 bytes=0 payload_bytes=0 clock_domain=custom-IArtClock clock_frequency=0 start_timestamp=0 end_timestamp=0 start_thread_id=1 end_thread_id=4 reason=-");
            T("an art row with elapsed_ms=unknown keeps ElapsedMs unset (time not known), parent_id still read", unknownClock != null && unknownClock.ElapsedMs < 0 && unknownClock.ParentId == 2);
            T("amended (3): art rows' elapsed_ms is parsed after the stage", Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=art-phase stage=upload_call asset=x operation_id=2 parent_id=1 result=ok elapsed_ms=24.6313 clock_valid=1").ElapsedMs == 24.6313
                && Perf02Gc.ParseArt("BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=art-phase stage=capture").ElapsedMs < 0);
            var obNoEvidence = Perf02Gc.Evaluate(outside, windows, new List<Perf02PhaseRow>(), 100, 150, outsideArts);
            T("backstop: also judged without GC evidence (art rows alone)", obNoEvidence.Verdicts.Count(v => v.OutsideByzantineWindows) == 1 && obNoEvidence.Outcome == Perf02Outcome.Fail);
            // Amended (2b): a GC row with no long-frame record (a collection inside a frame under 50 ms) is not counted, and
            // a counted one is in its record's window even when its utc fell in another window.
            var blockingRows = new List<Perf02PhaseRow> { Gc(101, 1), Gc(201, 11), Work(200, 30), Gc(301, 21), Work(300, 10), Gc(555, 12, 7), Gc(202, 5) };
            var blocking = Perf02Gc.Evaluate(frames, windows, blockingRows, 100, 150);
            T("amended 2b: a collection in a short frame is reported in the all-collection count only", blocking.ByzCollections == 2 + 0 + 1 && blocking.AllByzCollections == 2 + 7 + 0 + 0,
                $"blocking {blocking.ByzCollections}, all {blocking.AllByzCollections}");
            T("amended 2b: a blocking collection counts in its record's window (frame 202 in window 1, utc in the stock window)",
                blocking.StockCollections == 1 && blocking.AllStockCollections == 2 && blocking.ByzHeld == 2, $"{blocking.StockCollections}/{blocking.AllStockCollections}/{blocking.ByzHeld}");
            var tab = Perf02Gc.Evaluate(frames, windows, new List<Perf02PhaseRow> { Gc(101, 1), Gc(201, 11), new Perf02PhaseRow { Plugin = "ByzantineUnits", Stage = "tab-click", Frame = 200, ElapsedMs = 20 }, Gc(301, 21), Work(300, 10) }, 100, 150);
            T("Units 0.1.77.7 tab-click rows are our work (frame 201 not GC-only)", tab.CostMs == 60 && tab.CostFrames == 1);
            var mismatch = Perf02Gc.Evaluate(new List<Perf02Frame> { new Perf02Frame { Frame = 101, UnityFrame = 103, Window = 0, DtMs = 60, SwMs = 60 } }, windows, new List<Perf02PhaseRow> { Gc(103, 1) }, 100, 150);
            T("branches: a harness frame that differs from Time.frameCount is counted and matched by Time.frameCount", mismatch.FrameNumberMismatches == 1 && mismatch.LongGcRows == 1 && mismatch.CostMs == 60);
        }
    }
}
