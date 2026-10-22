using System;

namespace ByzantineSelfTest
{
    // Production-linked coordinator cases. See IntegrationFixtureBoundary.cs and README
    // for the exact replaced boundaries and the unexecuted/native coverage limits.
    internal static class DdsProfileIntegrationCases
    {
        private static int passed, failed;

        private static int Main()
        {
            Case("default_off_creates_no_profile_or_external_boundary", DefaultOff);
            Case("metadata_only_creates_no_profile_or_external_boundary", MetadataOnly);
            Case("invalid_run_identity_refuses_before_gate", InvalidIdentity);
            Case("invalid_mode_scenario_graphics_refuse_before_gate", InvalidModes);
            Case("actual_guard_refuses_both_dds_flags", BothFlags);
            Case("qualification_precedes_counter_binding_read_files_install", QualificationOrder);
            Case("gate_refusal_finishes_before_simulated_map", () => GateFailure(false));
            Case("gate_exception_finishes_before_simulated_map", () => GateFailure(true));
            Case("null_capability_never_reaches_counter_file_installer", NullCapability);
            Case("wrong_run_capability_never_reaches_counter_file_installer", WrongCapability);
            Case("counter_constructor_failure_precedes_files_and_read", CounterConstructorFailure);
            Case("file_constructor_failure_precedes_probe_and_read", FileConstructorFailure);
            Case("probe_constructor_failure_aborts_created_output", ProbeConstructorFailure);
            Case("initial_counter_failure_never_installs", () => CounterReadFailure(1));
            Case("post_install_counter_failure_stops_partial_setup", () => CounterReadFailure(2));
            Case("installer_false_stops_partial_setup_before_map", () => InstallFailure(false));
            Case("installer_throw_stops_partial_setup_before_map", () => InstallFailure(true));
            Case("setup_drift_stops_partial_setup_before_map", SetupDrift);
            Case("capture_evidence_throw_finishes_before_map", CaptureEvidenceThrow);
            Case("positive_two_owner_finish_publishes_after_status", PositiveFinish);
            Case("one_owner_cannot_qualify_two_owner_profile", OneOwner);
            Case("latest_false_probe_result_overrides_terminal_looking_pass", LatestFalse);
            Case("final_counter_failure_never_flushes", FinalCounterFailure);
            Case("stop_throw_never_reports_evidence_pass", StopThrow);
            Case("close_throw_never_reports_evidence_pass", CloseThrow);
            Case("status_throw_never_reports_evidence_pass", StatusThrow);
            Case("persisted_pass_status_then_throw_never_reports_evidence_pass", PersistThenThrow);
            Case("open_window_stops_without_flush", OpenWindow);
            Case("finish_identity_mismatch_stops_state", FinishIdentityMismatch);
            Case("null_profile_finish_is_required_failure", NullProfile);
            Case("repeated_successful_finish_has_one_evidence_result", FinishOnceSuccess);
            Case("repeated_refused_finish_has_one_evidence_result", FinishOnceRefused);
            Console.WriteLine("DDS_PROFILE_INTEGRATION_SUMMARY cases=" + (passed + failed) +
                " passed=" + passed + " failed=" + failed +
                " boundary=actual_coordinator_session_state_guard_with_fake_external_boundaries hooks=0 native_calls=0");
            return failed == 0 ? 0 : 1;
        }

        private static void Case(string name, Action body)
        {
            IntegrationBoundary.Reset();
            try { body(); passed++; Console.WriteLine("DDS_PROFILE_INTEGRATION case=" + name + " result=PASS"); }
            catch (Exception ex)
            { failed++; Console.WriteLine("DDS_PROFILE_INTEGRATION case=" + name + " result=FAIL type=" + ex.GetType().FullName); }
            finally { IntegrationBoundary.Cleanup(); }
        }

