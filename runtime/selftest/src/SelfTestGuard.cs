// runtime/selftest/src/SelfTestGuard.cs
//
// PURPOSE: The activation guard of the test-only plugin byzantine.selftest, as a pure function of the
//          command line, Application.isBatchMode, the environment and the file system, so it can be
//          unit-tested off the game (tools/selftest/GuardTests compiles this same file).
//
// RULES (tools/selftest/README.md "Guard"):
//   - No -byz-selftest flag (any letter case): Inactive. The plugin's Awake returns at once and hooks
//     nothing, whatever other -byz-* flags are present.
//   - Without -batchmode, only explicit -byz-graphics-startup on the runner's verified private desktop
//     is permitted, for S0 only. Batch plus graphics is refused; no desktop is opened or switched here.
//   - Either mode is Active only when ALL of these hold; otherwise RefuseAndQuit (a game that was
//     meant to be a self-test but is not authorized must not run on silently):
//       -byz-selftest <runDir>  exactly once; <runDir> a fully qualified existing folder;
//       -byz-run <id>           exactly once; <id> 1-64 of [A-Za-z0-9_.-], starting alphanumeric;
//       environment BYZ_SELFTEST_RUN equals <id> exactly (set only by tools/selftest/run_headless.ps1);
//       -byz-scenario <S>       at most once; S0, S1, S2, S3, S4 or S5 (any case); absent means S0;
//       -byz-s5-opponents <n>   exactly once for S5 (whole number 1-7, the computer opponents of the skirmish);
//                               refused with any other scenario;
//       -byz-s5-max-units <n>   at most once, S5 only (whole number 1-20000): run only the plan steps at or below n;
//       -byz-deadline <s>       at most once; whole seconds 60-3600 after the plugin arms; absent means 400
//                               (the runner passes its timeout minus a margin, so the result is written first);
//       -byz-stall-ms <ms>      at most once; whole milliseconds 20-5000, the S1 PERF-02 frame/call limit; absent
//                               means 100 (PERF-02 acceptance item 3 and CONVENTIONS.md 9.8 propose 100 ms).
//       Optional BYZ_SELFTEST_S2_CADENCE_RUN is absent/empty (off) or equals this exact run id for batch S2 only.
//       A nonempty mismatched/non-S2/graphics token refuses; inactive harnesses do not read it.
//       Optional BYZ_SELFTEST_S1_DDS_BODY_RUN is absent/empty (off) or equals this exact run id for batch S1 only.
//       A nonempty mismatched/non-S1/graphics token refuses; inactive harnesses do not read it.
//       Optional BYZ_SELFTEST_DDS_PHASE_RUN independently opts into S1 factory profiling under the same rule.
//       It never follows from the metadata-only token; inactive harnesses do not read either token.
//       Optional BYZ_SELFTEST_S3_FULL_RUN (0.1.35) is absent/empty (off: S3 keeps its single diagnostic Keep call)
//       or equals this exact run id for batch S3 only: the complete five-building setup and employment probe.
//       Optional BYZ_SELFTEST_S3_CARGO_RUN (0.1.35, APIShared #170 retained cargo) follows the same rule and
//       additionally requires BYZ_SELFTEST_S3_FULL_RUN; inactive harnesses do not read either token.
//       Optional BYZ_SELFTEST_S3_CARGO_FADED_RUN (0.1.49) follows the same rule and requires BYZ_SELFTEST_S3_CARGO_RUN:
//       the cargo variant that demolishes while the carrier is still faded inside the workshop.
//       Optional BYZ_SELFTEST_S3_MAKE_MAP_RUN (0.1.36) follows the same rule and excludes both: the run generates
//       S3's fixture map in the editor (S3FixtureMapMaker) instead of the Free Build route.
//       Graphics additionally requires BYZ_SELFTEST_DESKTOP to match the real current thread desktop,
//       named ByzSelfTest-<exact run id>-<32 lowercase hex>; an absent/failing identity reader refuses.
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
        public bool GraphicsStartup;
        public bool S2CadenceObserver;
        public bool S1DdsBodyPreflight;
        public bool S1DdsFactoryProfile;
        public bool S3PrepareOnly;
        public bool S3StorageSnapshot;
        public bool S3PreparedProbe => S3PrepareOnly || S3StorageSnapshot;
        public string S3PrepareCohortSha;
        public bool S3Full;            // 0.1.35: complete S3 setup + employment instead of the single diagnostic Keep call
        public bool S3RetainedCargo;   // 0.1.35: APIShared #170 retained-cargo stages after employment (requires S3Full)
        public bool S3CargoDemolishFaded;   // 0.1.49: the cargo variant that demolishes while the carrier is faded inside (requires S3RetainedCargo)
        public bool S3CargoNoReload;   // 0.1.58: the cargo variant without the checkpoint save and reload (requires S3RetainedCargo, excludes faded)
        public bool S3CargoVanilla;   // 0.1.61: the vanilla twin (stock recipe, no selection; requires S3CargoNoReload)
        public bool S3MakeMap;         // 0.1.36: generate S3's fixture map in the editor instead (excludes S3Full)
        public bool S3MakeSkirmishMap; // 0.1.39: generate S3's skirmish fixture map (two estates) instead
        public string DesktopName;
        public int DeadlineSeconds;
        public int StallMs;
        public int S5Opponents;
        public int S5MaxUnits;   // 0: every plan step
        public bool S5ExtremeTroops;   // explicit stock setup opt-in; absent preserves native defaults
        public string S5PaidRecruitmentSha;   // explicit owned-run spec
        public bool M1Baseline;   // 0.1.74: M1 baseline control without the #204 fixture (batch M1 only)

        public override string ToString() =>
            $"{Mode}: {Reason} (runDir={RunDir ?? "-"}, run={RunId ?? "-"}, scenario={Scenario ?? "-"}{(ScenarioDefaulted ? " default" : "")}, deadline={DeadlineSeconds}s, stall={StallMs}ms, graphicsStartup={GraphicsStartup}, s2CadenceObserver={S2CadenceObserver}, s3PrepareOnly={S3PrepareOnly}, s3Full={S3Full}, s3RetainedCargo={S3RetainedCargo}, s3MakeMap={S3MakeMap}, s3MakeSkirmishMap={S3MakeSkirmishMap}, s5Opponents={S5Opponents}, s5MaxUnits={S5MaxUnits}, s5ExtremeTroops={S5ExtremeTroops}, m1Baseline={M1Baseline}, desktop={DesktopName ?? "-"})";
    }

    internal static class SelfTestGuard
    {
        public const string FlagSelfTest = "-byz-selftest";
        public const string FlagGraphicsStartup = "-byz-graphics-startup";
        public const string FlagRun = "-byz-run";
        public const string FlagScenario = "-byz-scenario";
        public const string FlagDeadline = "-byz-deadline";
        public const string FlagStallMs = "-byz-stall-ms";
        public const string FlagS5Opponents = "-byz-s5-opponents";
        public const int MaxS5Opponents = 7;
        public const string FlagS5MaxUnits = "-byz-s5-max-units";
        public const int MaxS5MaxUnits = 20000;
        public const string FlagS5ExtremeTroops = "-byz-s5-extreme-troops";
        public const string FlagS5PaidRecruitment = "-byz-s5-paid-recruitment";
        public const string FlagM1Baseline = "-byz-m1-baseline";
        public const int DefaultDeadlineSeconds = 400;
        public const int DefaultStallMs = 100;
        public const string EnvRun = "BYZ_SELFTEST_RUN";
        public const string EnvDesktop = "BYZ_SELFTEST_DESKTOP";
        public const string EnvS2CadenceRun = "BYZ_SELFTEST_S2_CADENCE_RUN";
        public const string EnvS1DdsBodyRun = "BYZ_SELFTEST_S1_DDS_BODY_RUN";
        public const string EnvS1DdsFactoryRun = "BYZ_SELFTEST_DDS_PHASE_RUN";
        public const string EnvS3PrepareRun = "BYZ_SELFTEST_S3_PREPARE_RUN";
        public const string EnvS3StorageSnapshotRun = "BYZ_SELFTEST_S3_STORAGE_SNAPSHOT_RUN";
        public const string EnvS3PrepareCohortSha = "BYZ_SELFTEST_S3_PREPARE_COHORT_SHA";
        public const string EnvS3FullRun = "BYZ_SELFTEST_S3_FULL_RUN";
        public const string EnvS3CargoRun = "BYZ_SELFTEST_S3_CARGO_RUN";
        public const string EnvS3CargoFadedRun = "BYZ_SELFTEST_S3_CARGO_FADED_RUN";
        public const string EnvS3CargoNoReloadRun = "BYZ_SELFTEST_S3_CARGO_NORELOAD_RUN";
        public const string EnvS3CargoVanillaRun = "BYZ_SELFTEST_S3_CARGO_VANILLA_RUN";
        public const string EnvS3MakeMapRun = "BYZ_SELFTEST_S3_MAKE_MAP_RUN";
        public const string EnvS3MakeSkirmishMapRun = "BYZ_SELFTEST_S3_MAKE_SKIRMISH_MAP_RUN";
        public static readonly string[] Scenarios = { "S0", "S1", "S2", "S3", "S4", "S5", "N1", "L1", "M1", "M2", "H1", "T1" };

        private static readonly Regex RunIdPattern = new Regex("^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$", RegexOptions.CultureInvariant);
        private static readonly Regex QualifiedPath = new Regex(@"^(?:[A-Za-z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+)", RegexOptions.CultureInvariant);

        public static GuardDecision Decide(string[] args, bool isBatchMode, Func<string, string> getEnvironment, Func<string, bool> directoryExists,
            Func<string> currentDesktopName = null)
        {
            args = args ?? new string[0];
            int flag = Count(args, FlagSelfTest, out int flagAt);
            if (flag == 0)
                return Inactive("no " + FlagSelfTest + " flag");
            int graphics = Count(args, FlagGraphicsStartup, out _);
            if (graphics > 1)
                return Refuse(FlagGraphicsStartup + " must be given exactly once when present");
            bool graphicsStartup = graphics == 1;
            if (graphicsStartup && (isBatchMode || Count(args, "-batchmode", out _) > 0))
                return Refuse(FlagGraphicsStartup + " cannot be combined with -batchmode");
            if (!isBatchMode && !graphicsStartup)
                return Refuse(FlagSelfTest + " is present but the game is not in -batchmode and has no " + FlagGraphicsStartup + " opt-in");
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

            // S5's opponent count is part of its activation: required exactly once for S5, refused anywhere else.
            int s5Flags = Count(args, FlagS5Opponents, out int s5At);
            int s5Opponents = 0;
            if (scenario == "S5")
            {
                if (s5Flags != 1)
                    return Refuse(FlagS5Opponents + " must be given exactly once for scenario S5 (found " + s5Flags + ")");
                string value = ValueAfter(args, s5At);
                if (value == null || !int.TryParse(value, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out s5Opponents) || s5Opponents < 1 || s5Opponents > MaxS5Opponents)
                    return Refuse(FlagS5Opponents + " value '" + (value ?? "") + "' is not a whole number between 1 and " + MaxS5Opponents);
            }
            else if (s5Flags > 0)
                return Refuse(FlagS5Opponents + " is permitted only with scenario S5");
            int s5MaxFlags = Count(args, FlagS5MaxUnits, out int s5MaxAt);
            int s5MaxUnits = 0;
            if (s5MaxFlags > 0)
            {
                if (scenario != "S5") return Refuse(FlagS5MaxUnits + " is permitted only with scenario S5");
                if (s5MaxFlags > 1) return Refuse(FlagS5MaxUnits + " is given " + s5MaxFlags + " times");
                string value = ValueAfter(args, s5MaxAt);
                if (value == null || !int.TryParse(value, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out s5MaxUnits) || s5MaxUnits < 1 || s5MaxUnits > MaxS5MaxUnits)
                    return Refuse(FlagS5MaxUnits + " value '" + (value ?? "") + "' is not a whole number between 1 and " + MaxS5MaxUnits);
            }

            int s5ExtremeFlags = Count(args, FlagS5ExtremeTroops, out _);
            if (s5ExtremeFlags > 0)
            {
                if (scenario != "S5") return Refuse(FlagS5ExtremeTroops + " is permitted only with scenario S5");
                if (s5ExtremeFlags > 1) return Refuse(FlagS5ExtremeTroops + " is given " + s5ExtremeFlags + " times");
            }

            int s5PaidFlags = Count(args, FlagS5PaidRecruitment, out int s5PaidAt);
            string s5PaidSha = null;
            if (s5PaidFlags > 0)
            {
                if (s5PaidFlags != 1 || scenario != "S5" || !isBatchMode || graphicsStartup || s5ExtremeFlags != 1)
                    return Refuse(FlagS5PaidRecruitment + " requires a single declaration in batch S5 with the native Extreme Troops option");
                s5PaidSha = ValueAfter(args, s5PaidAt);
                if (s5PaidSha == null || !Regex.IsMatch(s5PaidSha, @"\A[0-9a-f]{64}\z", RegexOptions.CultureInvariant))
                    return Refuse(FlagS5PaidRecruitment + " must include the lowercase SHA-256 of the owned run's spec");
            }

            int m1BaselineFlags = Count(args, FlagM1Baseline, out _);
            if (m1BaselineFlags > 0 && (m1BaselineFlags != 1 || scenario != "M1" || !isBatchMode || graphicsStartup))
                return Refuse(FlagM1Baseline + " requires a single declaration in batch M1");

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

            string verifiedDesktop = null;
            if (graphicsStartup)
            {
                if (scenario != "S0")
                    return Refuse(FlagGraphicsStartup + " permits only startup scenario S0");
                // The legacy batch expression uses '$', which can match before a final newline.
                // Graphics identity must cover the entire run id without changing that batch path.
                if (RunIdPattern.Match(runId).Length != runId.Length)
                    return Refuse(FlagGraphicsStartup + " requires the complete run id to match its allowed characters");
                string expectedDesktop;
                try { expectedDesktop = getEnvironment?.Invoke(EnvDesktop); }
                catch (Exception ex) { return Refuse(EnvDesktop + " cannot be read: " + ex.Message); }
                string pattern = @"\AByzSelfTest-" + Regex.Escape(runId) + @"-[0-9a-f]{32}\z";
                if (expectedDesktop == null || !Regex.IsMatch(expectedDesktop, pattern, RegexOptions.CultureInvariant))
                    return Refuse(EnvDesktop + " is not the private desktop name for this exact run");
                if (currentDesktopName == null)
                    return Refuse("the current thread desktop identity reader is unavailable");
                try { verifiedDesktop = currentDesktopName(); }
                catch (Exception ex) { return Refuse("the current thread desktop cannot be verified: " + ex.Message); }
                if (!string.Equals(expectedDesktop, verifiedDesktop, StringComparison.Ordinal))
                    return Refuse(EnvDesktop + " does not equal the current thread desktop name");
            }

            // This additional opt-in never substitutes for the complete ordinary activation guard.
            // Read it only after that guard succeeds; a normal author session stays completely inert.
            string cadenceRun;
            try { cadenceRun = getEnvironment?.Invoke(EnvS2CadenceRun); }
            catch (Exception ex) { return Refuse(EnvS2CadenceRun + " cannot be read: " + ex.Message); }
            bool s2CadenceObserver = !string.IsNullOrEmpty(cadenceRun);
            if (s2CadenceObserver)
            {
                if (!isBatchMode || graphicsStartup || scenario != "S2")
                    return Refuse(EnvS2CadenceRun + " permits only batch scenario S2 without graphics startup");
                if (!string.Equals(cadenceRun, runId, StringComparison.Ordinal))
                    return Refuse(EnvS2CadenceRun + " does not equal the " + FlagRun + " value");
            }

            // Default off, after every ordinary activation check. Never read for an inactive harness.
            string ddsBodyRun;
            try { ddsBodyRun = getEnvironment?.Invoke(EnvS1DdsBodyRun); }
            catch (Exception) { return Refuse(EnvS1DdsBodyRun + " cannot be read"); }
            bool s1DdsBodyPreflight = !string.IsNullOrEmpty(ddsBodyRun);
            if (s1DdsBodyPreflight)
            {
                if (!isBatchMode || graphicsStartup || scenario != "S1")
                    return Refuse(EnvS1DdsBodyRun + " permits only batch scenario S1 without graphics startup");
                if (!string.Equals(ddsBodyRun, runId, StringComparison.Ordinal))
                    return Refuse(EnvS1DdsBodyRun + " does not equal the " + FlagRun + " value");
            }

            // Separate opt-in: metadata-only preflight never authorizes factory hooks.
            string ddsFactoryRun;
            try { ddsFactoryRun = getEnvironment?.Invoke(EnvS1DdsFactoryRun); }
            catch (Exception) { return Refuse(EnvS1DdsFactoryRun + " cannot be read"); }
            bool s1DdsFactoryProfile = !string.IsNullOrEmpty(ddsFactoryRun);
            if (s1DdsFactoryProfile)
            {
                if (!isBatchMode || graphicsStartup || scenario != "S1")
                    return Refuse(EnvS1DdsFactoryRun + " permits only batch scenario S1 without graphics startup");
                if (!string.Equals(ddsFactoryRun, runId, StringComparison.Ordinal))
                    return Refuse(EnvS1DdsFactoryRun + " does not equal the " + FlagRun + " value");
            }

            if (s1DdsBodyPreflight && s1DdsFactoryProfile)
                return Refuse("DDS metadata-only preflight and factory profiling are mutually exclusive");

            string prepareRun, snapshotRun, cohortSha;
            try { prepareRun = getEnvironment?.Invoke(EnvS3PrepareRun); snapshotRun = getEnvironment?.Invoke(EnvS3StorageSnapshotRun); cohortSha = getEnvironment?.Invoke(EnvS3PrepareCohortSha); }
            catch (Exception) { return Refuse("S3 prepare-only authorization cannot be read"); }
            bool s3PrepareOnly = !string.IsNullOrEmpty(prepareRun);
            bool s3StorageSnapshot = !string.IsNullOrEmpty(snapshotRun);
            if (s3PrepareOnly && s3StorageSnapshot) return Refuse("S3 prepare-only and storage snapshot are mutually exclusive");
            if (s3PrepareOnly || s3StorageSnapshot)
            {
                string diagnosticToken = s3PrepareOnly ? EnvS3PrepareRun : EnvS3StorageSnapshotRun;
                if (!isBatchMode || graphicsStartup || scenario != "S0" || RunIdPattern.Match(runId).Length != runId.Length)
                    return Refuse(diagnosticToken + " permits only strict-run batch S0 without graphics startup");
                if (!string.Equals(s3PrepareOnly ? prepareRun : snapshotRun, runId, StringComparison.Ordinal))
                    return Refuse(diagnosticToken + " does not equal the exact run id");
                if (cohortSha == null || !Regex.IsMatch(cohortSha, @"\A[0-9a-f]{64}\z", RegexOptions.CultureInvariant))
                    return Refuse("S3 prepare-only requires the committed run-input cohort SHA256");
            }
            else if (!string.IsNullOrEmpty(cohortSha)) return Refuse("S3 prepare cohort without explicit prepared diagnostic opt-in");

            // 0.1.35: default off; S3 without the token keeps its single diagnostic Keep call.
            string s3FullRun, s3CargoRun, s3MakeMapRun, s3MakeSkirmishRun, s3FadedRun, s3NoReloadRun, s3VanillaRun;
            try { s3FullRun = getEnvironment?.Invoke(EnvS3FullRun); s3CargoRun = getEnvironment?.Invoke(EnvS3CargoRun); s3MakeMapRun = getEnvironment?.Invoke(EnvS3MakeMapRun); s3MakeSkirmishRun = getEnvironment?.Invoke(EnvS3MakeSkirmishMapRun); s3FadedRun = getEnvironment?.Invoke(EnvS3CargoFadedRun); s3NoReloadRun = getEnvironment?.Invoke(EnvS3CargoNoReloadRun); s3VanillaRun = getEnvironment?.Invoke(EnvS3CargoVanillaRun); }
            catch (Exception) { return Refuse("S3 full/cargo/make-map authorization cannot be read"); }
            bool s3Full = !string.IsNullOrEmpty(s3FullRun);
            bool s3Cargo = !string.IsNullOrEmpty(s3CargoRun);
            bool s3MakeMap = !string.IsNullOrEmpty(s3MakeMapRun);
            bool s3MakeSkirmish = !string.IsNullOrEmpty(s3MakeSkirmishRun);
            bool s3Faded = !string.IsNullOrEmpty(s3FadedRun);
            bool s3NoReload = !string.IsNullOrEmpty(s3NoReloadRun);
            bool s3Vanilla = !string.IsNullOrEmpty(s3VanillaRun);
            foreach (var (on, value, token) in new[] { (s3Full, s3FullRun, EnvS3FullRun), (s3Cargo, s3CargoRun, EnvS3CargoRun), (s3MakeMap, s3MakeMapRun, EnvS3MakeMapRun), (s3MakeSkirmish, s3MakeSkirmishRun, EnvS3MakeSkirmishMapRun), (s3Faded, s3FadedRun, EnvS3CargoFadedRun), (s3NoReload, s3NoReloadRun, EnvS3CargoNoReloadRun), (s3Vanilla, s3VanillaRun, EnvS3CargoVanillaRun) })
            {
                if (!on) continue;
                if (!isBatchMode || graphicsStartup || scenario != "S3")
                    return Refuse(token + " permits only batch scenario S3 without graphics startup");
                if (!string.Equals(value, runId, StringComparison.Ordinal))
                    return Refuse(token + " does not equal the " + FlagRun + " value");
            }
            if (s3Cargo && !s3Full) return Refuse(EnvS3CargoRun + " requires " + EnvS3FullRun + " (the cargo stages need the complete S3 setup)");
            if (s3Faded && !s3Cargo) return Refuse(EnvS3CargoFadedRun + " requires " + EnvS3CargoRun + " (the faded-carrier demolish is a variant of the cargo stages)");
            if (s3NoReload && !s3Cargo) return Refuse(EnvS3CargoNoReloadRun + " requires " + EnvS3CargoRun + " (the no-reload delivery is a variant of the cargo stages)");
            if (s3NoReload && s3Faded) return Refuse(EnvS3CargoNoReloadRun + " and " + EnvS3CargoFadedRun + " are mutually exclusive");
            if (s3Vanilla && !s3NoReload) return Refuse(EnvS3CargoVanillaRun + " requires " + EnvS3CargoNoReloadRun + " (the vanilla twin runs without a save)");
            if (s3MakeMap && s3Full) return Refuse(EnvS3MakeMapRun + " and " + EnvS3FullRun + " are mutually exclusive (the map generator does not run the Free Build route)");
            if (s3MakeSkirmish && (s3Full || s3MakeMap)) return Refuse(EnvS3MakeSkirmishMapRun + " excludes " + EnvS3FullRun + " and " + EnvS3MakeMapRun);

            return new GuardDecision
            {
                Mode = GuardMode.Active,
                Reason = graphicsStartup
                    ? "graphics startup on the verified private desktop, run id matches " + EnvRun
                    : "batch mode, run folder exists, run id matches " + EnvRun,
                RunDir = runDir,
                RunId = runId,
                Scenario = scenario,
                ScenarioDefaulted = defaulted,
                GraphicsStartup = graphicsStartup,
                S2CadenceObserver = s2CadenceObserver,
                S1DdsBodyPreflight = s1DdsBodyPreflight,
                S1DdsFactoryProfile = s1DdsFactoryProfile,
                S3PrepareOnly = s3PrepareOnly,
                S3StorageSnapshot = s3StorageSnapshot,
                S3PrepareCohortSha = cohortSha,
                S3Full = s3Full,
                S3RetainedCargo = s3Cargo,
                S3CargoDemolishFaded = s3Faded,
                S3CargoNoReload = s3NoReload,
                S3CargoVanilla = s3Vanilla,
                S3MakeMap = s3MakeMap,
                S3MakeSkirmishMap = s3MakeSkirmish,
                DesktopName = verifiedDesktop,
                DeadlineSeconds = deadline,
                StallMs = stallMs,
                S5Opponents = s5Opponents,
                S5MaxUnits = s5MaxUnits,
                S5ExtremeTroops = s5ExtremeFlags == 1,
                S5PaidRecruitmentSha = s5PaidSha,
                M1Baseline = m1BaselineFlags == 1,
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
