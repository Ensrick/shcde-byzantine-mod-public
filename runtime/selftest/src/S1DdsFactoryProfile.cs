using System;
using System.Runtime.CompilerServices;

namespace ByzantineSelfTest
{
    // One S1 diagnostic, outside originals: exact admission, A/B/C counters and Finish-only publication.
    internal sealed class S1DdsFactoryProfile
    {
        internal const string CheckName = "S1 owned DDS factory phases";
        private readonly SelfTestRun run;
        private DdsProfileSession session;
        private bool reported;
        private string refusal = "profile-refused:not-started";

        private S1DdsFactoryProfile(SelfTestRun owner) { run = owner; }

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static bool TryStart(SelfTestRun run, out S1DdsFactoryProfile profile)
        {
            profile = null;
            if (run == null || run != SelfTestRun.Current || run.Decision.Mode != GuardMode.Active ||
                run.Decision.Scenario != "S1" || run.Decision.GraphicsStartup ||
                !run.Decision.S1DdsFactoryProfile || run.Decision.S1DdsBodyPreflight) return false;
            profile = new S1DdsFactoryProfile(run);
            try
            {
                DdsQualifiedTargets qualified;
                // No historical PASS or independent target resolution can issue this capability.
                // Its factory reruns the current process's complete owner + eleven-body admission.
                if (!S1DdsLoadedBodyPreflight.TryQualifyForProfile(run, out qualified))
                { profile.refusal = "profile-refused:loaded-body-gate"; return false; }
                return profile.StartQualified(qualified);
            }
            catch (Exception)
            { profile.refusal = "profile-refused:setup"; return false; }
        }

        // Keep typed Hook/Pfim/Unity setup behind the successfully returned metadata capability.
        [MethodImpl(MethodImplOptions.NoInlining)]
        private bool StartQualified(DdsQualifiedTargets qualified)
        {
            if (qualified == null || !qualified.IsFor(run.Decision))
                throw new InvalidOperationException("Qualified DDS targets belong to another run.");
            var counters = new DdsProfileCounters(qualified.UnitsAssembly, qualified.PreviewAssembly);
            var files = new DdsProfileFiles(run.Decision.RunDir);
            try
            {
                var state = new DdsFactoryPhaseState(new DdsPhaseClock());
                var probe = new DdsFactoryPhaseProbe(state, files.WriteLine);
                string installReason = null;
                session = new DdsProfileSession(state, counters.Read, files,
                    () => probe.TryInstall(run.Decision, name => Environment.GetEnvironmentVariable(name), qualified, out installReason),
                    probe.StopAndFlush, counters.OwnerIdentityJson);
                if (!session.Start()) { refusal = session.Reason; return false; }
                refusal = "capturing";
                run.Ev.Json("type", "s1-dds-profile", "stage", "capture-started-before-editor-map",
                    "owners", 2, "targets", 6, "record_cap", 160, "record_line_cap", 640, "terminal_line_cap", 4,
                    "hook_lifetime", "process-exit", "capture_baseline", "after-install-before-editor-demand",
                    "historical_gate_reused", false, "same_clock_frame_join", false, "heraldry_included", false);
                return true;
            }
            catch (Exception)
            {
                // Before session construction there are no Hooks. Once constructed, Start contains
                // failures and disables capture; returned Hook objects remain held by the probe.
                if (session == null) { try { files.Abort(); } catch (Exception) { } }
                throw;
            }
        }

        internal static void FinishRequested(SelfTestRun run, S1DdsFactoryProfile profile)
        {
            if (!run.Decision.S1DdsFactoryProfile) return;
            if (profile == null)
            { run.Ev.Fail(CheckName, "profile-refused:not-started"); return; }
            profile.Finish(run);
        }

        internal void Finish(SelfTestRun current)
        {
            if (reported) return;
            reported = true;
            bool passed = false;
            try
            {
                if (current != run || current != SelfTestRun.Current)
                {
                    if (session != null) session.Finish(false);
                    refusal = "profile-refused:run-identity";
                }
                else if (session != null)
                {
                    // The final Boolean includes late sink/flush/close/status readback failures.
                    // A passed:true sidecar or earlier terminal row alone is never authoritative.
                    passed = session.Finish(LogCapture.Window == -1);
                    refusal = session.Reason;
                }
            }
            catch (Exception) { refusal = "profile-refused:finalization"; }
            if (passed) current.Ev.Pass(CheckName, refusal + "; checked sidecars; two owners; GPU completion unobserved; no exact frame join");
            else current.Ev.Fail(CheckName, refusal);
        }
    }
}
