using System;
using System.Reflection;

namespace ByzantineStats
{
    // Identity ABI adapter only. Owners continue to control placement and saved tags.
    internal sealed class RosterIdentity
    {
        private const BindingFlags Static = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        private const BindingFlags Instance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        private readonly FieldInfo hopField, riderField, unitsField;
        private readonly object hop, rider, units;
        private delegate void PreviewRead(int slot, out int global, out bool exact);
        private readonly PreviewRead hopRead, riderRead;
        private readonly IUnitsReader unitsRead;
        private readonly Func<bool> unitsReady;

        internal RosterIdentity(Type previewType, Type unitsType)
        {
            hopField = RequireField(previewType, "hoplites");
            riderField = RequireField(previewType, "borderRiders");
            unitsField = RequireField(unitsType, "placement");
            hop = RequireLive(hopField); rider = RequireLive(riderField); units = RequireLive(unitsField);
            hopRead = PreviewReader(hop); riderRead = PreviewReader(rider);
            MethodInfo read = units.GetType().GetMethod("TryReadTag", Instance);
            ParameterInfo[] p = read?.GetParameters();
            if (read?.ReturnType != typeof(bool) || read.IsStatic || read.ContainsGenericParameters || p?.Length != 5 ||
                p[0].ParameterType != typeof(int) || p[1].ParameterType != typeof(int).MakeByRefType() ||
                !p[1].IsOut || !p[2].IsOut || !p[2].ParameterType.IsByRef ||
                p[3].ParameterType != typeof(int).MakeByRefType() || !p[3].IsOut ||
                p[4].ParameterType != typeof(int).MakeByRefType() || !p[4].IsOut)
                throw new MissingMethodException("UnitPlacement.TryReadTag ABI changed.");
            Type variant = p[2].ParameterType.GetElementType();
            if (variant == null || variant.IsValueType || variant.IsPointer || variant.IsByRef || variant.ContainsGenericParameters)
                throw new MissingMethodException("UnitPlacement.TryReadTag reference variant ABI changed.");
            MethodInfo key = LabelGetter(variant, "Key"), loadout = LabelGetter(variant, "Loadout");
            PropertyInfo ready = units.GetType().GetProperty("IsReady", Instance);
            MethodInfo readyGetter = ready?.GetGetMethod(true);
            if (ready?.PropertyType != typeof(bool) || ready.GetIndexParameters().Length != 0 ||
                readyGetter == null || readyGetter.IsStatic || readyGetter.ContainsGenericParameters ||
                readyGetter.ReturnType != typeof(bool) || readyGetter.GetParameters().Length != 0)
                throw new MissingMemberException("Exact unit readiness getter ABI changed.");
            unitsReady = (Func<bool>)Delegate.CreateDelegate(typeof(Func<bool>), units, readyGetter);
            // The variant type belongs to the separate owner assembly. Close this
            // small typed reader once; never share mutable per-call argument arrays.
            try
            {
                unitsRead = (IUnitsReader)typeof(RosterIdentity).GetMethod(nameof(CreateUnitsReader), Static)
                    .MakeGenericMethod(variant).Invoke(null, new object[] { units, read, key, loadout });
            }
            catch (TargetInvocationException ex)
            { throw new MissingMethodException("Exact unit identity delegate binding failed.", ex.InnerException ?? ex); }
        }

        private static MethodInfo LabelGetter(Type variant, string name)
        {
            PropertyInfo property = variant.GetProperty(name, Instance);
            MethodInfo getter = property?.GetGetMethod(true);
            if (property?.PropertyType != typeof(string) || property.GetIndexParameters().Length != 0 ||
                getter == null || getter.IsStatic || getter.ContainsGenericParameters ||
                getter.ReturnType != typeof(string) || getter.GetParameters().Length != 0)
                throw new MissingMemberException("Exact unit identity " + name + " getter ABI changed.");
            return getter;
        }

        private interface IUnitsReader
        { bool TryRead(int slot, uint expectedGlobal, out string key, out string loadout); }

        private static IUnitsReader CreateUnitsReader<TVariant>(object owner, MethodInfo read, MethodInfo key, MethodInfo loadout)
            where TVariant : class => new UnitsReader<TVariant>(owner, read, key, loadout);

        private sealed class UnitsReader<TVariant> : IUnitsReader where TVariant : class
        {
            private delegate bool Read(int slot, out int global, out TVariant variant, out int state, out int facing);
            private readonly Read read;
            private readonly Func<TVariant, string> key, loadout;
            internal UnitsReader(object owner, MethodInfo method, MethodInfo keyGetter, MethodInfo loadoutGetter)
            {
                read = (Read)Delegate.CreateDelegate(typeof(Read), owner, method);
                key = (Func<TVariant, string>)Delegate.CreateDelegate(typeof(Func<TVariant, string>), keyGetter);
                loadout = (Func<TVariant, string>)Delegate.CreateDelegate(typeof(Func<TVariant, string>), loadoutGetter);
            }
            public bool TryRead(int slot, uint expectedGlobal, out string unitKey, out string kit)
            {
                unitKey = kit = null;
                try
                {
                    if (!read(slot, out int global, out TVariant variant, out _, out _) || global <= 0 ||
                        (uint)global != expectedGlobal || ReferenceEquals(variant, null)) return false;
                    unitKey = key(variant); kit = loadout(variant);
                    return true;
                }
                catch (Exception ex) { throw new TargetInvocationException(ex); }
            }
        }

        private static FieldInfo RequireField(Type type, string name) =>
            type.GetField(name, Static) ?? throw new MissingFieldException(type.FullName, name);
        private static object RequireLive(FieldInfo field) =>
            field.GetValue(null) ?? throw new InvalidOperationException("Identity owner not ready: " + field.Name);
        private static PreviewRead PreviewReader(object owner)
        {
            MethodInfo m = owner.GetType().GetMethod("ReadIdentity", Instance, null,
                new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null);
            ParameterInfo[] p = m?.GetParameters();
            if (m?.ReturnType != typeof(void) || p?.Length != 3 ||
                p[0].ParameterType != typeof(int) || p[1].ParameterType != typeof(int).MakeByRefType() ||
                p[2].ParameterType != typeof(bool).MakeByRefType() || !p[1].IsOut || !p[2].IsOut)
                throw new MissingMethodException("Preview ReadIdentity ABI changed.");
            return (PreviewRead)Delegate.CreateDelegate(typeof(PreviewRead), owner, m);
        }
        internal bool Ready
        {
            get
            {
                try { return ReferenceEquals(hopField.GetValue(null), hop) &&
                    ReferenceEquals(riderField.GetValue(null), rider) &&
                    ReferenceEquals(unitsField.GetValue(null), units) && unitsReady(); }
                catch { return false; }
            }
        }
        private static bool Matches(PreviewRead read, int slot, uint global)
        {
            read(slot, out int g, out bool exact);
            return g > 0 && (uint)g == global && exact;
        }
        internal string Resolve(int slot, uint global)
        {
            if (slot <= 0 || global == 0 || !Ready) return null;
            try
            {
                if (Matches(hopRead, slot, global)) return "byzantine:hoplite";
                if (Matches(riderRead, slot, global)) return "byzantine:border_rider";
                if (!unitsRead.TryRead(slot, global, out string k, out string kit)) return null;
                string result = k + (kit == null ? "" : ":" + kit);
                return StatProfile.TryGet(result, out _) ? result : null;
            }
            catch { return null; }
        }
    }
}
