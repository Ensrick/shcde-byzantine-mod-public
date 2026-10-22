using System;
using System.Globalization;

namespace ByzantineSelfTest
{
    // Specific finite S1 coordinator. Fixtures link this file and the real phase state,
    // substituting only the installer, counter read and checked output boundaries.
    internal sealed class DdsProfileSnapshot
    {
        internal readonly long[] Uploads, Created, Failures;
        internal DdsProfileSnapshot(long[] uploads, long[] created, long[] failures)
        {
            if (uploads == null || created == null || failures == null ||
                uploads.Length != 2 || created.Length != 2 || failures.Length != 2)
                throw new InvalidOperationException("Two owner counters required.");
            Uploads = (long[])uploads.Clone(); Created = (long[])created.Clone(); Failures = (long[])failures.Clone();
            for (int i = 0; i < 2; i++)
                if (Uploads[i] < 0 || Created[i] < 0 || Failures[i] < 0)
                    throw new InvalidOperationException("Negative counter.");
        }
    }

    internal interface IDdsProfileOutput
    {
        void WriteLine(string line);
        void Complete(int expectedLines);
        void WriteStatus(string status);
        void Abort();
    }

    internal sealed class DdsProfileSession
    {
        private readonly DdsFactoryPhaseState state;
        private readonly Func<DdsProfileSnapshot> read;
        private readonly IDdsProfileOutput output;
        private readonly Func<bool> install, stop;
        private readonly string ownerIdentities;
        private DdsProfileSnapshot initial, baseline, final;
        private bool startAttempted, started, finishAttempted, result;
        private string reason = "not-started";
        internal string Reason { get { return reason; } }
        internal readonly int[] OwnerRecords = new int[2];

        internal DdsProfileSession(DdsFactoryPhaseState phaseState, Func<DdsProfileSnapshot> counterRead,
            IDdsProfileOutput checkedOutput, Func<bool> installOnce, Func<bool> stopAndFlush, string ownerIdentityJson = null)
        {
            state = phaseState ?? throw new ArgumentNullException(nameof(phaseState));
            read = counterRead ?? throw new ArgumentNullException(nameof(counterRead));
            output = checkedOutput ?? throw new ArgumentNullException(nameof(checkedOutput));
            install = installOnce ?? throw new ArgumentNullException(nameof(installOnce));
            stop = stopAndFlush ?? throw new ArgumentNullException(nameof(stopAndFlush));
            if (ownerIdentityJson != null && ownerIdentityJson.Length > 1024) throw new InvalidOperationException("Owner identity status bound.");
            ownerIdentities = ownerIdentityJson ?? "null";
        }

        internal bool Start()
        {
            if (finishAttempted) return false;
            if (startAttempted) return started;
            startAttempted = true;
            try
            {
                initial = read(); RequireSnapshot(initial);
                if (!install()) throw new InvalidOperationException("install");
                baseline = read(); RequireSnapshot(baseline);
                if (!Equal(initial, baseline)) throw new InvalidOperationException("setup-counters-changed");
                if (!state.Enabled || state.Faults != DdsProbeFault.None || state.Count != 0 || !state.ContextClear)
                    throw new InvalidOperationException("setup-state");
                started = true; reason = "capturing"; return true;
            }
            catch (Exception)
            {
                state.Stop(); reason = "profile-refused:setup-or-counter-contract"; return false;
            }
        }

        internal bool Finish(bool windowClosed)
        {
            if (finishAttempted) return result;
            finishAttempted = true; state.Stop();
            bool safe = windowClosed && state.ContextClear;
            bool ok = started && safe;
            if (!started) reason = "profile-refused:setup-or-counter-contract";
            else if (!safe) reason = "profile-refused:open-window-or-context";
            try
            {
                if (safe && started)
                {
                    // Stop/flush happens exactly once here, after the scenario window closes.
                    // Consume the final Boolean: an earlier terminal line is not a verdict.
                    final = read(); RequireSnapshot(final);
                    if (!stop()) { ok = false; reason = "profile-refused:probe-terminal"; }
                    if (!Coverage()) { ok = false; reason = "profile-refused:owner-counter-coverage"; }
                    output.Complete(checked(4 * state.Count + DdsFactoryPhaseState.TerminalLineLimit));
                }
                else output.Abort();
            }
            catch (Exception) { ok = false; reason = "profile-refused:counter-or-output"; TryAbort(); }
            if (ok) reason = "owned-factory-leaf-samples-qualified";
            try { output.WriteStatus(Status(ok)); }
            catch (Exception) { ok = false; reason = "profile-refused:status-output"; TryAbort(); }
            result = ok; return result;
        }

