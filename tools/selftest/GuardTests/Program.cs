// tools/selftest/GuardTests/Program.cs
//
// PURPOSE: Offline proof of the self-test plugin's activation guard (runtime/selftest/src/SelfTestGuard.cs):
//          every case below is a command line + batch-mode flag + environment + "does the run folder exist",
//          and the decision the plugin must take; then S2's pure rules (S2AnalysisTests.cs), the known-issue matcher
//          (KnownIssuesTests.cs) and the placement-preview verdict (GhostVerdictTests.cs). Exit 0 when every case
//          matches, 1 otherwise.
//
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class Program
    {
        private const string Dir = @"C:\work\run-1";
        private const string Id = "byz-20261012-1";

        private static int _failed, _passed;

        private static int Main()
        {
            string exe = "Stronghold Crusader Definitive Edition.exe";
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            var noEnv = new Dictionary<string, string>();
            var otherEnv = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = "byz-20261012-2" };

            // Inactive: no flag at all, whatever else is there.
            Case("normal launch", new[] { exe }, true, env, GuardMode.Inactive);
            Case("normal windowed launch", new[] { exe, "-popupwindow" }, false, env, GuardMode.Inactive);
            Case("run id and scenario without the flag", new[] { exe, "-batchmode", "-byz-run", Id, "-byz-scenario", "S1" }, true, env, GuardMode.Inactive);
            Case("similar but different flag", new[] { exe, "-batchmode", "-byz-selftests", Dir, "-byz-run", Id }, true, env, GuardMode.Inactive);
            Case("null args", null, true, env, GuardMode.Inactive);

            // RefuseAndQuit: the flag without batch mode.
            Case("flag without -batchmode", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id }, false, env, GuardMode.RefuseAndQuit);
            Case("upper-case flag without -batchmode", new[] { exe, "-BYZ-SELFTEST", Dir, "-byz-run", Id }, false, env, GuardMode.RefuseAndQuit);

            // RefuseAndQuit: batch mode but not authorized or malformed.
            Case("missing run folder value", new[] { exe, "-batchmode", "-byz-selftest" }, true, env, GuardMode.RefuseAndQuit);
            Case("run folder value is a flag", new[] { exe, "-batchmode", "-byz-selftest", "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("relative run folder", new[] { exe, "-batchmode", "-byz-selftest", @"_work\run", "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("drive-relative run folder", new[] { exe, "-batchmode", "-byz-selftest", @"C:work\run", "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("run folder does not exist", new[] { exe, "-batchmode", "-byz-selftest", @"C:\work\missing", "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("flag twice", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-selftest", Dir, "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("no -byz-run", new[] { exe, "-batchmode", "-byz-selftest", Dir }, true, env, GuardMode.RefuseAndQuit);
            Case("-byz-run twice", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit);
            Case("-byz-run without value", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run" }, true, env, GuardMode.RefuseAndQuit);
            Case("invalid run id", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", "../x" }, true, env, GuardMode.RefuseAndQuit);
            Case("run id too long", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", new string('a', 65) }, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = new string('a', 65) }, GuardMode.RefuseAndQuit);
            Case("environment variable missing", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, noEnv, GuardMode.RefuseAndQuit);
            Case("environment variable of another run", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, otherEnv, GuardMode.RefuseAndQuit);
            Case("environment variable differs in case", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id.ToUpperInvariant() }, GuardMode.RefuseAndQuit);
            Case("unknown scenario", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S9" }, true, env, GuardMode.RefuseAndQuit);
            Case("S3 without -batchmode", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S3" }, false, env, GuardMode.RefuseAndQuit);
            Case("S2 without -batchmode", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S2" }, false, env, GuardMode.RefuseAndQuit);
            Case("scenario without value", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario" }, true, env, GuardMode.RefuseAndQuit);
            Case("scenario twice", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S0", "-byz-scenario", "S1" }, true, env, GuardMode.RefuseAndQuit);
            Case("deadline not a number", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-deadline", "5m" }, true, env, GuardMode.RefuseAndQuit);
            Case("deadline too short", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-deadline", "59" }, true, env, GuardMode.RefuseAndQuit);
            Case("deadline too long", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-deadline", "3601" }, true, env, GuardMode.RefuseAndQuit);
            Case("deadline negative", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-deadline", "-400" }, true, env, GuardMode.RefuseAndQuit);
            Case("deadline twice", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-deadline", "400", "-byz-deadline", "500" }, true, env, GuardMode.RefuseAndQuit);
            Case("stall limit not a number", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "1e2" }, true, env, GuardMode.RefuseAndQuit);
            Case("stall limit too small", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "19" }, true, env, GuardMode.RefuseAndQuit);
            Case("stall limit too large", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "5001" }, true, env, GuardMode.RefuseAndQuit);
            Case("stall limit twice", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "100", "-byz-stall-ms", "250" }, true, env, GuardMode.RefuseAndQuit);
            Case("stall limit without value", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms" }, true, env, GuardMode.RefuseAndQuit);
            Case("environment reader throws", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, null, GuardMode.RefuseAndQuit, envThrows: true);
            Case("directory check throws", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, env, GuardMode.RefuseAndQuit, dirThrows: true);

            // Active.
            Case("runner command line, S1", new[] { exe, "-batchmode", "-nosound", "-silent-crashes", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S1", "-byz-deadline", "390", "-byz-stall-ms", "100", "-logFile", Dir + @"\unity.log" }, true, env, GuardMode.Active, expectScenario: "S1", expectDeadline: 390);
            Case("runner command line, S2", new[] { exe, "-batchmode", "-nosound", "-silent-crashes", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S2", "-byz-deadline", "810", "-byz-stall-ms", "100", "-logFile", Dir + @"\unity.log" }, true, env, GuardMode.Active, expectScenario: "S2", expectDeadline: 810);
            Case("runner command line, S3", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S3", "-byz-deadline", "810" }, true, env, GuardMode.Active, expectScenario: "S3", expectDeadline: 810);
            Case("scenario s3 letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s3" }, true, env, GuardMode.Active, expectScenario: "S3");
            Case("scenario s2 letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s2" }, true, env, GuardMode.Active, expectScenario: "S2");
            Case("stall limit set", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "250" }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, expectStallMs: 250);
            Case("scenario defaults to S0", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true);
            Case("scenario letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s0" }, true, env, GuardMode.Active, expectScenario: "S0");
            Case("UNC run folder", new[] { exe, "-batchmode", "-byz-selftest", @"\\server\share\run", "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, dirExists: _ => true);
            Case("forward-slash run folder", new[] { exe, "-batchmode", "-byz-selftest", "C:/work/run-1", "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, dirExists: _ => true);

            Console.WriteLine($"GuardTests: {_passed} PASS, {_failed} FAIL");
            var (s2Passed, s2Failed) = S2AnalysisTests.Run();
            var (knownPassed, knownFailed) = KnownIssuesTests.Run();
            var (ghostPassed, ghostFailed) = GhostVerdictTests.Run();
            var (graphicsGuardPassed, graphicsGuardFailed) = GraphicsGuardTests.Run();
            var (graphicsPassed, graphicsFailed) = GraphicsStartupTests.Run();
            var (viewModelPassed, viewModelFailed) = ViewModelReadinessTests.Run();
            var (rolloverPassed, rolloverFailed) = RolloverFieldWitnessTests.Run();
            var (s3Passed, s3Failed) = S3FixturePlanTests.Run();
            Console.WriteLine($"All: {_passed + s2Passed + knownPassed + ghostPassed + graphicsGuardPassed + graphicsPassed + viewModelPassed + rolloverPassed + s3Passed} PASS, {_failed + s2Failed + knownFailed + ghostFailed + graphicsGuardFailed + graphicsFailed + viewModelFailed + rolloverFailed + s3Failed} FAIL");
            return _failed == 0 && s2Failed == 0 && knownFailed == 0 && ghostFailed == 0 && graphicsGuardFailed == 0 && graphicsFailed == 0 && viewModelFailed == 0 && rolloverFailed == 0 && s3Failed == 0 ? 0 : 1;
        }

        private static void Case(string name, string[] args, bool batch, Dictionary<string, string> env, GuardMode expect,
            string expectScenario = null, bool expectDefaulted = false, bool envThrows = false, bool dirThrows = false, Func<string, bool> dirExists = null,
            int expectDeadline = SelfTestGuard.DefaultDeadlineSeconds, int expectStallMs = SelfTestGuard.DefaultStallMs)
        {
            Func<string, string> getEnv = envThrows
                ? new Func<string, string>(_ => throw new InvalidOperationException("environment unavailable"))
                : (k => env != null && env.TryGetValue(k, out string v) ? v : null);
            Func<string, bool> exists = dirThrows
                ? new Func<string, bool>(_ => throw new UnauthorizedAccessException("denied"))
                : dirExists ?? (p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase));
            GuardDecision d = SelfTestGuard.Decide(args, batch, getEnv, exists);
            bool ok = d.Mode == expect;
            if (ok && expect == GuardMode.Active)
            {
                ok = d.RunId != null && d.RunDir != null && (expectScenario == null || d.Scenario == expectScenario) && d.ScenarioDefaulted == expectDefaulted
                     && d.DeadlineSeconds == expectDeadline && d.StallMs == expectStallMs;
            }
            if (ok && expect != GuardMode.Active) ok = d.RunId == null && d.Scenario == null;   // nothing leaks out of a refused/inactive decision
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {name}: {d}");
        }
    }
}