        private static void Check(bool value, string message) { IntegrationBoundary.Require(value, message); }
        private static void Before(string earlier, string later)
        {
            int a = IntegrationBoundary.Trace.IndexOf(earlier), b = IntegrationBoundary.Trace.IndexOf(later);
            Check(a >= 0 && b > a, "event order: " + earlier + " before " + later);
        }
        private static void NoBoundaries()
        {
            Check(IntegrationBoundary.Gates == 0 && IntegrationBoundary.CounterConstructors == 0 &&
                IntegrationBoundary.CounterReads == 0 && IntegrationBoundary.FileConstructors == 0 &&
                IntegrationBoundary.ProbeConstructors == 0 && IntegrationBoundary.Installs == 0 &&
                IntegrationBoundary.Stops == 0 && IntegrationBoundary.PhaseState == null, "default/refused mode reached external setup");
        }
        private static void Verdict(SelfTestRun run, bool expected)
        {
            Check(run.Ev.Passes == (expected ? 1 : 0) && run.Ev.Fails == (expected ? 0 : 1), "one authoritative evidence result");
            Check(run.Ev.LastCheck == S1DdsFactoryProfile.CheckName && !string.IsNullOrEmpty(run.Ev.LastReason), "required check identity");
            if (IntegrationBoundary.PhaseState != null) Check(!IntegrationBoundary.PhaseState.Enabled, "capture still enabled after Finish");
        }
        private static S1DdsFactoryProfile Started(SelfTestRun run)
        {
            S1DdsFactoryProfile profile;
            Check(S1DdsFactoryProfile.TryStart(run, out profile) && profile != null, "start refused");
            Check(run.Ev.Passes == 0 && run.Ev.Fails == 0 && IntegrationBoundary.Files.PersistedStatuses.Count == 0,
                "start published a final verdict");
            return profile;
        }
        private static S1DdsFactoryProfile Ready(SelfTestRun run)
        { S1DdsFactoryProfile profile = Started(run); IntegrationBoundary.BothOwners(); return profile; }
        private static void FailedAtCensus(SelfTestRun run)
        {
            S1DdsFactoryProfile profile;
            Check(!IntegrationBoundary.StartAtFixtureCensus(run, out profile) && profile != null, "setup was not refused with retained coordinator");
            Check(IntegrationBoundary.MapEntries == 0, "refused fixture caller entered map");
            Verdict(run, false);
            string calls = IntegrationBoundary.Calls();
            S1DdsFactoryProfile.FinishRequested(run, profile); profile.Finish(run);
            Check(IntegrationBoundary.Calls() == calls && run.Ev.Fails == 1 && run.Ev.Passes == 0,
                "refused Finish repeated external work/evidence");
        }

        private static void DefaultOff()
        {
            SelfTestRun run = new SelfTestRun(IntegrationBoundary.Decision(false, false));
            S1DdsFactoryProfile profile;
            Check(!S1DdsFactoryProfile.TryStart(run, out profile) && profile == null, "explicit off call must be inert");
            S1DdsFactoryProfile.FinishRequested(run, null); NoBoundaries();
            Check(run.Ev.Passes == 0 && run.Ev.Fails == 0 && run.Ev.JsonCalls == 0, "off mode evidence");
        }
        private static void MetadataOnly()
        {
            SelfTestRun run = new SelfTestRun(IntegrationBoundary.Decision(false, true));
            S1DdsFactoryProfile profile;
            Check(!S1DdsFactoryProfile.TryStart(run, out profile) && profile == null, "metadata token authorized profiling");
            S1DdsFactoryProfile.FinishRequested(run, null); NoBoundaries();
            Check(run.Ev.Passes == 0 && run.Ev.Fails == 0 && run.Ev.JsonCalls == 0, "metadata-only factory evidence");
        }
        private static void InvalidIdentity()
        {
            SelfTestRun run = new SelfTestRun(); SelfTestRun.Current = null;
            S1DdsFactoryProfile profile;
            Check(!S1DdsFactoryProfile.TryStart(run, out profile) && profile == null, "wrong current run"); NoBoundaries();
            Check(!S1DdsFactoryProfile.TryStart(null, out profile) && profile == null, "null run"); NoBoundaries();
        }
        private static void InvalidModes()
        {
            for (int i = 0; i < 3; i++)
            {
                SelfTestRun run = new SelfTestRun();
                if (i == 0) run.Decision.Mode = GuardMode.Inactive;
                else if (i == 1) run.Decision.Scenario = "S2";
                else run.Decision.GraphicsStartup = true;
                S1DdsFactoryProfile profile;
                Check(!S1DdsFactoryProfile.TryStart(run, out profile) && profile == null, "invalid mode"); NoBoundaries();
            }
        }
        private static void BothFlags()
        {
            GuardDecision decision = IntegrationBoundary.Decision(true, true);
            Check(decision.Mode == GuardMode.RefuseAndQuit, "actual guard admitted both flags");
            SelfTestRun run = new SelfTestRun(decision); S1DdsFactoryProfile profile;
            Check(!S1DdsFactoryProfile.TryStart(run, out profile) && profile == null, "refused guard reached coordinator setup"); NoBoundaries();
        }

