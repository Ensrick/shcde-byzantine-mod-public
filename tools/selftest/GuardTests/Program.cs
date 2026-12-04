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
            if (Environment.GetEnvironmentVariable("S5_ACCOUNT_ONLY") == "true")
            {
                var result = S5StressTests.RunAccount();
                Console.WriteLine($"Targeted S5Account: {result.Passed} PASS, {result.Failed} FAIL");
                return result.Failed == 0 ? 0 : 1;
            }
            // Optional focused entry; ordinary runs continue through every existing suite.
            if(Environment.GetEnvironmentVariable("ART_FRAME_DRIVER_ONLY")=="true")
            {
                var result=DriverIntervalTests.Run();
                Console.WriteLine($"Targeted DriverIntervals: {result.Passed} PASS, {result.Failed} FAIL");
                return result.Failed==0?0:1;
            }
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

            Case("S4 without batch", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S4" }, false, env, GuardMode.RefuseAndQuit);
            Case("S4 wrong run token", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S4" }, true, otherEnv, GuardMode.RefuseAndQuit);
            // Active.
            Case("runner command line, S1", new[] { exe, "-batchmode", "-nosound", "-silent-crashes", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S1", "-byz-deadline", "390", "-byz-stall-ms", "100", "-logFile", Dir + @"\unity.log" }, true, env, GuardMode.Active, expectScenario: "S1", expectDeadline: 390);
            Case("runner command line, S2", new[] { exe, "-batchmode", "-nosound", "-silent-crashes", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S2", "-byz-deadline", "810", "-byz-stall-ms", "100", "-logFile", Dir + @"\unity.log" }, true, env, GuardMode.Active, expectScenario: "S2", expectDeadline: 810);
            Case("runner command line, S3", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S3", "-byz-deadline", "810" }, true, env, GuardMode.Active, expectScenario: "S3", expectDeadline: 810);
            Case("S4 default resource run", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S4", "-byz-deadline", "390" }, true, env, GuardMode.Active, expectScenario: "S4", expectDeadline: 390);
            Case("scenario s4 normalized", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s4" }, true, env, GuardMode.Active, expectScenario: "S4");
            Case("scenario s3 letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s3" }, true, env, GuardMode.Active, expectScenario: "S3");
            Case("scenario s2 letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s2" }, true, env, GuardMode.Active, expectScenario: "S2");
            Case("stall limit set", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-stall-ms", "250" }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, expectStallMs: 250);
            Case("scenario defaults to S0", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true);
            // N1 (naval movement fixture handoff): batch only, no S5 or graphics options.
            Case("N1 batch", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "N1", "-naval-movement-test", "-naval-test-result", Dir + @"\naval-result.txt" }, true, env, GuardMode.Active, expectScenario: "N1");
            Case("scenario n1 normalized", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "n1" }, true, env, GuardMode.Active, expectScenario: "N1");
            Case("N1 without batch", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "N1" }, false, env, GuardMode.RefuseAndQuit);
            Case("N1 with S5 opponents", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "N1", "-byz-s5-opponents", "2" }, true, env, GuardMode.RefuseAndQuit);
            Case("N1 graphics startup", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "N1", "-byz-graphics-startup" }, false, env, GuardMode.RefuseAndQuit);
            Case("N1 wrong run token", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "N1" }, true, otherEnv, GuardMode.RefuseAndQuit);
            Case("scenario letter case normalised", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s0" }, true, env, GuardMode.Active, expectScenario: "S0");
            Case("UNC run folder", new[] { exe, "-batchmode", "-byz-selftest", @"\\server\share\run", "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, dirExists: _ => true);
            Case("forward-slash run folder", new[] { exe, "-batchmode", "-byz-selftest", "C:/work/run-1", "-byz-run", Id }, true, env, GuardMode.Active, expectScenario: "S0", expectDefaulted: true, dirExists: _ => true);

            // The native cadence observer requires a second exact-run opt-in after ordinary activation.
            var cadenceEnv = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = Id };
            var cadenceArgs = new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S2" };
            Case("S2 cadence absent is off", cadenceArgs, true, env, GuardMode.Active, expectScenario: "S2");
            Case("S2 cadence empty is off", cadenceArgs, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = "" }, GuardMode.Active, expectScenario: "S2");
            Case("S2 cadence exact run opt-in", cadenceArgs, true, cadenceEnv, GuardMode.Active, expectScenario: "S2", expectS2CadenceObserver: true);
            Case("S2 cadence normalized scenario", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "s2" }, true, cadenceEnv, GuardMode.Active, expectScenario: "S2", expectS2CadenceObserver: true);
            Case("S2 cadence wrong run refuses", cadenceArgs, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = Id + "-other" }, GuardMode.RefuseAndQuit);
            Case("S2 cadence run comparison is ordinal", cadenceArgs, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = Id.ToUpperInvariant() }, GuardMode.RefuseAndQuit);
            Case("S2 cadence whitespace is not off", cadenceArgs, true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = " " }, GuardMode.RefuseAndQuit);
            Case("S2 cadence does not replace ordinary authorization", cadenceArgs, true, new Dictionary<string, string> { [SelfTestGuard.EnvS2CadenceRun] = Id }, GuardMode.RefuseAndQuit);
            Case("S2 cadence S0 refuses", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S0" }, true, cadenceEnv, GuardMode.RefuseAndQuit);
            Case("S2 cadence S1 refuses", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S1" }, true, cadenceEnv, GuardMode.RefuseAndQuit);
            Case("S2 cadence S4 refuses", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S4" }, true, cadenceEnv, GuardMode.RefuseAndQuit);
            Case("S2 cadence S3 refuses", new[] { exe, "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S3" }, true, cadenceEnv, GuardMode.RefuseAndQuit);
            Case("S2 cadence nonbatch S2 refuses", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S2" }, false, cadenceEnv, GuardMode.RefuseAndQuit);
            const string desktop = "ByzSelfTest-" + Id + "-0123456789abcdef0123456789abcdef";
            var cadenceGraphicsEnv = new Dictionary<string, string>(cadenceEnv) { [SelfTestGuard.EnvDesktop] = desktop };
            Case("S2 cadence otherwise-valid graphics refuses", new[] { exe, "-byz-selftest", Dir, "-byz-run", Id, "-byz-graphics-startup", "-byz-scenario", "S0" }, false, cadenceGraphicsEnv, GuardMode.RefuseAndQuit, currentDesktopName: () => desktop);
            Case("S2 cadence token without harness is inactive", new[] { exe, "-batchmode", "-byz-run", Id, "-byz-scenario", "S2" }, true, cadenceEnv, GuardMode.Inactive);
            Case("S2 cadence inactive does not read environment", new[] { exe }, true, null, GuardMode.Inactive, envThrows: true);

            Console.WriteLine($"GuardTests: {_passed} PASS, {_failed} FAIL");
            var (s2Passed, s2Failed) = S2AnalysisTests.Run();
            var (knownPassed, knownFailed) = KnownIssuesTests.Run();
            var (ghostPassed, ghostFailed) = GhostVerdictTests.Run();
            var (graphicsGuardPassed, graphicsGuardFailed) = GraphicsGuardTests.Run();
            var (graphicsPassed, graphicsFailed) = GraphicsStartupTests.Run();
            var (viewModelPassed, viewModelFailed) = ViewModelReadinessTests.Run();
            var (rolloverPassed, rolloverFailed) = RolloverFieldWitnessTests.Run();
            var (s3Passed, s3Failed) = S3FixturePlanTests.Run();
            var (preparedPassed, preparedFailed) = S2PreparedStubQualifierTests.Run();
            var (cadencePassed, cadenceFailed) = S2CadenceAnalysisTests.Run();
            var (driverPassed, driverFailed) = DriverIntervalTests.Run();
            _passed += driverPassed; _failed += driverFailed;
            var (s4Passed, s4Failed) = S4GarrisonEditorTests.Run();
            _passed += s4Passed; _failed += s4Failed;
            var (s5Passed, s5Failed) = S5StressTests.Run();
            _passed += s5Passed; _failed += s5Failed;
            var (perfPassed, perfFailed) = Perf02GcTests.Run();
            _passed += perfPassed; _failed += perfFailed;
            var (navalPassed, navalFailed) = NavalFixtureReportTests.Run();
            _passed += navalPassed; _failed += navalFailed;
            var (cargoPassed, cargoFailed) = S3CargoTests.Run();
            _passed += cargoPassed; _failed += cargoFailed;
            var (l1Passed, l1Failed) = L1ReportTests.Run();
            _passed += l1Passed; _failed += l1Failed;
            var (m1Passed, m1Failed) = M1MapperTests.Run();
            _passed += m1Passed; _failed += m1Failed;
            var (companionPassed, companionFailed) = CompanionReportTests.Run();
            _passed += companionPassed; _failed += companionFailed;
            Console.WriteLine($"All: {_passed + s2Passed + knownPassed + ghostPassed + graphicsGuardPassed + graphicsPassed + viewModelPassed + rolloverPassed + s3Passed + preparedPassed + cadencePassed} PASS, {_failed + s2Failed + knownFailed + ghostFailed + graphicsGuardFailed + graphicsFailed + viewModelFailed + rolloverFailed + s3Failed + preparedFailed + cadenceFailed} FAIL");
            return _failed == 0 && s2Failed == 0 && knownFailed == 0 && ghostFailed == 0 && graphicsGuardFailed == 0 && graphicsFailed == 0 && viewModelFailed == 0 && rolloverFailed == 0 && s3Failed == 0 && preparedFailed == 0 && cadenceFailed == 0 ? 0 : 1;
        }

        private static void Case(string name, string[] args, bool batch, Dictionary<string, string> env, GuardMode expect,
            string expectScenario = null, bool expectDefaulted = false, bool envThrows = false, bool dirThrows = false, Func<string, bool> dirExists = null,
            int expectDeadline = SelfTestGuard.DefaultDeadlineSeconds, int expectStallMs = SelfTestGuard.DefaultStallMs,
            bool expectS2CadenceObserver = false, Func<string> currentDesktopName = null)
        {
            Func<string, string> getEnv = envThrows
                ? new Func<string, string>(_ => throw new InvalidOperationException("environment unavailable"))
                : (k => env != null && env.TryGetValue(k, out string v) ? v : null);
            Func<string, bool> exists = dirThrows
                ? new Func<string, bool>(_ => throw new UnauthorizedAccessException("denied"))
                : dirExists ?? (p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase));
            GuardDecision d = SelfTestGuard.Decide(args, batch, getEnv, exists, currentDesktopName);
            bool ok = d.Mode == expect && d.S2CadenceObserver == expectS2CadenceObserver;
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

    // Source-modeled scalar packets exercise the actual analysis; these checks make no native-engine claim.
    internal static class S2CadenceAnalysisTests
    {
        private static int _passed, _failed;

        internal static (int Passed, int Failed) Run()
        {
            var packets = Packets();
            var r = Analyze(packets);
            T("equal elapsed waits; greater elapsed is eligible", r.Complete && r.Wait == 1 && r.Eligible == 1 &&
                r.Mismatches == 0 && r.CounterGaps == 0 && r.ConstantInputs && r.Signature == "2/2/1/2/2", r);

            packets = Packets();
            packets[0].Current = -1; packets[0].Prior = -6;
            packets[1].Current = 0; packets[1].Prior = -6;
            r = Analyze(packets);
            T("uint32 current-counter wrap remains contiguous", r.Complete && r.CounterGaps == 0 &&
                r.Mismatches == 0 && r.Wait == 1 && r.Eligible == 1, r);

            packets = Packets(); packets[0].Threshold = 6;
            r = Analyze(packets);
            T("native threshold/model mismatch is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);
            packets = Packets(); packets[1].Elapsed = 7;
            r = Analyze(packets);
            T("native elapsed/model mismatch is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);

            packets = Packets(); packets[1].UnitId = 42;
            r = Analyze(packets);
            T("wrong unit identity is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);
            packets = Packets(); packets[1].Global = 101;
            r = Analyze(packets);
            T("wrong global identity is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);
            packets = Packets(); packets[1].Leg = 3;
            r = Analyze(packets);
            T("wrong leg identity is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);
            packets = Packets(); packets[1].Generation = 8;
            r = Analyze(packets);
            T("wrong generation is incomplete", !r.Complete && r.Mismatches == 1 && r.CounterGaps == 0, r);

            packets = Packets(); packets[1].Current = 102; packets[1].Elapsed = 7;
            r = Analyze(packets);
            T("current-counter gap is incomplete", !r.Complete && r.CounterGaps == 1 && r.Mismatches == 0, r);
            packets = Packets(); packets[1].Sequence = 10;
            r = Analyze(packets);
            T("nonincreasing packet sequence is incomplete", !r.Complete && r.CounterGaps == 1 && r.Mismatches == 0, r);

            r = Analyze(Packets(), faults: 1);
            T("observer fault is incomplete", !r.Complete && r.Faults == 1 && r.Mismatches == 0 && r.CounterGaps == 0, r);
            r = Analyze(Packets(), overflow: true);
            T("overflow is incomplete", !r.Complete && r.Overflow && r.Mismatches == 0 && r.CounterGaps == 0, r);
            r = Analyze(Packets(), exported: false);
            T("unexported observations are incomplete", !r.Complete && !r.Exported && r.Mismatches == 0 && r.CounterGaps == 0, r);
            r = Analyze(Array.Empty<S2CadencePacket>());
            T("missing observations are incomplete", !r.Complete && r.Count == 0, r);
            r = Analyze(new[] { Packets()[0] });
            T("one observation is incomplete", !r.Complete && r.Count == 1, r);

            Console.WriteLine($"S2CadenceAnalysisTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static S2CadencePacket[] Packets()
        {
            var first = new S2CadencePacket
            {
                Sequence = 10, UnitId = 41, Global = 100, Leg = 2, Generation = 7,
                D348 = 2, Delay = 2, Bonus = 1, PathTerm = 2, Walk408 = 2,
                Current = 100, Prior = 95, Threshold = 5, Elapsed = 5,
            };
            var second = first;
            second.Sequence = 11; second.Current = 101; second.Elapsed = 6;
            return new[] { first, second };
        }

        private static S2CadenceLegResult Analyze(S2CadencePacket[] packets, bool overflow = false, int faults = 0, bool exported = true) =>
            S2CadenceAnalysis.Leg(packets, 0, packets.Length, 41, 100, 2, 7, overflow, faults, exported);

        private static void T(string name, bool ok, S2CadenceLegResult result)
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S2 cadence {name}: {result.Detail}");
        }
    }
}
