using System;
using System.Collections.Generic;
using System.Reflection;

namespace ByzantineSelfTest
{
    // Explicit substitutes for the coordinator's external boundaries. These types must
    // never be compiled into the self-test plugin or together with their real counterparts.
    internal static class IntegrationBoundary
    {
        internal static readonly List<string> Trace = new List<string>();
        internal static readonly long[] Uploads = new long[2], Created = new long[2], Failures = new long[2];
        internal static int Gates, CounterConstructors, CounterReads, FileConstructors, ProbeConstructors;
        internal static int Installs, Stops, MapEntries, ThrowCounterReadAt;
        internal static bool GateResult, ThrowGate, NullCapability, CapabilityMatches, ThrowCounterConstructor, ThrowFileConstructor;
        internal static bool ThrowProbeConstructor, InstallResult, ThrowInstall, StopResult, ThrowStop;
        internal static bool DriftDuringInstall, ThrowComplete, ThrowStatus, PersistStatusThenThrow, ThrowCaptureJson;
        internal static DdsQualifiedTargets Capability;
        internal static DdsFactoryPhaseState PhaseState;
        internal static DdsProfileFiles Files;
        internal static DdsFactoryPhaseProbe Probe;

        internal static void Reset()
        {
            Cleanup(); Trace.Clear();
            Array.Clear(Uploads, 0, 2); Array.Clear(Created, 0, 2); Array.Clear(Failures, 0, 2);
            Gates = CounterConstructors = CounterReads = FileConstructors = ProbeConstructors = 0;
            Installs = Stops = MapEntries = ThrowCounterReadAt = 0;
            GateResult = CapabilityMatches = InstallResult = StopResult = true;
            ThrowGate = NullCapability = ThrowCounterConstructor = ThrowFileConstructor = false;
            ThrowProbeConstructor = ThrowInstall = ThrowStop = DriftDuringInstall = false;
            ThrowComplete = ThrowStatus = PersistStatusThenThrow = ThrowCaptureJson = false;
            Capability = null; PhaseState = null; Files = null; Probe = null;
            SelfTestRun.Current = null; LogCapture.Window = -1;
        }

        internal static void Cleanup()
        {
            if (PhaseState == null) return;
            PhaseState.Stop();
            if (!PhaseState.ContextClear) PhaseState.ExitOwner(false);
        }

        internal static void Require(bool condition, string message)
        { if (!condition) throw new InvalidOperationException(message); }

        internal static GuardDecision Decision(bool profile, bool metadata)
        {
            const string id = "mono012-fixture";
            return SelfTestGuard.Decide(new[] {
                "-byz-selftest", "C:\\fixture\\mono012", "-byz-run", id, "-byz-scenario", "S1"
            }, true, name => name == SelfTestGuard.EnvRun ? id :
                name == SelfTestGuard.EnvS1DdsFactoryRun ? (profile ? id : null) :
                name == SelfTestGuard.EnvS1DdsBodyRun ? (metadata ? id : null) : null,
                path => true);
        }

        // This is a deliberately tiny simulated caller, not the actual Unity-dependent
        // SelfTestRun implementation. The actual Census/Finish seam also needs source review.
        internal static bool StartAtFixtureCensus(SelfTestRun run, out S1DdsFactoryProfile profile)
        {
            if (!S1DdsFactoryProfile.TryStart(run, out profile))
            {
                Trace.Add("caller:finish-before-map");
                S1DdsFactoryProfile.FinishRequested(run, profile);
                return false;
            }
            MapEntries++; Trace.Add("caller:map"); return true;
        }

        internal static void Sample(int owner)
        {
            DdsFactoryPhaseState state = PhaseState;
            Require(state != null && state.Enabled, "real phase state is not capturing");
            object input = new object(), receiver = new object();
            Require(state.EnterOwner(owner, input), "owner admission");
            try
            {
                int factory = state.EnterFactory(input);
                Require(factory >= 0, "factory admission");
                int create = state.EnterLeaf(DdsLeaf.Create, input);
                Require(create == factory, "Create admission");
                state.ExitLeaf(create, DdsLeaf.Create, true, true);
                int raw = state.EnterLeaf(DdsLeaf.Raw, receiver);
                Require(raw == factory, "Raw admission");
                state.RawArguments(raw, 64);
                state.ExitLeaf(raw, DdsLeaf.Raw, true, true);
                int apply = state.EnterLeaf(DdsLeaf.Apply, receiver);
                Require(apply == factory, "Apply admission");
                state.ApplyArguments(apply, false, true);
                state.ExitLeaf(apply, DdsLeaf.Apply, true, true);
                state.ExitFactory(factory, receiver, true);
            }
            finally { state.ExitOwner(true); }
            Uploads[owner - 1]++; Created[owner - 1]++;
            Trace.Add("sample:" + owner);
        }

