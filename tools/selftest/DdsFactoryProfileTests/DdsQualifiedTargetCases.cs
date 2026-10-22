// Separate source-only host profile: link actual DdsQualifiedTargets.cs + SelfTestGuard.cs ONLY.
// The tiny run/gate below replace qualification; they must not coexist with IntegrationFixtureBoundary.
using System;
using System.Reflection;

namespace ByzantineSelfTest
{
    internal sealed class SelfTestRun
    {
        internal static SelfTestRun Current;
        internal GuardDecision Decision;
    }

    internal static class S1DdsLoadedBodyPreflight
    {
        internal static bool Success, Throws;
        internal static int Calls;
        internal static MethodInfo[] Methods;
        internal static Assembly[] Owners;
        internal static bool TryQualifyProfileTargets(SelfTestRun run, out MethodInfo[] methods, out Assembly[] owners)
        {
            Calls++; methods = Methods; owners = Owners;
            if (Throws) throw new InvalidOperationException("owned gate fixture refusal");
            return Success;
        }
    }

    internal static class DdsQualifiedTargetCases
    {
        private const string RunId = "dds-capability-owned-1";
        private static int passed, failed;
        private static int Main()
        {
            Case("private_constructor_cannot_be_public_or_internal", () =>
            {
                ConstructorInfo[] constructors = typeof(DdsQualifiedTargets).GetConstructors(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
                Check(constructors.Length == 1 && constructors[0].IsPrivate, "capability constructor is not private");
            });
            Case("gate_false_cannot_issue_capability", () =>
            {
                SelfTestRun run = Setup(); S1DdsLoadedBodyPreflight.Success = false;
                DdsQualifiedTargets value;
                Check(!DdsQualifiedTargets.TryCreateForProfile(run, out value) && value == null && S1DdsLoadedBodyPreflight.Calls == 1, "false gate issued/retried");
            });
            Case("gate_throw_cannot_issue_capability", () =>
            {
                SelfTestRun run = Setup(); DdsQualifiedTargets value = Mint(run);
                S1DdsLoadedBodyPreflight.Throws = true; bool threw = false;
                try { DdsQualifiedTargets.TryCreateForProfile(run, out value); } catch (InvalidOperationException) { threw = true; }
                Check(threw && value == null && S1DdsLoadedBodyPreflight.Calls == 2, "throwing gate retained/issued capability");
            });
            Case("normal_gate_defensive_arrays_preserve_same_six_refs", () =>
            {
                SelfTestRun run = Setup();
                MethodInfo[] expected = (MethodInfo[])S1DdsLoadedBodyPreflight.Methods.Clone();
                Assembly[] owners = (Assembly[])S1DdsLoadedBodyPreflight.Owners.Clone();
                Check(owners[0] != owners[1] && owners[0] != owners[5] && owners[1] != owners[5], "owner slot sentinels must be distinct");
                DdsQualifiedTargets value = Mint(run);
                S1DdsLoadedBodyPreflight.Methods[0] = expected[5];
                S1DdsLoadedBodyPreflight.Owners[0] = owners[1]; S1DdsLoadedBodyPreflight.Owners[1] = owners[5]; S1DdsLoadedBodyPreflight.Owners[5] = owners[0];
                MethodInfo[] first = value.CopyMethods(run.Decision), second = value.CopyMethods(run.Decision);
                Check(first.Length == 6 && second.Length == 6 && !ReferenceEquals(first, second) && value.IsFor(run.Decision), "method copy shape/run differs");
                for (int i = 0; i < 6; i++) Check(ReferenceEquals(first[i], expected[i]) && ReferenceEquals(second[i], expected[i]), "admitted method identity changed");
                first[0] = expected[5];
                Check(ReferenceEquals(value.CopyMethods(run.Decision)[0], expected[0]) &&
                    ReferenceEquals(value.UnitsAssembly, owners[0]) && ReferenceEquals(value.PreviewAssembly, owners[1]) &&
                    ReferenceEquals(value.HookAssembly, owners[5]) && S1DdsLoadedBodyPreflight.Calls == 1, "caller mutated retained arrays or gate replayed");
            });
            Case("different_guard_object_same_runid_refuses", () =>
            {
                SelfTestRun run = Setup(); DdsQualifiedTargets value = Mint(run); GuardDecision other = Decision();
                Check(other.RunId == run.Decision.RunId && !value.IsFor(other), "same-id guard object accepted"); RefuseCopy(value, other);
            });
            Case("replaced_current_run_refuses_old_capability", () =>
            {
                SelfTestRun run = Setup(); DdsQualifiedTargets value = Mint(run);
                SelfTestRun.Current = new SelfTestRun { Decision = Decision() };
                Check(!value.IsFor(run.Decision), "old run capability accepted"); RefuseCopy(value, run.Decision);
            });
            Case("changed_original_runid_refuses", () =>
            {
                SelfTestRun run = Setup(); DdsQualifiedTargets value = Mint(run); run.Decision.RunId = "changed-run";
                Check(!value.IsFor(run.Decision), "mutated run id accepted"); RefuseCopy(value, run.Decision);
            });
            Case("changed_decision_on_same_run_refuses", () =>
            {
                SelfTestRun run = Setup(); GuardDecision original = run.Decision; DdsQualifiedTargets value = Mint(run); run.Decision = Decision();
                Check(!value.IsFor(original) && !value.IsFor(run.Decision), "replaced decision accepted");
                RefuseCopy(value, original); RefuseCopy(value, run.Decision);
            });
            SelfTestRun.Current = null;
            Console.WriteLine("DDS_QUALIFIED_TARGET_FIXTURE_SUMMARY cases=8 passed=" + passed + " failed=" + failed + " boundary=actual_capability_with_stub_gate_not_Mono_qualification target_calls=0 hooks=0");
            return failed == 0 && passed == 8 ? 0 : 1;
        }

        private static SelfTestRun Setup()
        {
            var run = new SelfTestRun { Decision = Decision() }; SelfTestRun.Current = run;
            var methods = new MethodInfo[6];
            for (int i = 0; i < 6; i++)
            {
                methods[i] = typeof(DdsQualifiedTargetCases).GetMethod("Target" + i, BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.DeclaredOnly);
                Check(methods[i] != null, "owned metadata method absent");
            }
            S1DdsLoadedBodyPreflight.Methods = methods;
            S1DdsLoadedBodyPreflight.Owners = new[] { typeof(DdsQualifiedTargetCases).Assembly, typeof(object).Assembly,
                typeof(object).Assembly, typeof(object).Assembly, typeof(object).Assembly, typeof(Uri).Assembly };
            S1DdsLoadedBodyPreflight.Calls = 0; S1DdsLoadedBodyPreflight.Success = true; S1DdsLoadedBodyPreflight.Throws = false;
            return run;
        }
        private static GuardDecision Decision()
        {
            GuardDecision value = SelfTestGuard.Decide(new[] { SelfTestGuard.FlagSelfTest, @"C:\OwnedDdsCapabilityFixture", SelfTestGuard.FlagRun,
                RunId, SelfTestGuard.FlagScenario, "S1" }, true,
                key => key == SelfTestGuard.EnvRun || key == SelfTestGuard.EnvS1DdsFactoryRun ? RunId : null, path => true);
            Check(value.Mode == GuardMode.Active && value.S1DdsFactoryProfile && !value.S1DdsBodyPreflight, "actual profile guard refused fixture");
            return value;
        }
        private static DdsQualifiedTargets Mint(SelfTestRun run)
        { DdsQualifiedTargets value; Check(DdsQualifiedTargets.TryCreateForProfile(run, out value) && value != null, "normal stub gate did not issue"); return value; }
        private static void RefuseCopy(DdsQualifiedTargets value, GuardDecision guard)
        { bool refused = false; try { value.CopyMethods(guard); } catch (InvalidOperationException) { refused = true; } Check(refused, "wrong-run copy accepted"); }
        private static void Case(string label, Action action)
        {
            try { action(); passed++; Console.WriteLine("DDS_QUALIFIED_TARGET_FIXTURE " + label + " PASS"); }
            catch (Exception error) { failed++; Console.WriteLine("DDS_QUALIFIED_TARGET_FIXTURE " + label + " FAIL type=" + error.GetType().FullName); }
        }
        private static void Check(bool yes, string label) { if (!yes) throw new InvalidOperationException(label); }
        // Six owned MethodInfo identity sentinels. They are never called.
        private static void Target0() { } private static void Target1() { } private static void Target2() { }
        private static void Target3() { } private static void Target4() { } private static void Target5() { }
    }
}
