using System;
using System.Collections.Generic;
using System.Reflection;

// Separate, explicitly controlled identity owners. No game/SDK/native calls.
public static class RosterOwnerFixture
{
    public static Type Preview => typeof(PreviewFields);
    public static Type Units => typeof(UnitsFields);
    public static Type MissingPreview => typeof(NoFields);
    private static readonly int[] calls = new int[3];
    private static readonly bool[] throwing = new bool[3];
    private static Action hopCallback;
    private static bool nested;
    public static void Reset()
    {
        PreviewFields.Set(0, new PreviewOwner(0)); PreviewFields.Set(1, new PreviewOwner(1)); UnitsFields.Set(new UnitsOwner());
        ClearCalls(); Array.Clear(throwing, 0, 3); hopCallback = null; nested = false;
        ControlledVariant.ThrowKey = ControlledVariant.ThrowLoadout = false;
    }
    public static object Owner(int kind) => kind == 2 ? UnitsFields.Current : PreviewFields.Get(kind);
    public static void Activate(int kind, object owner)
    { if (kind == 2) UnitsFields.Set(owner); else PreviewFields.Set(kind, owner); }
    public static void Replace(int kind) => Activate(kind, kind == 2 ? (object)new UnitsOwner() : new PreviewOwner(kind));
    public static void PreviewRecord(int kind, int slot, int global, bool exact)
    { ((PreviewOwner)Owner(kind)).Set(slot, global, exact); }
    public static void UnitRecord(int slot, int global, string key, string loadout, bool success = true, bool nullVariant = false)
    { ((UnitsOwner)Owner(2)).Set(slot, global, nullVariant ? null : new ControlledVariant(key, loadout), success); }
    public static void Ready(bool ready) { ((UnitsOwner)Owner(2)).Ready = ready; }
    public static void ThrowReady(bool value) { ((UnitsOwner)Owner(2)).ThrowReady = value; }
    public static void Throw(int kind, bool value) { throwing[kind] = value; }
    public static void ThrowVariant(bool key, bool loadout) { ControlledVariant.ThrowKey = key; ControlledVariant.ThrowLoadout = loadout; }
    public static void OnHopRead(Action callback) { hopCallback = callback; }
    public static int Calls(int kind) => calls[kind];
    public static void ClearCalls() { Array.Clear(calls, 0, 3); }
    public static void Malformed(int kind, string shape)
    {
        object owner;
        switch (shape)
        {
            case "missing": owner = new NoReader(); break;
            case "return": owner = new WrongReturn(); break;
            case "string": owner = new StringSlot(); break;
            case "global-ref": owner = new RefGlobal(); break;
            case "exact-ref": owner = new RefExact(); break;
            case "long": owner = new LongSlot(); break;
            default: throw new ArgumentException(shape);
        }
        Activate(kind, owner);
    }
    internal static void Read(int kind)
    {
        calls[kind]++;
        if (throwing[kind]) throw new InvalidOperationException("controlled target " + kind);
        if (kind != 0 || nested || hopCallback == null) return;
        nested = true;
        try { hopCallback(); }
        finally { nested = false; }
    }
    public static bool NamedABI
    {
        get
        {
            var p = typeof(PreviewOwner).GetMethod("ReadIdentity", BindingFlags.Instance | BindingFlags.NonPublic);
            var u = typeof(UnitsOwner).GetMethod("TryReadTag", BindingFlags.Instance | BindingFlags.NonPublic);
            return p.IsAssembly && !p.IsStatic && p.ReturnType == typeof(void) && p.GetParameters().Length == 3 &&
                p.GetParameters()[0].ParameterType == typeof(int) && p.GetParameters()[1].ParameterType == typeof(int).MakeByRefType() &&
                p.GetParameters()[1].IsOut && p.GetParameters()[2].ParameterType == typeof(bool).MakeByRefType() && p.GetParameters()[2].IsOut &&
                u.ReturnType == typeof(bool) && u.GetParameters()[2].ParameterType == typeof(ControlledVariant).MakeByRefType();
        }
    }
    private static class PreviewFields
    {
        private static object hoplites, borderRiders;
        internal static void Set(int kind, object value) { if (kind == 0) hoplites = value; else borderRiders = value; }
        internal static object Get(int kind) => kind == 0 ? hoplites : borderRiders;
    }
    private static class UnitsFields
    {
        private static object placement;
        internal static object Current => placement;
        internal static void Set(object owner) { placement = owner; }
    }
    private static class NoFields { }
    private sealed class NoReader { }
    private sealed class WrongReturn { internal int ReadIdentity(int slot, out int global, out bool exact) { global = 1; exact = true; return 0; } }
    private sealed class StringSlot { internal void ReadIdentity(string slot, out int global, out bool exact) { global = 1; exact = true; } }
    private sealed class RefGlobal { internal void ReadIdentity(int slot, ref int global, out bool exact) { global = 1; exact = true; } }
    private sealed class RefExact { internal void ReadIdentity(int slot, out int global, ref bool exact) { global = 1; exact = true; } }
    private sealed class LongSlot { internal void ReadIdentity(long slot, out int global, out bool exact) { global = 1; exact = true; } }
}

internal sealed class PreviewOwner
{
    private struct Data { internal int Global; internal bool Exact; }
    private readonly int kind;
    private readonly Dictionary<int, Data> rows = new Dictionary<int, Data>();
    internal PreviewOwner(int kind) { this.kind = kind; }
    internal void Set(int slot, int global, bool exact) { rows[slot] = new Data { Global = global, Exact = exact }; }
    internal void ReadIdentity(int slot, out int global, out bool exact)
    {
        global = 0; exact = false; RosterOwnerFixture.Read(kind);
        Data data; if (!rows.TryGetValue(slot, out data)) return;
        global = data.Global; exact = data.Exact;
    }
}
internal sealed class ControlledVariant
{
    private readonly string key, loadout;
    internal static bool ThrowKey, ThrowLoadout;
    internal ControlledVariant(string key, string loadout) { this.key = key; this.loadout = loadout; }
    public string Key { get { if (ThrowKey) throw new InvalidOperationException("controlled Key getter"); return key; } }
    public string Loadout { get { if (ThrowLoadout) throw new InvalidOperationException("controlled Loadout getter"); return loadout; } }
}
internal sealed class UnitsOwner
{
    private struct Data { internal int Global; internal ControlledVariant Variant; internal bool Success; }
    private readonly Dictionary<int, Data> rows = new Dictionary<int, Data>();
    internal bool Ready = true, ThrowReady;
    internal bool IsReady { get { if (ThrowReady) throw new InvalidOperationException("controlled Ready getter"); return Ready; } }
    internal void Set(int slot, int global, ControlledVariant variant, bool success)
    { rows[slot] = new Data { Global = global, Variant = variant, Success = success }; }
    internal bool TryReadTag(int slot, out int global, out ControlledVariant variant, out int state, out int facing)
    {
        global = 0; variant = null; state = 101; facing = 0; RosterOwnerFixture.Read(2);
        Data data; if (!rows.TryGetValue(slot, out data)) return false;
        global = data.Global; variant = data.Variant; return data.Success;
    }
}