        internal static void BothOwners() { Sample(1); Sample(2); }

        internal static string Calls()
        {
            return Gates + "/" + CounterConstructors + "/" + CounterReads + "/" + FileConstructors +
                "/" + ProbeConstructors + "/" + Installs + "/" + Stops + "/" +
                (Files == null ? "no-files" : Files.Calls());
        }
    }

    internal sealed class SelfTestRun
    {
        internal static SelfTestRun Current;
        internal readonly GuardDecision Decision;
        internal readonly IntegrationEvidence Ev = new IntegrationEvidence();
        internal SelfTestRun(GuardDecision decision = null)
        { Decision = decision ?? IntegrationBoundary.Decision(true, false); Current = this; }
    }

    internal sealed class IntegrationEvidence
    {
        internal int Passes, Fails, JsonCalls;
        internal string LastCheck, LastReason;
        internal void Json(params object[] fields)
        {
            JsonCalls++; IntegrationBoundary.Trace.Add("evidence:capture-json");
            if (IntegrationBoundary.ThrowCaptureJson) throw new InvalidOperationException("fixture capture evidence");
        }
        internal void Pass(string check, string reason)
        {
            Passes++; LastCheck = check; LastReason = reason;
            IntegrationBoundary.Trace.Add("evidence:pass");
        }
        internal void Fail(string check, string reason)
        {
            Fails++; LastCheck = check; LastReason = reason;
            IntegrationBoundary.Trace.Add("evidence:fail");
        }
    }

    internal static class LogCapture { internal static int Window = -1; }

    // Fake receipt: it proves only fixture ordering and capability forwarding. It does
    // not represent any admitted installed owner, method body, module or native ABI.
    internal sealed class DdsQualifiedTargets
    {
        private readonly GuardDecision decision;
        internal DdsQualifiedTargets(GuardDecision owner) { decision = owner; }
        internal bool IsFor(GuardDecision owner)
        {
            IntegrationBoundary.Trace.Add("capability:check");
            return IntegrationBoundary.CapabilityMatches && ReferenceEquals(owner, decision);
        }
        internal Assembly UnitsAssembly { get { return typeof(DdsQualifiedTargets).Assembly; } }
        internal Assembly PreviewAssembly { get { return typeof(DdsQualifiedTargets).Assembly; } }
    }

    internal static class S1DdsLoadedBodyPreflight
    {
        internal static bool TryQualifyForProfile(SelfTestRun run, out DdsQualifiedTargets qualified)
        {
            IntegrationBoundary.Gates++; IntegrationBoundary.Trace.Add("gate"); qualified = null;
            if (IntegrationBoundary.ThrowGate) throw new InvalidOperationException("fixture gate");
            if (!IntegrationBoundary.GateResult) return false;
            if (!IntegrationBoundary.NullCapability)
                IntegrationBoundary.Capability = qualified = new DdsQualifiedTargets(run.Decision);
            return true;
        }
    }

    internal sealed class DdsProfileCounters
    {
        internal readonly string OwnerIdentityJson = "[{\"owner\":1,\"fixture\":true},{\"owner\":2,\"fixture\":true}]";
        internal DdsProfileCounters(Assembly units, Assembly preview)
        {
            IntegrationBoundary.CounterConstructors++; IntegrationBoundary.Trace.Add("counter:construct");
            IntegrationBoundary.Require(IntegrationBoundary.Gates == 1 && IntegrationBoundary.Capability != null &&
                units != null && preview != null, "counter binding before qualification");
            if (IntegrationBoundary.ThrowCounterConstructor) throw new InvalidOperationException("fixture counter binding");
        }
        internal DdsProfileSnapshot Read()
        {
            IntegrationBoundary.CounterReads++;
            IntegrationBoundary.Trace.Add("counter:read:" + IntegrationBoundary.CounterReads);
            if (IntegrationBoundary.CounterReads == IntegrationBoundary.ThrowCounterReadAt)
                throw new InvalidOperationException("fixture counter read");
            return new DdsProfileSnapshot(IntegrationBoundary.Uploads, IntegrationBoundary.Created, IntegrationBoundary.Failures);
        }
    }

