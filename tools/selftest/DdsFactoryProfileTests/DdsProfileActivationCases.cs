using System;
using System.Collections.Generic;

namespace ByzantineSelfTest
{
    // Actual pure guard only; directory and desktop facts are supplied values, never OS/UI calls.
    internal static partial class DdsFactoryProfileCases
    {
        private const string ActivationRun = "dds-profile-owned-1";
        private sealed class ActivationResult
        {
            internal GuardDecision Decision;
            internal int BodyReads, ProfileReads;
        }

        private static void RunActivationCases()
        {
            Case("activation_inactive_reads_no_environment", () =>
            {
                int reads = 0;
                GuardDecision d = SelfTestGuard.Decide(new string[0], false, key => { reads++; throw new InvalidOperationException(); }, path => false);
                Check(d.Mode == GuardMode.Inactive && !d.S1DdsBodyPreflight && !d.S1DdsFactoryProfile && reads == 0, "inactive guard touched environment");
            });
            Case("activation_ordinary_refusal_reads_neither_optional_token", () =>
            {
                ActivationResult r = Activation("S1", ActivationRun, ActivationRun, badOrdinary: true);
                Check(r.Decision.Mode == GuardMode.RefuseAndQuit && r.BodyReads == 0 && r.ProfileReads == 0, "optional token bypassed ordinary guard");
            });
            Case("activation_absent_default_off", () => ActiveActivation(null, null, false, false));
            Case("activation_empty_default_off", () => ActiveActivation("", "", false, false));
            Case("activation_metadata_only_never_enables_profile", () => ActiveActivation(ActivationRun, null, true, false));
            Case("activation_profile_exact_never_enables_metadata", () => ActiveActivation(null, ActivationRun, false, true));
            Case("activation_both_exact_tokens_refuse", () =>
            {
                ActivationResult r = Activation("S1", ActivationRun, ActivationRun);
                RefusedActivation(r, 1, 1);
                Check(r.Decision.Reason == "DDS metadata-only preflight and factory profiling are mutually exclusive", "both-token refusal differs");
            });
            Case("activation_profile_case_refuses", () => RefusedActivation(Activation("S1", null, ActivationRun.ToUpperInvariant()), 1, 1));
            Case("activation_profile_whitespace_refuses", () => RefusedActivation(Activation("S1", null, " "), 1, 1));
            Case("activation_profile_other_run_refuses", () => RefusedActivation(Activation("S1", null, "other-run"), 1, 1));
            Case("activation_metadata_case_refuses", () => RefusedActivation(Activation("S1", ActivationRun.ToUpperInvariant(), null), 1, 0));
            Case("activation_metadata_whitespace_refuses", () => RefusedActivation(Activation("S1", " ", null), 1, 0));
            Case("activation_metadata_other_run_refuses", () => RefusedActivation(Activation("S1", "other-run", null), 1, 0));
            Case("activation_profile_nonS1_refuses", () =>
            {
                foreach (string scenario in new[] { "S0", "S2", "S3", "S4" })
                    RefusedActivation(Activation(scenario, null, ActivationRun), 1, 1);
            });
            Case("activation_metadata_nonS1_refuses", () =>
            {
                foreach (string scenario in new[] { "S0", "S2", "S3", "S4" })
                    RefusedActivation(Activation(scenario, ActivationRun, null), 1, 0);
            });
            Case("activation_verified_graphics_profile_refuses", () => RefusedActivation(Activation("S0", null, ActivationRun, graphics: true), 1, 1));
            Case("activation_profile_reader_failure_fixed_refusal", () =>
            {
                ActivationResult r = Activation("S1", null, null, throwToken: SelfTestGuard.EnvS1DdsFactoryRun);
                RefusedActivation(r, 1, 1);
                Check(r.Decision.Reason == SelfTestGuard.EnvS1DdsFactoryRun + " cannot be read", "profile reader leaked exception text");
            });
            Case("activation_metadata_reader_failure_fixed_refusal", () =>
            {
                ActivationResult r = Activation("S1", null, null, throwToken: SelfTestGuard.EnvS1DdsBodyRun);
                RefusedActivation(r, 1, 0);
                Check(r.Decision.Reason == SelfTestGuard.EnvS1DdsBodyRun + " cannot be read", "metadata reader leaked exception text");
            });
            Case("activation_nonbatch_without_graphics_refuses_early", () =>
                RefusedActivation(Activation("S1", null, ActivationRun, batch: false), 0, 0));
        }

        private static void ActiveActivation(string body, string profile, bool expectedBody, bool expectedProfile)
        {
            ActivationResult r = Activation("S1", body, profile);
            Check(r.Decision.Mode == GuardMode.Active && r.Decision.S1DdsBodyPreflight == expectedBody &&
                r.Decision.S1DdsFactoryProfile == expectedProfile && r.BodyReads == 1 && r.ProfileReads == 1, "active opt-ins differ");
        }
        private static void RefusedActivation(ActivationResult r, int bodyReads, int profileReads)
        {
            Check(r.Decision.Mode == GuardMode.RefuseAndQuit && !r.Decision.S1DdsBodyPreflight && !r.Decision.S1DdsFactoryProfile &&
                r.BodyReads == bodyReads && r.ProfileReads == profileReads, "optional token refusal/read boundary differs");
        }
        private static ActivationResult Activation(string scenario, string body, string profile, bool graphics = false,
            bool batch = true, bool badOrdinary = false, string throwToken = null)
        {
            var result = new ActivationResult();
            string desktop = "ByzSelfTest-" + ActivationRun + "-" + new string('a', 32);
            var args = new List<string> { SelfTestGuard.FlagSelfTest, @"C:\OwnedDdsProfileFixture", SelfTestGuard.FlagRun,
                ActivationRun, SelfTestGuard.FlagScenario, scenario };
            if (graphics) args.Add(SelfTestGuard.FlagGraphicsStartup);
            result.Decision = SelfTestGuard.Decide(args.ToArray(), graphics ? false : batch, key =>
            {
                if (key == SelfTestGuard.EnvRun) return badOrdinary ? "wrong-run" : ActivationRun;
                if (key == SelfTestGuard.EnvDesktop) return desktop;
                if (key == SelfTestGuard.EnvS1DdsBodyRun) { result.BodyReads++; if (key == throwToken) throw new InvalidOperationException("private fixture sentinel"); return body; }
                if (key == SelfTestGuard.EnvS1DdsFactoryRun) { result.ProfileReads++; if (key == throwToken) throw new InvalidOperationException("private fixture sentinel"); return profile; }
                return null;
            }, path => true, () => desktop);
            return result;
        }
    }
}
