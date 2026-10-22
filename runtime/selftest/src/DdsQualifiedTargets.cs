using System;
using System.Reflection;

namespace ByzantineSelfTest
{
    // Opaque admission result. No caller supplies methods or constructs a successful value.
    // Only the fresh shared gate's normal return can reach the private constructor below.
    internal sealed class DdsQualifiedTargets
    {
        private readonly SelfTestRun run;
        private readonly GuardDecision decision;
        private readonly string runId;
        private readonly MethodInfo[] methods;
        private readonly Assembly[] owners;

        private DdsQualifiedTargets(SelfTestRun admittedRun, MethodInfo[] admittedMethods, Assembly[] admittedOwners)
        {
            run = admittedRun; decision = admittedRun.Decision; runId = decision.RunId;
            methods = (MethodInfo[])admittedMethods.Clone();
            owners = (Assembly[])admittedOwners.Clone();
        }

        internal static bool TryCreateForProfile(SelfTestRun run, out DdsQualifiedTargets targets)
        {
            targets = null;
            MethodInfo[] methods; Assembly[] owners;
            if (!S1DdsLoadedBodyPreflight.TryQualifyProfileTargets(run, out methods, out owners)) return false;
            targets = new DdsQualifiedTargets(run, methods, owners);
            return true;
        }

        internal Assembly UnitsAssembly { get { return owners[0]; } }
        internal Assembly PreviewAssembly { get { return owners[1]; } }
        internal Assembly HookAssembly { get { return owners[5]; } }

        internal bool IsFor(GuardDecision guard)
        {
            return ReferenceEquals(SelfTestRun.Current, run) && ReferenceEquals(run.Decision, decision) &&
                ReferenceEquals(guard, decision) && string.Equals(guard.RunId, runId, StringComparison.Ordinal);
        }

        internal MethodInfo[] CopyMethods(GuardDecision guard)
        {
            if (!IsFor(guard)) throw new InvalidOperationException("Qualified DDS targets belong to another run.");
            return (MethodInfo[])methods.Clone();
        }
    }
}