    internal sealed class DdsProfileFiles : IDdsProfileOutput
    {
        internal readonly List<string> Lines = new List<string>(), PersistedStatuses = new List<string>();
        internal int Completes, Statuses, Aborts, ExpectedLines;
        internal DdsProfileFiles(string runDir)
        {
            IntegrationBoundary.FileConstructors++; IntegrationBoundary.Trace.Add("files:construct");
            if (IntegrationBoundary.ThrowFileConstructor) throw new InvalidOperationException("fixture file creation");
            IntegrationBoundary.Files = this;
        }
        public void WriteLine(string line)
        {
            IntegrationBoundary.Require(line != null && line.Length <= 4096, "fixture row bound");
            Lines.Add(line);
        }
        public void Complete(int expectedLines)
        {
            Completes++; ExpectedLines = expectedLines; IntegrationBoundary.Trace.Add("files:complete");
            if (IntegrationBoundary.ThrowComplete || expectedLines != Lines.Count)
                throw new InvalidOperationException("fixture close");
        }
        public void WriteStatus(string status)
        {
            Statuses++; IntegrationBoundary.Trace.Add("files:status-attempt");
            IntegrationBoundary.Require(status != null && status.Length <= 4096 && status.StartsWith("{") && status.EndsWith("}"),
                "fixture status bound");
            if (IntegrationBoundary.ThrowStatus) throw new InvalidOperationException("fixture status before persistence");
            PersistedStatuses.Add(status); IntegrationBoundary.Trace.Add("files:status-persisted");
            if (IntegrationBoundary.PersistStatusThenThrow)
            {
                IntegrationBoundary.Trace.Add("files:status-late-throw");
                throw new InvalidOperationException("fixture status after persistence");
            }
        }
        public void Abort() { Aborts++; IntegrationBoundary.Trace.Add("files:abort"); }
        internal string Calls() { return Lines.Count + "/" + Completes + "/" + Statuses + "/" + Aborts; }
    }

    internal sealed class DdsFactoryPhaseProbe
    {
        private readonly DdsFactoryPhaseState state;
        private readonly Action<string> sink;
        internal bool PartialInstallSentinelRetained;
        internal DdsFactoryPhaseProbe(DdsFactoryPhaseState phaseState, Action<string> output)
        {
            IntegrationBoundary.ProbeConstructors++; IntegrationBoundary.Trace.Add("probe:construct");
            state = phaseState; sink = output; IntegrationBoundary.PhaseState = state; IntegrationBoundary.Probe = this;
            if (IntegrationBoundary.ThrowProbeConstructor) throw new InvalidOperationException("fixture probe construction");
        }
        internal bool TryInstall(GuardDecision guard, Func<string, string> environment,
            DdsQualifiedTargets qualified, out string reason)
        {
            IntegrationBoundary.Installs++; IntegrationBoundary.Trace.Add("probe:install"); reason = "fixture-install";
            IntegrationBoundary.Require(qualified != null && ReferenceEquals(qualified, IntegrationBoundary.Capability) &&
                environment != null && guard.S1DdsFactoryProfile, "capability was not forwarded to installer");
            // No environment read and no Hook: this is an in-memory partial-setup sentinel.
            PartialInstallSentinelRetained = true; state.Start();
            if (IntegrationBoundary.DriftDuringInstall) IntegrationBoundary.Uploads[0]++;
            if (IntegrationBoundary.ThrowInstall) throw new InvalidOperationException("fixture installer");
            return IntegrationBoundary.InstallResult;
        }
        internal bool StopAndFlush()
        {
            IntegrationBoundary.Stops++; IntegrationBoundary.Trace.Add("probe:stop");
            IntegrationBoundary.Require(!state.Enabled && state.ContextClear, "flush before state stopped/context closed");
            if (IntegrationBoundary.ThrowStop) throw new InvalidOperationException("fixture stop");
            int rowCount = checked(4 * state.Count + DdsFactoryPhaseState.TerminalLineLimit);
            for (int i = 0; i < rowCount; i++)
            {
                bool reserved = i < 4 * state.Count ? state.ReserveRecordLine() : state.ReserveTerminalLine();
                IntegrationBoundary.Require(reserved, "fixture row budget");
                // An accepted earlier terminal-looking row is intentionally not the verdict.
                sink(i == rowCount - 1 ? "{\"fixture_terminal\":true,\"passed\":true}" : "{\"fixture_row\":true}");
            }
            return IntegrationBoundary.StopResult;
        }
    }
}
