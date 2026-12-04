// tools/selftest/GuardTests/L1ReportTests.cs
//
// PURPOSE: Offline proof of scenario L1's rules (runtime/selftest/src/L1Report.cs): the runner's arming argument,
//          Landscape Framework's result.json (schema 1, as EditorSelfTest.Finish writes it) and the verdict, plus the
//          guard accepting L1 as a batch scenario.
//
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class L1ReportTests
    {
        private static int _passed, _failed;
        private const string Dir = @"C:\work\run-l1";

        internal static (int Passed, int Failed) Run()
        {
            string lf = Dir + @"\lf-out";
            T("armed with the run's lf-out", L1Report.ArmProblem(new[] { "game.exe", "--landscape-verify-editor", lf }, lf) == null);
            T("arming is case-insensitive on the path", L1Report.ArmProblem(new[] { "game.exe", "--landscape-verify-editor", lf.ToUpperInvariant() }, lf) == null);
            T("not armed", L1Report.ArmProblem(new[] { "game.exe" }, lf)?.Contains("did not arm") == true);
            T("flag without a value", L1Report.ArmProblem(new[] { "game.exe", "--landscape-verify-editor" }, lf)?.Contains("did not arm") == true);
            T("armed with another folder", L1Report.ArmProblem(new[] { "game.exe", "--landscape-verify-editor", @"C:\elsewhere" }, lf)?.Contains("not the run folder") == true);

            string ok = "{\"schema\": 1, \"success\": true, \"passes\": 35, \"failures\": 0, \"shots\": [\"00-warmup\", \"01-crusader-texture-menu\"], \"european_ground_cells\": 12}";
            var r = L1Report.Parse(ok, out string problem);
            T("LF 0.3.8-shape result parses", r != null && problem == null && r.Success && r.Passes == 35 && r.Failures == 0 && r.Shots.Count == 2 && Convert.ToInt64(r.Field("european_ground_cells")) == 12);
            T("35/35 is PASS", r != null && L1Report.Verdict(r).Pass);
            var fail = L1Report.Parse("{\"schema\": 1, \"success\": false, \"passes\": 30, \"failures\": 5, \"shots\": []}", out _);
            T("failures are FAIL", fail != null && !L1Report.Verdict(fail).Pass && L1Report.Verdict(fail).Detail.Contains("failures 5"));
            var none = L1Report.Parse("{\"schema\": 1, \"success\": true, \"passes\": 0, \"failures\": 0}", out _);
            T("success with no passing check is FAIL", none != null && !L1Report.Verdict(none).Pass && L1Report.Verdict(none).Detail.Contains("no check passed"));
            var inconsistent = L1Report.Parse("{\"schema\": 1, \"success\": false, \"passes\": 3, \"failures\": 0}", out _);
            T("LF's own success=false is FAIL even without failures", inconsistent != null && !L1Report.Verdict(inconsistent).Pass);
            T("half-written JSON is not a result yet", L1Report.Parse("{\"schema\": 1, \"succ", out problem) == null && problem.StartsWith("not JSON"));
            T("another schema is not a result", L1Report.Parse("{\"schema\": 2, \"success\": true, \"passes\": 1, \"failures\": 0}", out problem) == null && problem.Contains("schema"));
            T("no boolean success is not a result", L1Report.Parse("{\"schema\": 1, \"success\": \"yes\", \"passes\": 1, \"failures\": 0}", out problem) == null && problem.Contains("success"));
            T("no counts is not a result", L1Report.Parse("{\"schema\": 1, \"success\": true}", out problem) == null && problem.Contains("passes"));

            const string Id = "byz-20261204-070000-abcdef";
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            Func<string, string> getEnv = k => env.TryGetValue(k, out string v) ? v : null;
            Func<string, bool> exists = p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase);
            var d = SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "L1", "--landscape-verify-editor", lf }, true, getEnv, exists, null);
            T("guard: L1 is a batch scenario", d.Mode == GuardMode.Active && d.Scenario == "L1");
            T("guard: l1 normalized", SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "l1" }, true, getEnv, exists, null).Scenario == "L1");
            T("guard: L1 without batch refuses", SelfTestGuard.Decide(new[] { "game.exe", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "L1" }, false, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            T("guard: L1 with S5 opponents refuses", SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "L1", "-byz-s5-opponents", "2" }, true, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            Console.WriteLine($"L1ReportTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok)
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} L1: {name}");
        }
    }
}
