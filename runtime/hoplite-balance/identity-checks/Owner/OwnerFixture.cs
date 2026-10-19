using System;
using System.Collections.Generic;
using System.Reflection;

// An explicitly controlled owner in a separate assembly. This is not a copy of
// Preview's production owner and reads no game, SDK, or native unit memory.
public static class IdentityOwnerFixture
{
    public static Type Preview => typeof(ControlledPreview);
    public static Type MissingField => typeof(WithoutField);
    public static object NewOwner() => new ControlledIdentityOwner();
    public static void Activate(object owner) { ControlledPreview.Set(owner); }
    public static void ActivateMissingMethod() { Activate(new NoMethod()); }
    public static void ActivateWrongReturn() { Activate(new WrongReturn()); }
    public static void ActivateWrongParameters() { Activate(new WrongParameters()); }
    public static void ActivateWidenedParameter() { Activate(new WidenedParameter()); }
    public static void ActivateRefParameters() { Activate(new RefParameters()); }
    public static void Reset()
    { Calls = 0; throwOnRead = nested = false; onRead = null; Activate(NewOwner()); }
    public static void Set(int slot, uint global, bool exactCarrier, bool tagged)
    {
        // Constructed output records; these values do not establish native rules.
        ((ControlledIdentityOwner)ControlledPreview.Current).Set(slot, unchecked((int)global), exactCarrier && tagged);
    }
    public static int Calls { get; private set; }
    public static void ClearCalls() { Calls = 0; }
    public static void ThrowOnRead(bool enabled) { throwOnRead = enabled; }
    public static void OnRead(Action callback) { onRead = callback; }
    private static bool throwOnRead, nested;
    private static Action onRead;
    internal static void NotifyRead()
    {
        Calls++;
        if (throwOnRead) throw new InvalidOperationException("controlled identity target failure");
        if (nested || onRead == null) return;
        nested = true;
        try { onRead(); }
        finally { nested = false; }
    }
    public static bool IsSeparateInternalMethod
    {
        get
        {
            var method = typeof(ControlledIdentityOwner).GetMethod("ReadIdentity", BindingFlags.Instance | BindingFlags.NonPublic);
            return !typeof(ControlledIdentityOwner).IsPublic && method.IsAssembly &&
                method.ReturnType == typeof(void) && method.GetParameters()[0].ParameterType == typeof(int) &&
                method.GetParameters()[1].ParameterType == typeof(int).MakeByRefType() && method.GetParameters()[1].IsOut &&
                method.GetParameters()[2].ParameterType == typeof(bool).MakeByRefType() && method.GetParameters()[2].IsOut;
        }
    }
    private static class ControlledPreview
    {
        private static object hoplites;
        internal static object Current => hoplites;
        internal static void Set(object owner) { hoplites = owner; }
    }
    private static class WithoutField { }
    private sealed class NoMethod { }
    private sealed class WrongReturn { internal int ReadIdentity(int slot, out int global, out bool exact) { global = 1; exact = true; return 0; } }
    private sealed class WrongParameters { internal void ReadIdentity(string slot, out int global, out bool exact) { global = 1; exact = true; } }
    private sealed class WidenedParameter { internal void ReadIdentity(long slot, out int global, out bool exact) { global = 1; exact = true; } }
    private sealed class RefParameters { internal void ReadIdentity(int slot, ref int global, ref bool exact) { global = 1; exact = true; } }
}

internal sealed class ControlledIdentityOwner
{
    private struct Record { internal int Global; internal bool Exact; }
    private readonly Dictionary<int, Record> records = new Dictionary<int, Record>();
    internal void Set(int slot, int global, bool exact)
    { records[slot] = new Record { Global = global, Exact = exact }; }
    internal void ReadIdentity(int slot, out int global, out bool exact)
    {
        global = 0; exact = false;
        IdentityOwnerFixture.NotifyRead();
        Record record;
        if (!records.TryGetValue(slot, out record)) return;
        global = record.Global; exact = record.Exact;
    }
}
