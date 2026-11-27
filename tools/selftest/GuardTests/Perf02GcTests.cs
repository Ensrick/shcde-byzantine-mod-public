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
            Branches();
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

        private static (List<Perf02Frame> Frames, List<Perf02Window> Windows, List<Perf02PhaseRow> Rows, int UnitsRows) Load(string name)
        {
            string path = Fixture(name);
            T("fixture " + name + " found", path != null);
            if (path == null) return (new List<Perf02Frame>(), new List<Perf02Window>(), new List<Perf02PhaseRow>(), 0);
            var root = (Dictionary<string, object>)S2Json.Parse(File.ReadAllText(path));
            var frames = ((List<object>)root["frames"]).Cast<Dictionary<string, object>>().Select(f => new Perf02Frame
            {
                Frame = (int)Num(f["frame"]), IntervalFrame = (int)Num(f["driver_interval"]), Window = (int)Num(f["window"]), DtMs = Num(f["dt_ms"]), SwMs = Num(f["sw_ms"]),
            }).ToList();
            var windows = ((List<object>)root["placements"]).Cast<Dictionary<string, object>>().Select(w => new Perf02Window
            {
                Index = (int)Num(w["i"]), Label = (string)w["label"], Group = (string)w["group"], StartS = Perf02Gc.UtcSeconds((string)w["start_utc"]),
                WindowS = Num(w["window_s"]), Error = (string)w["error"] != "-",
            }).ToList();
            var rows = ((List<object>)root["phase_rows"]).Cast<string>().Select(Perf02Gc.Parse).ToList();
            T("fixture " + name + ": every kept frame-phase row parses", rows.All(r => r != null), $"{rows.Count(r => r == null)} unparsed");
            return (frames, windows, rows.Where(r => r != null).ToList(), (int)Num(root["units_frame_phase_rows"]));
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
            var f = new Perf02Frame { Frame = 10, UnityFrame = 12 };
            T("a record matches GC rows by Time.frameCount when recorded, else by the harness frame", f.RecordUnityFrame == 12 && new Perf02Frame { Frame = 10 }.RecordUnityFrame == 10);
        }

        private static void Run153351()
        {
            var (frames, windows, rows, unitsRows) = Load("perf02-gc-153351.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150);
            T("153351: evidence present without a collector-mode row (Units 0.1.77.4)", r.EvidencePresent && r.Evidence.StartsWith("no collector-mode row") && unitsRows == 655, r.Evidence);
            T("153351: 29 collections from 29 gc rows in the placement phase, 3 in frames over 50 ms", r.CollectionsInPhase == 29 && r.GcRowsInPhase == 29 && r.LongGcRows == 3,
                $"{r.CollectionsInPhase}/{r.GcRowsInPhase}/{r.LongGcRows}");
            T("153351: run GC cost not measurable (no GC-only frame)", r.CostMs < 0 && r.CostText.Contains("not measurable"), r.CostText);
            T("153351: (2b) 26 in 23.5 s = 1.108/s vs stock 3 in 18.0 s = 0.166/s, ratio 6.67, FAIL", r.ByzCollections == 26 && r.StockCollections == 3 && Math.Abs(r.ByzRate - 1.108) < 0.0005
                && Math.Abs(r.StockRateFloored - 0.166) < 0.0005 && Math.Abs(r.Ratio - 6.67) < 0.005 && !r.RateOk && r.ByzHeld == 22 && r.StockHeld == 3 && r.ByzWindows == 39 && r.StockWindows == 30, r.RateText);
            var v50 = r.Verdicts.FirstOrDefault(v => v.Window == 50);
            var v67 = r.Verdicts.FirstOrDefault(v => v.Window == 67);
            T("153351: #50 Cataphract 132.6 ms INCOMPLETE (2a), cost not measurable", v50 != null && v50.Label == "Cataphract" && Math.Abs(v50.Ms - 132.6) < 0.05 && v50.Outcome == Perf02Outcome.Incomplete && v50.Rule == "(2a)", v50?.ToString() ?? "missing");
            T("153351: #67 Hoplite 111.4 ms FAIL (1), no collection", v67 != null && v67.Label == "Hoplite" && Math.Abs(v67.Ms - 111.4) < 0.05 && v67.Outcome == Perf02Outcome.Fail && v67.Rule == "(1)", v67?.ToString() ?? "missing");
            T("153351: exactly those two frames judged, outcome FAIL", r.Verdicts.Count == 2 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
        }

        private static void Run163333()
        {
            var (frames, windows, rows, unitsRows) = Load("perf02-gc-163333.json");
            var r = Perf02Gc.Evaluate(frames, windows, rows, 100, 150);
            T("163333: evidence present (709 ByzantineUnits frame-phase rows)", r.EvidencePresent && unitsRows == 709, r.Evidence);
            T("163333: 26 collections from 25 gc rows in the placement phase, 6 in frames over 50 ms", r.CollectionsInPhase == 26 && r.GcRowsInPhase == 25 && r.LongGcRows == 6,
                $"{r.CollectionsInPhase}/{r.GcRowsInPhase}/{r.LongGcRows}");
            T("163333: run GC cost 89.2 ms from one GC-only frame (8309, window 49)", Math.Abs(r.CostMs - 89.2) < 0.05 && r.CostFrames == 1
                && r.LongGcFrames.Any(l => l.StartsWith("frame 8309 window 49 89.2 ms") && l.EndsWith("none (GC-only)")), r.CostText);
            T("163333: frame 5641 (between windows) is a long GC frame with Units driver-refresh, not judged", r.LongGcFrames.Any(l => l.StartsWith("frame 5641 window -1 178.8 ms") && l.Contains("Units:driver-refresh 30.4")),
                string.Join(" | ", r.LongGcFrames));
            T("163333: (2b) 20 in 23.5 s = 0.852/s vs stock 3 in 18.1 s = 0.166/s, ratio 5.13, FAIL", r.ByzCollections == 20 && r.StockCollections == 3 && Math.Abs(r.ByzRate - 0.852) < 0.0005
                && Math.Abs(r.StockRateFloored - 0.166) < 0.0005 && Math.Abs(r.Ratio - 5.13) < 0.005 && !r.RateOk && r.ByzHeld == 18 && r.StockHeld == 3, r.RateText);
            var v42 = r.Verdicts.FirstOrDefault(v => v.Window == 42);
            T("163333: #42 Sentinel 146.1 ms -> 56.9 ms after the cost passes (2a) and (3) but FAILs (2b)", v42 != null && v42.Label == "Sentinel" && Math.Abs(v42.Ms - 146.1) < 0.05
                && Math.Abs(v42.AfterCostMs - 56.9) < 0.05 && v42.Outcome == Perf02Outcome.Fail && v42.Rule == "(2b)", v42?.ToString() ?? "missing");
            T("163333: only #42 judged, outcome FAIL", r.Verdicts.Count == 1 && r.Outcome == Perf02Outcome.Fail, string.Join("; ", r.Verdicts));
            T("163333: the reference's (2b) line is reproduced", r.RateText == "(2b) Byzantine windows 20 collections in 23.5 s = 0.852/s (18/39 windows); stock 3 in 18.1 s = 0.166/s, floored 0.166/s (3/30 windows): ratio 5.13, limit 2 -> FAIL", r.RateText);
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
            var mismatch = Perf02Gc.Evaluate(new List<Perf02Frame> { new Perf02Frame { Frame = 101, UnityFrame = 103, Window = 0, DtMs = 60, SwMs = 60 } }, windows, new List<Perf02PhaseRow> { Gc(103, 1) }, 100, 150);
            T("branches: a harness frame that differs from Time.frameCount is counted and matched by Time.frameCount", mismatch.FrameNumberMismatches == 1 && mismatch.LongGcRows == 1 && mismatch.CostMs == 60);
        }
    }
}
