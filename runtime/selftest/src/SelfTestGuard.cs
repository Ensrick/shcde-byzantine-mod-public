// runtime/selftest/src/SelfTestGuard.cs
//
// PURPOSE: The activation guard of the test-only plugin byzantine.selftest, as a pure function of the
//          command line, Application.isBatchMode, the environment and the file system, so it can be
//          unit-tested off the game (tools/selftest/GuardTests compiles this same file).
//
// RULES (tools/selftest/README.md "Guard"):
//   - No -byz-selftest flag (any letter case): Inactive. The plugin's Awake returns at once and hooks
//     nothing, whatever other -byz-* flags are present.
//   - The flag without -batchmode (a window could exist): RefuseAndQuit (log an error, quit at once).
//   - The flag in batch mode is Active only when ALL of these hold; otherwise RefuseAndQuit (a batch
//     game that was meant to be a self-test but is not authorized must not run on silently):
//       -byz-selftest <runDir>  exactly once; <runDir> a fully qualified existing folder;
//       -byz-run <id>           exactly once; <id> 1-64 of [A-Za-z0-9_.-], starting alphanumeric;
//       environment BYZ_SELFTEST_RUN equals <id> exactly (set only by tools/selftest/run_headless.ps1);
//       -byz-scenario <S>       at most once; S0, S1 or S2 (any case); absent means S0;
//       -byz-deadline <s>       at most once; whole seconds 60-3600 after the plugin arms; absent means 400
//                               (the runner passes its timeout minus a margin, so the result is written first);
//       -byz-stall-ms <ms>      at most once; whole milliseconds 20-5000, the S1 PERF-02 frame/call limit; absent
//                               means 100 (PERF-02 acceptance item 3 and CONVENTIONS.md 9.8 propose 100 ms).
//
// IMPORTANT FOR AI AGENTS: keep this file free of Unity, BepInEx and game references.
//
using System;
using System.Text.RegularExpressions;

namespace ByzantineSelfTest
{
    internal enum GuardMode
    {
        Inactive,
        RefuseAndQuit,
        Active,
    }

    internal sealed class GuardDecision
    {
        public GuardMode Mode;
        public string Reason;
        public string RunDir;
        public string RunId;
        public string Scenario;
        public bool ScenarioDefaulted;
        public int DeadlineSeconds;
        public int StallMs;

        public override string ToString() =>
            $"{Mode}: {Reason} (runDir={RunDir ?? "-"}, run={RunId ?? "-"}, scenario={Scenario ?? "-"}{(ScenarioDefaulted ? " default" : "")}, deadline={DeadlineSeconds}s, stall={StallMs}ms)";
    }

    internal static class SelfTestGuard
    {
        public const string FlagSelfTest = "-byz-selftest";
        public const string FlagRun = "-byz-run";
        public const string FlagScenario = "-byz-scenario";
        public const string FlagDeadline = "-byz-deadline";
        public const string FlagStallMs = "-byz-stall-ms";
        public const int DefaultDeadlineSeconds = 400;
        public const int DefaultStallMs = 100;
        public const string EnvRun = "BYZ_SELFTEST_RUN";
        public static readonly string[] Scenarios = { "S0", "S1", "S2" };

        private static readonly Regex RunIdPattern = new Regex("^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$", RegexOptions.CultureInvariant);
        private static readonly Regex QualifiedPath = new Regex(@"^(?:[A-Za-z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+)", RegexOptions.CultureInvariant);