        private bool Coverage()
        {
            if (state.Faults != DdsProbeFault.None || !state.ContextClear || state.Count <= 0 ||
                state.Count > DdsFactoryPhaseState.Capacity || state.OwnerCalls != state.Count ||
                state.OwnerReturns != state.Count || state.OwnerFailures != 0 || state.MissingFactories != 0)
                return false;
            for (int i = 0; i < state.Count; i++)
            {
                DdsPhaseRecord record = state.Record(i);
                if (!record.Complete || !record.Qualified || record.Owner < 1 || record.Owner > 2) return false;
                OwnerRecords[record.Owner - 1]++;
            }
            for (int i = 0; i < 2; i++)
            {
                if (OwnerRecords[i] <= 0) return false;
                if (final.Uploads[i] < baseline.Uploads[i] || final.Created[i] < baseline.Created[i] ||
                    final.Failures[i] < baseline.Failures[i]) return false;
                if (checked(final.Uploads[i] - baseline.Uploads[i]) != OwnerRecords[i] ||
                    checked(final.Created[i] - baseline.Created[i]) != OwnerRecords[i] ||
                    checked(final.Failures[i] - baseline.Failures[i]) != 0) return false;
            }
            return true;
        }

        private void TryAbort() { try { output.Abort(); } catch (Exception) { } }
        private static void RequireSnapshot(DdsProfileSnapshot value)
        { if (value == null) throw new InvalidOperationException("Counter snapshot unavailable."); }
        private static bool Equal(DdsProfileSnapshot a, DdsProfileSnapshot b)
        {
            for (int i = 0; i < 2; i++)
                if (a.Uploads[i] != b.Uploads[i] || a.Created[i] != b.Created[i] || a.Failures[i] != b.Failures[i]) return false;
            return true;
        }
        private static string N(long value) { return value.ToString(CultureInfo.InvariantCulture); }
        private string Counters(DdsProfileSnapshot value)
        {
            if (value == null) return "null";
            return "[{\"owner\":1,\"uploads\":" + N(value.Uploads[0]) + ",\"created\":" + N(value.Created[0]) +
                ",\"failures\":" + N(value.Failures[0]) + "},{\"owner\":2,\"uploads\":" + N(value.Uploads[1]) +
                ",\"created\":" + N(value.Created[1]) + ",\"failures\":" + N(value.Failures[1]) + "}]";
        }
        private string Deltas()
        {
            if (baseline == null || final == null) return "null";
            return "[{\"owner\":1,\"uploads\":" + N(final.Uploads[0] - baseline.Uploads[0]) + ",\"created\":" + N(final.Created[0] - baseline.Created[0]) +
                ",\"failures\":" + N(final.Failures[0] - baseline.Failures[0]) + "},{\"owner\":2,\"uploads\":" + N(final.Uploads[1] - baseline.Uploads[1]) +
                ",\"created\":" + N(final.Created[1] - baseline.Created[1]) + ",\"failures\":" + N(final.Failures[1] - baseline.Failures[1]) + "}]";
        }
        private string Status(bool passed)
        {
            return "{\"schema\":\"dds-factory-profile-status/1\",\"passed\":" + (passed ? "true" : "false") +
                ",\"reason\":\"" + reason + "\",\"initial\":" + Counters(initial) + ",\"baseline\":" + Counters(baseline) +
                ",\"final\":" + Counters(final) + ",\"deltas\":" + Deltas() + ",\"owner_identities\":" + ownerIdentities + ",\"owner_records\":[" + N(OwnerRecords[0]) + "," + N(OwnerRecords[1]) +
                "],\"records\":" + N(state.Count) + ",\"faults\":" + N((int)state.Faults) +
                ",\"raw_pre_se_owner_coverage\":false,\"same_clock_frame_join\":false,\"standing_heraldry_included\":false," +
                "\"counter_snapshot_atomic\":false,\"loaded_getter_raw_body_compared\":false,\"hook_lifetime\":\"process-exit\",\"authority\":\"checked-sidecar-and-required-evidence-END\"}";
        }
    }
}
