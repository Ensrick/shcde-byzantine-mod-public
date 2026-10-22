using ByzantineSelfTest;
using System;
using System.Collections.Generic;

// Actual public delegate identity contracts only. No callback, native entry, SDK loader,
// MethodInfo stand-in or claim of reproducing Mono's internal reflection allocation is used.
internal static class DelegateFactoryIdentityChecks
{
    private delegate int FactoryFunction();
    private delegate int DifferentFactoryFunction();
    private static int staticInvocations;
    private static readonly List<Receiver> receivers = new List<Receiver>();

    internal static int Run()
    {
        staticInvocations = 0;
        receivers.Clear();
        var cases = new (string Name, Action Body)[] {
            ("Static.FreshDistinctSameMethodAccepted", StaticPositive),
            ("Instance.FreshDistinctSameTargetMethodAccepted", InstancePositive),
            ("SingleCast.SameDelegateObjectAccepted", SameObject),
            ("Null.ExpectedTypeRefused", () => Refused(null, FreshStatic(), FreshStatic())),
            ("Null.CachedRefused", () => { Refused(typeof(FactoryFunction), null, FreshStatic()); Refused(typeof(FactoryFunction), null, null); }),
            ("Null.RecreatedRefused", () => Refused(typeof(FactoryFunction), FreshStatic(), null)),
            ("Type.NonExactExpectedRefused", ExpectedType),
            ("Type.DifferentRecreatedConcreteTypeRefused", () => Refused(typeof(FactoryFunction), FreshStatic(), new DifferentFactoryFunction(StaticFirst))),
            ("Type.DifferentCachedConcreteTypeRefused", () => Refused(typeof(FactoryFunction), new DifferentFactoryFunction(StaticFirst), FreshStatic())),
            ("Method.DifferentStaticMethodsRefused", () => Refused(typeof(FactoryFunction), FreshStatic(), new FactoryFunction(StaticSecond))),
            ("Method.DifferentInstanceMethodsRefused", InstanceMethods),
            ("Target.EqualValuedDistinctTargetsRefused", InstanceTargets),
            ("Kind.StaticVersusInstanceRefused", () => Refused(typeof(FactoryFunction), FreshStatic(), new FactoryFunction(NewReceiver().First))),
            ("InvocationList.CachedMulticastRefused", CachedMulticast),
            ("InvocationList.RecreatedMulticastRefused", RecreatedMulticast),
            ("InvocationList.EqualMulticastsRefused", EqualMulticasts),
            ("Callbacks.NeverInvoked", NoInvocations)
        };
        var failures = new List<string>();
        foreach (var test in cases)
        {
            try
            {
                test.Body();
                NoInvocations();
                Console.WriteLine("PASS FACTORY " + test.Name);
            }
            catch (Exception ex)
            {
                failures.Add(test.Name);
                Console.WriteLine("FAIL FACTORY " + test.Name + " :: " + ex.GetType().Name + ": " + ex.Message);
            }
        }
        Console.WriteLine("DelegateFactoryIdentityChecks: " + (cases.Length - failures.Count) + " PASS, " + failures.Count + " FAIL");
        Console.WriteLine("FACTORY_FAILED_NAMES=" + string.Join(",", failures));
        return cases.Length == 17 && failures.Count == 0 ? 0 : 1;
    }

    private static void Check(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }

    private static void Accepted(Type expected, Delegate cached, Delegate recreated) =>
        Check(S3PreparedIdentityPolicy.SameSingleCastDelegate(expected, cached, recreated), "Actual policy refused matching single-cast delegates.");

    private static void Refused(Type expected, Delegate cached, Delegate recreated) =>
        Check(!S3PreparedIdentityPolicy.SameSingleCastDelegate(expected, cached, recreated), "Actual policy admitted a nonmatching or non-single-cast delegate.");

    private static FactoryFunction FreshStatic() => new FactoryFunction(StaticFirst);
    private static int StaticFirst() { staticInvocations++; return 17; }
    private static int StaticSecond() { staticInvocations++; return 29; }

    private static Receiver NewReceiver()
    {
        var receiver = new Receiver(7);
        receivers.Add(receiver);
        return receiver;
    }

    private sealed class Receiver
    {
        private readonly int key;
        internal int Invocations { get; private set; }
        internal Receiver(int key) { this.key = key; }
        internal int First() { Invocations++; return 17; }
        internal int Second() { Invocations++; return 29; }
        public override bool Equals(object obj) => obj is Receiver other && key == other.key;
        public override int GetHashCode() => key;
    }

    private static void StaticPositive()
    {
        FactoryFunction cached = FreshStatic(), recreated = FreshStatic();
        Check(!ReferenceEquals(cached, recreated), "Fixture must use fresh distinct delegate objects.");
        Accepted(typeof(FactoryFunction), cached, recreated);
    }

    private static void InstancePositive()
    {
        Receiver receiver = NewReceiver();
        var cached = new FactoryFunction(receiver.First);
        var recreated = new FactoryFunction(receiver.First);
        Check(!ReferenceEquals(cached, recreated), "Fixture must use fresh distinct instance delegates.");
        Accepted(typeof(FactoryFunction), cached, recreated);
    }

    private static void SameObject()
    {
        FactoryFunction cached = FreshStatic();
        Accepted(typeof(FactoryFunction), cached, cached);
    }

    private static void ExpectedType()
    {
        foreach (Type expected in new[] { typeof(Delegate), typeof(MulticastDelegate), typeof(object), typeof(DifferentFactoryFunction) })
            Refused(expected, FreshStatic(), FreshStatic());
    }

    private static void InstanceMethods()
    {
        Receiver receiver = NewReceiver();
        Refused(typeof(FactoryFunction), new FactoryFunction(receiver.First), new FactoryFunction(receiver.Second));
    }

    private static void InstanceTargets()
    {
        Receiver first = NewReceiver(), second = NewReceiver();
        Check(!ReferenceEquals(first, second) && first.Equals(second), "Equal-valued targets must still be different objects.");
        Refused(typeof(FactoryFunction), new FactoryFunction(first.First), new FactoryFunction(second.First));
    }

    private static void CachedMulticast()
    {
        FactoryFunction single = FreshStatic();
        Refused(typeof(FactoryFunction), Delegate.Combine(single, FreshStatic()), single);
    }

    private static void RecreatedMulticast()
    {
        FactoryFunction single = FreshStatic();
        Refused(typeof(FactoryFunction), single, Delegate.Combine(single, FreshStatic()));
    }

    private static void EqualMulticasts()
    {
        Delegate cached = Delegate.Combine(FreshStatic(), FreshStatic());
        Delegate recreated = Delegate.Combine(FreshStatic(), FreshStatic());
        Check(!ReferenceEquals(cached, recreated) && cached.Equals(recreated), "Fixture must exercise distinct equal multicast delegates.");
        Refused(typeof(FactoryFunction), cached, recreated);
    }

    private static void NoInvocations()
    {
        Check(staticInvocations == 0, "Identity qualification invoked a static callback.");
        foreach (Receiver receiver in receivers)
            Check(receiver.Invocations == 0, "Identity qualification invoked an instance callback.");
    }
}