        public static GuardDecision Decide(string[] args, bool isBatchMode, Func<string, string> getEnvironment, Func<string, bool> directoryExists)
        {
            args = args ?? new string[0];
            int flag = Count(args, FlagSelfTest, out int flagAt);
            if (flag == 0)
                return Inactive("no " + FlagSelfTest + " flag");
            if (!isBatchMode)
                return Refuse(FlagSelfTest + " is present but the game is not in -batchmode (a window could exist)");
            if (flag > 1)
                return Refuse(FlagSelfTest + " is given " + flag + " times");

            string runDir = ValueAfter(args, flagAt);
            if (runDir == null)
                return Refuse(FlagSelfTest + " has no run folder value");
            if (!QualifiedPath.IsMatch(runDir))
                return Refuse("the run folder '" + runDir + "' is not a fully qualified path");
            bool exists;
            try { exists = directoryExists != null && directoryExists(runDir); }
            catch (Exception ex) { return Refuse("the run folder '" + runDir + "' cannot be checked: " + ex.Message); }
            if (!exists)
                return Refuse("the run folder '" + runDir + "' does not exist (the runner creates it before the launch)");

            int runs = Count(args, FlagRun, out int runAt);
            if (runs != 1)
                return Refuse(FlagRun + " must be given exactly once (found " + runs + ")");
            string runId = ValueAfter(args, runAt);
            if (runId == null || !RunIdPattern.IsMatch(runId))
                return Refuse(FlagRun + " value '" + (runId ?? "") + "' is not a valid run id");

            string env;
            try { env = getEnvironment?.Invoke(EnvRun); }
            catch (Exception ex) { return Refuse(EnvRun + " cannot be read: " + ex.Message); }
            if (env == null)
                return Refuse(EnvRun + " is not set (only tools/selftest/run_headless.ps1 sets it)");
            if (!string.Equals(env, runId, StringComparison.Ordinal))
                return Refuse(EnvRun + " does not equal the " + FlagRun + " value");

            int scenarios = Count(args, FlagScenario, out int scenarioAt);
            string scenario = "S0";
            bool defaulted = true;
            if (scenarios > 1)
                return Refuse(FlagScenario + " is given " + scenarios + " times");
            if (scenarios == 1)
            {
                string value = ValueAfter(args, scenarioAt);
                string match = value == null ? null : Array.Find(Scenarios, s => string.Equals(s, value, StringComparison.OrdinalIgnoreCase));
                if (match == null)
                    return Refuse(FlagScenario + " value '" + (value ?? "") + "' is not one of " + string.Join(", ", Scenarios));
                scenario = match;
                defaulted = false;
            }

            int deadlines = Count(args, FlagDeadline, out int deadlineAt);
            int deadline = DefaultDeadlineSeconds;
            if (deadlines > 1)
                return Refuse(FlagDeadline + " is given " + deadlines + " times");
            if (deadlines == 1)
            {
                string value = ValueAfter(args, deadlineAt);
                if (value == null || !int.TryParse(value, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out deadline) || deadline < 60 || deadline > 3600)
                    return Refuse(FlagDeadline + " value '" + (value ?? "") + "' is not whole seconds between 60 and 3600");
            }

            int stalls = Count(args, FlagStallMs, out int stallAt);
            int stallMs = DefaultStallMs;
            if (stalls > 1)
                return Refuse(FlagStallMs + " is given " + stalls + " times");
            if (stalls == 1)
            {
                string value = ValueAfter(args, stallAt);
                if (value == null || !int.TryParse(value, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out stallMs) || stallMs < 20 || stallMs > 5000)
                    return Refuse(FlagStallMs + " value '" + (value ?? "") + "' is not whole milliseconds between 20 and 5000");
            }

            return new GuardDecision
            {
                Mode = GuardMode.Active,
                Reason = "batch mode, run folder exists, run id matches " + EnvRun,
                RunDir = runDir,
                RunId = runId,
                Scenario = scenario,
                ScenarioDefaulted = defaulted,
                DeadlineSeconds = deadline,
                StallMs = stallMs,
            };
        }

        private static int Count(string[] args, string flag, out int lastIndex)
        {
            int n = 0;
            lastIndex = -1;
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], flag, StringComparison.OrdinalIgnoreCase))
                {
                    n++;
                    lastIndex = i;
                }
            }
            return n;
        }

        /// <summary>The argument after <paramref name="index"/>, or null when it is missing, empty or another flag.</summary>
        private static string ValueAfter(string[] args, int index)
        {
            if (index < 0 || index + 1 >= args.Length) return null;
            string v = args[index + 1];
            if (string.IsNullOrWhiteSpace(v) || v.StartsWith("-", StringComparison.Ordinal)) return null;
            return v;
        }

        private static GuardDecision Inactive(string reason) => new GuardDecision { Mode = GuardMode.Inactive, Reason = reason };

        private static GuardDecision Refuse(string reason) => new GuardDecision { Mode = GuardMode.RefuseAndQuit, Reason = reason };
    }
}
