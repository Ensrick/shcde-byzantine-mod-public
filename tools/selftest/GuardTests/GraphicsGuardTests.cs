using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    /// <summary>Exercise the production guard's graphics opt-in without calling Win32 or the game.</summary>
    internal static class GraphicsGuardTests
    {
        private const string Dir = @"C:\work\graphics-run";
        private const string Id = "byz-20261019.graphics-1";
        private const string Token = "0123456789abcdef0123456789abcdef";
        private static int passed, failed;

        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            string desktop = Desktop(Id);
            Case("graphics S0 with exact thread desktop", Args("S0"), false, Env(desktop), () => desktop, GuardMode.Active, true);
            Case("graphics defaults to S0", Args(), false, Env(desktop), () => desktop, GuardMode.Active, true, true);
            Case("graphics scenario case normalizes", Args("s0"), false, Env(desktop), () => desktop, GuardMode.Active, true);
            var custom = Args("S0");
            custom.AddRange(new[] { SelfTestGuard.FlagDeadline, "600", SelfTestGuard.FlagStallMs, "250" });
            Case("graphics retains explicit timing", custom, false, Env(desktop), () => desktop, GuardMode.Active, true, deadline: 600, stall: 250);
            var upperFlag = Args("S0");
            upperFlag[upperFlag.IndexOf(SelfTestGuard.FlagGraphicsStartup)] = "-BYZ-GRAPHICS-STARTUP";
            Case("graphics flag follows ordinary case-insensitive flags", upperFlag, false, Env(desktop), () => desktop, GuardMode.Active, true);

            Case("graphics rejects actual batch mode", Args("S0"), true, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var batchToken = Args("S0"); batchToken.Add("-batchmode");
            Case("graphics rejects batch token even if reported nonbatch", batchToken, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var duplicate = Args("S0"); duplicate.Add(SelfTestGuard.FlagGraphicsStartup);
            Case("graphics flag occurs exactly once", duplicate, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            foreach (string scenario in new[] { "S1", "S2", "S3", "S4", "S9" })
                Case("graphics refuses scenario " + scenario, Args(scenario), false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);

            Case("desktop environment missing", Args("S0"), false, Env(null), ThrowDesktop, GuardMode.RefuseAndQuit);
            Case("desktop environment empty", Args("S0"), false, Env(""), ThrowDesktop, GuardMode.RefuseAndQuit);
            Case("default desktop refused", Args("S0"), false, Env("Default"), () => "Default", GuardMode.RefuseAndQuit);
            Case("unknown desktop refused", Args("S0"), false, Env("AnotherDesktop"), () => "AnotherDesktop", GuardMode.RefuseAndQuit);
            Case("different run's private desktop refused", Args("S0"), false, Env(Desktop("other-run")), () => Desktop("other-run"), GuardMode.RefuseAndQuit);
            Case("run case is exact", Args("S0"), false, Env(Desktop(Id.ToUpperInvariant())), () => Desktop(Id.ToUpperInvariant()), GuardMode.RefuseAndQuit);
            Case("desktop prefix case is exact", Args("S0"), false, Env(desktop.Replace("ByzSelfTest", "byzselftest")), () => desktop, GuardMode.RefuseAndQuit);
            Case("uppercase random suffix refused", Args("S0"), false, Env(desktop.Replace(Token, Token.ToUpperInvariant())), () => desktop, GuardMode.RefuseAndQuit);
            Case("short random suffix refused", Args("S0"), false, Env(desktop.Substring(0, desktop.Length - 1)), () => desktop, GuardMode.RefuseAndQuit);
            Case("long random suffix refused", Args("S0"), false, Env(desktop + "0"), () => desktop, GuardMode.RefuseAndQuit);
            Case("nonhex suffix refused", Args("S0"), false, Env(desktop.Substring(0, desktop.Length - 1) + "g"), () => desktop, GuardMode.RefuseAndQuit);
            Case("trailing newline refused", Args("S0"), false, Env(desktop + "\n"), () => desktop + "\n", GuardMode.RefuseAndQuit);
            Case("actual default desktop differs from claimed private desktop", Args("S0"), false, Env(desktop), () => "Default", GuardMode.RefuseAndQuit, queries: 1);
            Case("actual other private desktop differs", Args("S0"), false, Env(desktop), () => Desktop("other-run"), GuardMode.RefuseAndQuit, queries: 1);
            Case("actual name case mismatch refused", Args("S0"), false, Env(desktop), () => desktop.ToUpperInvariant(), GuardMode.RefuseAndQuit, queries: 1);
            Case("actual desktop unknown", Args("S0"), false, Env(desktop), () => null, GuardMode.RefuseAndQuit, queries: 1);
            Case("actual desktop empty", Args("S0"), false, Env(desktop), () => "", GuardMode.RefuseAndQuit, queries: 1);
            Case("desktop reader absent", Args("S0"), false, Env(desktop), null, GuardMode.RefuseAndQuit);
            Case("desktop adapter exception fails closed", Args("S0"), false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit, queries: 1);
            Case("desktop environment reader exception fails closed", Args("S0"), false, Env(desktop), () => desktop, GuardMode.RefuseAndQuit, envDesktopThrows: true);

            var noFlag = Args("S0"); noFlag.Remove(SelfTestGuard.FlagSelfTest); noFlag.Remove(Dir);
            Case("no selftest flag stays inert before desktop query", noFlag, false, Env(desktop), ThrowDesktop, GuardMode.Inactive);
            Case("null arguments stay inert before desktop query", null, false, Env(desktop), ThrowDesktop, GuardMode.Inactive);
            var missingGraphics = Args("S0"); missingGraphics.Remove(SelfTestGuard.FlagGraphicsStartup);
            Case("nonbatch missing graphics flag refuses without desktop query", missingGraphics, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var unknownFlag = new List<string>(missingGraphics) { "-byz-graphics-startups" };
            Case("similar graphics flag does not authorize nonbatch", unknownFlag, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            GuardDecision oldCaller = SelfTestGuard.Decide(missingGraphics.ToArray(), false,
                key => key == SelfTestGuard.EnvRun ? Id : desktop, _ => true);
            Check("existing four-argument caller still refuses nonbatch", oldCaller.Mode == GuardMode.RefuseAndQuit && !oldCaller.GraphicsStartup && oldCaller.DesktopName == null);
            GuardDecision noAdapter = SelfTestGuard.Decide(Args("S0").ToArray(), false,
                key => key == SelfTestGuard.EnvRun ? Id : desktop, _ => true);
            Check("four-argument caller cannot authorize graphics without identity adapter", noAdapter.Mode == GuardMode.RefuseAndQuit && !noAdapter.GraphicsStartup && noAdapter.DesktopName == null);
            foreach (string scenario in new[] { "S0", "S1", "S2" })
            {
                var batch = Args(scenario); batch.Remove(SelfTestGuard.FlagGraphicsStartup);
                Case("ordinary batch " + scenario + " does not query desktop", batch, true, Env(null), ThrowDesktop, GuardMode.Active);
            }

            var noRun = Env(desktop); noRun.Remove(SelfTestGuard.EnvRun);
            Case("graphics still requires run environment", Args("S0"), false, noRun, ThrowDesktop, GuardMode.RefuseAndQuit);
            var wrongRun = Env(desktop); wrongRun[SelfTestGuard.EnvRun] = "other-run";
            Case("graphics still requires matching run environment", Args("S0"), false, wrongRun, ThrowDesktop, GuardMode.RefuseAndQuit);
            var newlineRun = Args("S0"); newlineRun[newlineRun.IndexOf(Id)] = Id + "\n";
            var newlineEnv = Env(Desktop(Id + "\n")); newlineEnv[SelfTestGuard.EnvRun] = Id + "\n";
            Case("graphics run id rejects final newline accepted by legacy dollar anchor", newlineRun, false, newlineEnv, ThrowDesktop, GuardMode.RefuseAndQuit);
            Case("graphics still requires existing run folder", Args("S0"), false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit, directoryExists: false);
            var badDir = Args("S0"); badDir[badDir.IndexOf(Dir)] = "relative/run";
            Case("graphics still requires absolute run folder", badDir, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var badDeadline = Args("S0"); badDeadline.AddRange(new[] { SelfTestGuard.FlagDeadline, "59" });
            Case("graphics still validates deadline", badDeadline, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var badStall = Args("S0"); badStall.AddRange(new[] { SelfTestGuard.FlagStallMs, "5001" });
            Case("graphics still validates stall bound", badStall, false, Env(desktop), ThrowDesktop, GuardMode.RefuseAndQuit);
            var regexId = Args("S0"); regexId[regexId.IndexOf(Id)] = "run.1";
            var regexEnv = Env(Desktop("runX1")); regexEnv[SelfTestGuard.EnvRun] = "run.1";
            Case("run-id punctuation is literal in desktop name", regexId, false, regexEnv, () => Desktop("runX1"), GuardMode.RefuseAndQuit);
            regexEnv[SelfTestGuard.EnvDesktop] = Desktop("run.1");
            Case("valid punctuated run id is accepted exactly", regexId, false, regexEnv, () => Desktop("run.1"), GuardMode.Active, true);

            Console.WriteLine($"GraphicsGuardTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }

        private static string Desktop(string run) => "ByzSelfTest-" + run + "-" + Token;
        private static string ThrowDesktop() => throw new InvalidOperationException("desktop unavailable");
        private static Dictionary<string, string> Env(string desktop)
        {
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            if (desktop != null) env[SelfTestGuard.EnvDesktop] = desktop;
            return env;
        }
        private static List<string> Args(string scenario = null)
        {
            var args = new List<string> { "game.exe", SelfTestGuard.FlagSelfTest, Dir, SelfTestGuard.FlagRun, Id, SelfTestGuard.FlagGraphicsStartup };
            if (scenario != null) args.AddRange(new[] { SelfTestGuard.FlagScenario, scenario });
            return args;
        }
        private static void Case(string name, List<string> args, bool batch, Dictionary<string, string> env,
            Func<string> desktop, GuardMode expected, bool graphics = false, bool defaulted = false,
            int deadline = SelfTestGuard.DefaultDeadlineSeconds, int stall = SelfTestGuard.DefaultStallMs,
            bool directoryExists = true, bool envDesktopThrows = false, int queries = 0)
        {
            int desktopQueries = 0;
            Func<string> reader = desktop == null ? (Func<string>)null : () => { desktopQueries++; return desktop(); };
            GuardDecision result = SelfTestGuard.Decide(args?.ToArray(), batch,
                key => envDesktopThrows && key == SelfTestGuard.EnvDesktop
                    ? throw new InvalidOperationException("environment unavailable")
                    : env.TryGetValue(key, out string value) ? value : null,
                _ => directoryExists, reader);
            bool ok = result.Mode == expected && desktopQueries == (graphics ? 1 : queries);
            if (expected == GuardMode.Active)
                ok &= result.GraphicsStartup == graphics && result.Scenario == (graphics ? "S0" : Scenario(args)) &&
                    result.ScenarioDefaulted == defaulted && result.DeadlineSeconds == deadline && result.StallMs == stall &&
                    result.DesktopName == (graphics ? env[SelfTestGuard.EnvDesktop] : null);
            else
                ok &= !result.GraphicsStartup && result.DesktopName == null && result.RunId == null && result.RunDir == null && result.Scenario == null;
            Check(name, ok, result.ToString());
        }
        private static string Scenario(List<string> args)
        {
            int index = args.IndexOf(SelfTestGuard.FlagScenario);
            return index < 0 ? "S0" : args[index + 1].ToUpperInvariant();
        }
        private static void Check(string name, bool ok, string detail = "")
        {
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} GRAPHICS {name}{(detail.Length == 0 ? "" : ": " + detail)}");
        }
    }
}
