// tools/selftest/GuardTests/CompanionReportTests.cs
//
// PURPOSE: Offline proof of scenarios H1 and T1's rules (runtime/selftest/src/CompanionReport.cs, 0.1.66): the runner's
//          arming argument, the companion result file (Handicap and Tweaker shapes, as their drivers write them), the
//          verdict, the quit hold rule, and the guard accepting H1 and T1 as batch scenarios.
//
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class CompanionReportTests
    {
        private static int _passed, _failed;
        private const string Dir = @"C:\work\run-h1";

        internal static (int Passed, int Failed) Run()
        {
            var hc = CompanionSpec.Handicap;
            var cdt = CompanionSpec.Tweaker;
            string hcResult = Dir + @"\hc-result.txt";
            T("specs by scenario", CompanionSpec.For("H1") == hc && CompanionSpec.For("T1") == cdt && CompanionSpec.For("L1") == null);
            T("check names", hc.CheckVerdict == "H1 Crusader DE Handicap self-test verdict" && cdt.CheckVerdict == "T1 Crusader DE Tweaker self-test verdict");
            T("armed with the run's result file", CompanionReport.ArmProblem(new[] { "game.exe", "-hc-selftest", hcResult }, hc, hcResult) == null);
            T("arming is case-insensitive on the path", CompanionReport.ArmProblem(new[] { "game.exe", "-hc-selftest", hcResult.ToUpperInvariant() }, hc, hcResult) == null);
            T("not armed", CompanionReport.ArmProblem(new[] { "game.exe" }, hc, hcResult)?.Contains("did not arm Crusader DE Handicap") == true);
            T("flag without a value", CompanionReport.ArmProblem(new[] { "game.exe", "-hc-selftest" }, hc, hcResult)?.Contains("did not arm") == true);
            T("armed elsewhere", CompanionReport.ArmProblem(new[] { "game.exe", "-hc-selftest", @"C:\elsewhere\r.txt" }, hc, hcResult)?.Contains("not the run folder") == true);
            T("the other companion's flag does not arm", CompanionReport.ArmProblem(new[] { "game.exe", "-cdt-selftest", hcResult }, hc, hcResult) != null);

            // Handicap shape (CrusaderDEHandicap 0024732, HeadlessSelfTest.WriteResult / Finish)
            string provisional = "FAIL\r\nSTART Crusader DE Handicap 1.3.9 windowless self-test (driver plugin 1.0.0; Script Extender 2.14.6)\r\nMain menu reached\r\nFAIL the run did not finish (the game stopped, hung or crashed before the end)\r\n";
            var p = CompanionReport.Parse(provisional);
            T("Handicap provisional file is not final", p != null && !p.Final && p.Head == "FAIL" && p.StartLine.StartsWith("START Crusader DE Handicap 1.3.9"));
            T("not final is not PASS", !CompanionReport.Verdict(p).Pass && CompanionReport.Verdict(p).Detail.Contains("no final result"));
            string hcPass = "PASS\r\nSTART Crusader DE Handicap 1.3.10 windowless self-test\r\nPASS #4 single-player decision: x\r\nPASS #5 price: y\r\nSKIP APIShared lifecycle adapter: Handicap 1.3.9 has no APIShared adapter (added in 1.3.10)\r\nEvent: OnUnloadMap Pre at sim tick 10\r\nEND PASS (2 PASS, 0 FAIL, 1 SKIP)\r\nMonth changes seen: 1; 2\r\n";
            var hp = CompanionReport.Parse(hcPass);
            T("Handicap final PASS parses", hp.Final && hp.EndPass && hp.Passes == 2 && hp.Fails == 0 && hp.Skips == 1 && hp.EndLine == "END PASS (2 PASS, 0 FAIL, 1 SKIP)");
            T("Handicap final PASS is PASS, the SKIP named", CompanionReport.Verdict(hp).Pass && CompanionReport.Verdict(hp).Detail.Contains("SKIP: SKIP APIShared lifecycle adapter"));
            var hf = CompanionReport.Parse("FAIL\nSTART x\nPASS a: 1\nFAIL #9 upkeep: rewritten\nEND FAIL (1 PASS, 1 FAIL, 0 SKIP)\n");
            T("Handicap final FAIL is FAIL with the line", !CompanionReport.Verdict(hf).Pass && CompanionReport.Verdict(hf).Detail.Contains("FAIL #9 upkeep: rewritten"));

            // Tweaker shape (crusader-de-tweaker c5886d1, Tests/HeadlessSelfTest.Finish)
            var tp = CompanionReport.Parse("PASS\nSTART Crusader DE Tweaker 2.11.2 batch-mode self-test (only: economy)\nPASS Stockpile build cost: 20 gold, 5 wood\nEND PASS (0 failure(s))\n");
            T("Tweaker final PASS is PASS", tp.Final && CompanionReport.Verdict(tp).Pass && tp.StartLine.Contains("(only: economy)"));
            var tx = CompanionReport.Parse("FAIL\nSTART t\nPASS a: 1\nFAIL exception: System.NullReferenceException\nEND FAIL (1 failure(s))\n");
            T("Tweaker exception line is FAIL", !CompanionReport.Verdict(tx).Pass && tx.Fails == 1);

            // Inconsistent results are FAIL
            T("END PASS with a FAIL line is FAIL", !CompanionReport.Verdict(CompanionReport.Parse("PASS\nPASS a: 1\nFAIL b: 2\nEND PASS (x)\n")).Pass);
            T("first line FAIL with END PASS is FAIL", !CompanionReport.Verdict(CompanionReport.Parse("FAIL\nPASS a: 1\nEND PASS (x)\n")).Pass);
            T("no PASS check is FAIL", CompanionReport.Verdict(CompanionReport.Parse("PASS\nSKIP a: n/a\nEND PASS (0 failure(s))\n")).Detail.Contains("no check passed"));
            T("no text is no result", CompanionReport.Parse(null) == null && !CompanionReport.Verdict(null).Pass);
            T("the head line alone is not counted as a check", CompanionReport.Parse("PASS\nEND PASS (0)\n").Passes == 0);

            // 0.1.68: the start line (the Tweaker writes its result file only at its end; rig run-20261204-114621)
            T("start line: the Tweaker's START line in LogOutput.log", CompanionReport.IsStartLine("[Info   :Crusader DE Tweaker] [SelfTest] START Crusader DE Tweaker 2.11.13 batch-mode self-test (only: engines)", cdt));
            T("start line: the Handicap driver's START line", CompanionReport.IsStartLine("[Info   :Crusader DE Handicap self-test] [SelfTest] START Crusader DE Handicap 1.3.9 windowless self-test (driver plugin 1.0.0; Script Extender 2.14.6)", hc));
            T("start line: another companion's or a plain line is not it", !CompanionReport.IsStartLine("[Info   :Crusader DE Tweaker] [SelfTest] START Crusader DE Tweaker 2.11.13", hc) && !CompanionReport.IsStartLine("[Info   :x] START Crusader DE Tweaker", cdt) && !CompanionReport.IsStartLine(null, cdt));

            // Quit hold
            T("quit hold: a companion quit is held while active", !CompanionReport.QuitAllowed(false, true));
            T("quit hold: the harness's own quit passes", CompanionReport.QuitAllowed(true, true));
            T("quit hold: inactive lets every quit through", CompanionReport.QuitAllowed(false, false));

            // Guard
            const string Id = "byz-20261204-110000-abcdef";
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            Func<string, string> getEnv = k => env.TryGetValue(k, out string v) ? v : null;
            Func<string, bool> exists = s => string.Equals(s, Dir, StringComparison.OrdinalIgnoreCase);
            foreach (string s in new[] { "H1", "T1" })
            {
                var d = SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", s.ToLowerInvariant() }, true, getEnv, exists, null);
                T($"guard: {s} is a batch scenario", d.Mode == GuardMode.Active && d.Scenario == s);
                T($"guard: {s} without batch refuses", SelfTestGuard.Decide(new[] { "game.exe", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", s }, false, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
                T($"guard: {s} with S5 opponents refuses", SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", s, "-byz-s5-opponents", "2" }, true, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            }
            Console.WriteLine($"CompanionReportTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok)
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} H1/T1: {name}");
        }
    }
}