        private static void QualificationOrder()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Started(run);
            Before("gate", "capability:check"); Before("capability:check", "counter:construct");
            Before("counter:construct", "files:construct");
            Before("files:construct", "probe:construct"); Before("probe:construct", "counter:read:1");
            Before("counter:read:1", "probe:install"); Before("probe:install", "counter:read:2");
            Before("counter:read:2", "evidence:capture-json");
            Check(IntegrationBoundary.Gates == 1 && IntegrationBoundary.CounterConstructors == 1 &&
                IntegrationBoundary.FileConstructors == 1 && IntegrationBoundary.Installs == 1 && IntegrationBoundary.CounterReads == 2,
                "qualification/setup count");
            IntegrationBoundary.BothOwners(); S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, true);
        }
        private static void GateFailure(bool throws)
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.GateResult = false; IntegrationBoundary.ThrowGate = throws;
            FailedAtCensus(run);
            Check(IntegrationBoundary.Gates == 1 && IntegrationBoundary.CounterConstructors == 0 &&
                IntegrationBoundary.CounterReads == 0 && IntegrationBoundary.FileConstructors == 0 &&
                IntegrationBoundary.ProbeConstructors == 0 && IntegrationBoundary.Installs == 0, "gate failure leaked setup");
        }
        private static void NullCapability()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.NullCapability = true; FailedAtCensus(run);
            Check(IntegrationBoundary.Gates == 1 && IntegrationBoundary.CounterConstructors == 0 &&
                IntegrationBoundary.FileConstructors == 0 && IntegrationBoundary.Installs == 0, "null capability reached setup");
        }
        private static void CounterConstructorFailure()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.ThrowCounterConstructor = true; FailedAtCensus(run);
            Check(IntegrationBoundary.CounterConstructors == 1 && IntegrationBoundary.CounterReads == 0 &&
                IntegrationBoundary.FileConstructors == 0 && IntegrationBoundary.Installs == 0, "counter binding failure ordering");
        }
        private static void WrongCapability()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.CapabilityMatches = false; FailedAtCensus(run);
            Check(IntegrationBoundary.Gates == 1 && IntegrationBoundary.CounterConstructors == 0 &&
                IntegrationBoundary.FileConstructors == 0 && IntegrationBoundary.Installs == 0, "wrong-run capability reached setup");
        }
        private static void FileConstructorFailure()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.ThrowFileConstructor = true; FailedAtCensus(run);
            Check(IntegrationBoundary.CounterConstructors == 1 && IntegrationBoundary.FileConstructors == 1 &&
                IntegrationBoundary.CounterReads == 0 && IntegrationBoundary.ProbeConstructors == 0 &&
                IntegrationBoundary.Installs == 0, "file construction failure ordering");
        }
        private static void ProbeConstructorFailure()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.ThrowProbeConstructor = true; FailedAtCensus(run);
            Check(IntegrationBoundary.Files.Aborts == 1 && IntegrationBoundary.CounterReads == 0 &&
                IntegrationBoundary.Installs == 0, "pre-session output not aborted");
        }
        private static void CounterReadFailure(int at)
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.ThrowCounterReadAt = at; FailedAtCensus(run);
            Check(IntegrationBoundary.CounterReads == at && IntegrationBoundary.Installs == (at == 1 ? 0 : 1) &&
                IntegrationBoundary.Stops == 0 && IntegrationBoundary.Files.Aborts == 1, "setup counter failure lifecycle");
        }
        private static void InstallFailure(bool throws)
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.InstallResult = false; IntegrationBoundary.ThrowInstall = throws;
            FailedAtCensus(run);
            Check(IntegrationBoundary.Installs == 1 && IntegrationBoundary.CounterReads == 1 &&
                IntegrationBoundary.Probe.PartialInstallSentinelRetained && IntegrationBoundary.Stops == 0,
                "partial install sentinel lost or installer retried");
        }
        private static void SetupDrift()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.DriftDuringInstall = true; FailedAtCensus(run);
            Check(IntegrationBoundary.CounterReads == 2 && IntegrationBoundary.Installs == 1 && IntegrationBoundary.Stops == 0,
                "drift retried or flushed setup");
        }
        private static void CaptureEvidenceThrow()
        {
            SelfTestRun run = new SelfTestRun(); IntegrationBoundary.ThrowCaptureJson = true; FailedAtCensus(run);
            Check(run.Ev.JsonCalls == 1 && IntegrationBoundary.Installs == 1 && IntegrationBoundary.Stops == 1,
                "started session not finalized on capture-evidence exception");
        }

        private static void PositiveFinish()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run);
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, true);
            Before("counter:read:3", "probe:stop"); Before("probe:stop", "files:complete");
            Before("files:complete", "files:status-persisted"); Before("files:status-persisted", "evidence:pass");
            Check(IntegrationBoundary.Files.ExpectedLines == 12 && IntegrationBoundary.Files.Lines.Count == 12 &&
                IntegrationBoundary.Files.PersistedStatuses.Count == 1 &&
                IntegrationBoundary.Files.PersistedStatuses[0].Contains("\"owner_records\":[1,1]"), "both-owner final status");
        }
        private static void OneOwner()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Started(run); IntegrationBoundary.Sample(1);
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
        }
        private static void LatestFalse()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.StopResult = false;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Files.Lines[11].Contains("\"passed\":true") &&
                IntegrationBoundary.Files.PersistedStatuses[0].Contains("\"passed\":false"), "earlier terminal-looking pass fixture");
        }
        private static void FinalCounterFailure()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.ThrowCounterReadAt = 3;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Stops == 0 && IntegrationBoundary.Files.Completes == 0 &&
                IntegrationBoundary.Files.Aborts == 1, "final counter failure flushed or closed");
        }
        private static void StopThrow()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.ThrowStop = true;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Stops == 1 && IntegrationBoundary.Files.Completes == 0, "stop failure closed output");
        }
        private static void CloseThrow()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.ThrowComplete = true;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Files.Completes == 1 && IntegrationBoundary.Files.Aborts == 1, "close failure lifecycle");
        }
        private static void StatusThrow()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.ThrowStatus = true;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Files.Completes == 1 && IntegrationBoundary.Files.PersistedStatuses.Count == 0 &&
                IntegrationBoundary.Files.Statuses == 1 && IntegrationBoundary.Files.Aborts == 1, "status failure lifecycle");
        }
        private static void PersistThenThrow()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.PersistStatusThenThrow = true;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.Files.PersistedStatuses.Count == 1 &&
                IntegrationBoundary.Files.PersistedStatuses[0].Contains("\"passed\":true"), "late persistent status fixture");
            Before("files:status-persisted", "files:status-late-throw"); Before("files:status-late-throw", "evidence:fail");
        }
        private static void OpenWindow()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); LogCapture.Window = 7;
            S1DdsFactoryProfile.FinishRequested(run, profile); Verdict(run, false);
            Check(IntegrationBoundary.CounterReads == 2 && IntegrationBoundary.Stops == 0 &&
                IntegrationBoundary.Files.Lines.Count == 0 && IntegrationBoundary.Files.Aborts == 1, "open window flushed");
        }
        private static void FinishIdentityMismatch()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); SelfTestRun.Current = new SelfTestRun();
            profile.Finish(run); Verdict(run, false);
            Check(IntegrationBoundary.CounterReads == 2 && IntegrationBoundary.Stops == 0 &&
                IntegrationBoundary.Files.Aborts == 1 && run.Ev.LastReason == "profile-refused:run-identity", "identity mismatch did not stop without flush");
        }
        private static void NullProfile()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile.FinishRequested(run, null); Verdict(run, false); NoBoundaries();
            Check(run.Ev.LastReason == "profile-refused:not-started", "null profile outcome");
        }
        private static void FinishOnceSuccess()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); S1DdsFactoryProfile.FinishRequested(run, profile);
            string calls = IntegrationBoundary.Calls(); LogCapture.Window = 9;
            S1DdsFactoryProfile.FinishRequested(run, profile); profile.Finish(run); Verdict(run, true);
            Check(IntegrationBoundary.Calls() == calls && IntegrationBoundary.Gates == 1 && IntegrationBoundary.Stops == 1,
                "successful Finish repeated work");
        }
        private static void FinishOnceRefused()
        {
            SelfTestRun run = new SelfTestRun(); S1DdsFactoryProfile profile = Ready(run); IntegrationBoundary.StopResult = false;
            S1DdsFactoryProfile.FinishRequested(run, profile); string calls = IntegrationBoundary.Calls(); IntegrationBoundary.StopResult = true;
            S1DdsFactoryProfile.FinishRequested(run, profile); profile.Finish(run); Verdict(run, false);
            Check(IntegrationBoundary.Calls() == calls && IntegrationBoundary.Gates == 1 && IntegrationBoundary.Stops == 1,
                "refused Finish repeated work");
        }
    }
}
