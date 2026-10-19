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
        private readonly MethodInfo unitsRead;
        private readonly PropertyInfo unitsReady, key, loadout;

        internal RosterIdentity(Type previewType, Type unitsType)
        {
            hopField = RequireField(previewType, "hoplites");
            riderField = RequireField(previewType, "borderRiders");
            unitsField = RequireField(unitsType, "placement");
            hop = RequireLive(hopField); rider = RequireLive(riderField); units = RequireLive(unitsField);
            hopRead = PreviewReader(hop); riderRead = PreviewReader(rider);
            unitsRead = units.GetType().GetMethod("TryReadTag", Instance);
            ParameterInfo[] p = unitsRead?.GetParameters();
            if (unitsRead?.ReturnType != typeof(bool) || p?.Length != 5 ||
                p[0].ParameterType != typeof(int) || p[1].ParameterType != typeof(int).MakeByRefType() ||
                !p[2].IsOut || p[3].ParameterType != typeof(int).MakeByRefType() ||
                p[4].ParameterType != typeof(int).MakeByRefType())
                throw new MissingMethodException("UnitPlacement.TryReadTag ABI changed.");
            Type variant = p[2].ParameterType.GetElementType();
            key = variant.GetProperty("Key", Instance); loadout = variant.GetProperty("Loadout", Instance);
            unitsReady = units.GetType().GetProperty("IsReady", Instance);
            if (key?.PropertyType != typeof(string) || loadout?.PropertyType != typeof(string) ||
                unitsReady?.PropertyType != typeof(bool)) throw new MissingMemberException("Exact unit identity ABI changed.");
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
                    ReferenceEquals(unitsField.GetValue(null), units) && (bool)unitsReady.GetValue(units); }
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
                object[] args = { slot, 0, null, 0, 0 };
                if (!(bool)unitsRead.Invoke(units, args) || args[1] is not int g || g <= 0 ||
                    (uint)g != global || args[2] == null) return null;
                string k = (string)key.GetValue(args[2]), kit = (string)loadout.GetValue(args[2]);
                string result = k + (kit == null ? "" : ":" + kit);
                return StatProfile.TryGet(result, out _) ? result : null;
            }
            catch { return null; }
        }
    }
}
