using System;
using System.Linq;
using System.Reflection;

namespace ByzantineCombatAudio
{
    /// <summary>Reads existing live, saved identity owners without rebuilding their plugins.</summary>
    internal sealed class CombatEquipmentResolver
    {
        private readonly Type units, preview;
        private readonly FieldInfo placement, hoplites, borderRiders;
        private readonly MethodInfo readTag, readHoplite, readBorder;
        private readonly PropertyInfo key, loadout;

        internal CombatEquipmentResolver()
        {
            units = Find("ByzantineUnits.UnitSprites");
            preview = Find("ByzantinePreview.PreviewPlugin");
            if (units != null)
            {
                placement = RequiredField(units, "placement");
                readTag = placement.FieldType.GetMethod("TryReadTag", BindingFlags.Instance | BindingFlags.NonPublic)
                    ?? throw new MissingMethodException("UnitPlacement.TryReadTag");
                var parameters = readTag.GetParameters();
                if (parameters.Length != 5 || parameters[0].ParameterType != typeof(int) ||
                    parameters[1].ParameterType != typeof(int).MakeByRefType() ||
                    !parameters[2].ParameterType.IsByRef ||
                    parameters[3].ParameterType != typeof(int).MakeByRefType() ||
                    parameters[4].ParameterType != typeof(int).MakeByRefType() || readTag.ReturnType != typeof(bool))
                    throw new InvalidOperationException("Unknown exact unit identity signature.");
                Type variant = parameters[2].ParameterType.GetElementType();
                key = variant.GetProperty("Key") ?? throw new MissingMemberException("UnitVariant.Key");
                loadout = variant.GetProperty("Loadout") ?? throw new MissingMemberException("UnitVariant.Loadout");
                if (key.PropertyType != typeof(string) || loadout.PropertyType != typeof(string))
                    throw new InvalidOperationException("Unknown exact unit equipment properties.");
            }
            if (preview != null)
            {
                hoplites = RequiredField(preview, "hoplites"); borderRiders = RequiredField(preview, "borderRiders");
                readHoplite = IdentityMethod(hoplites.FieldType); readBorder = IdentityMethod(borderRiders.FieldType);
            }
        }

        internal CombatEquipment Resolve(int id, uint global, int type, int shieldHealth)
            => Resolve(id, global, type, shieldHealth, out _);

        internal CombatEquipment Resolve(int id, uint global, int type, int shieldHealth, out string identity)
        {
            identity = "stock:" + type;
            if (units != null && (type == 22 || type == 27 || type == 28 || type == 76 || type == 79 || type == 82))
            {
                object owner = placement.GetValue(null);
                if (owner == null) { identity = "owner-unavailable"; return default; }
                object[] args = { id, 0, null, 0, 0 };
                if ((bool)readTag.Invoke(owner, args))
                {
                    if ((uint)(int)args[1] != global) { identity = "stale-identity"; return default; }
                    string unitKey = (string)key.GetValue(args[2], null), unitLoadout = (string)loadout.GetValue(args[2], null);
                    identity = unitKey + (unitLoadout == null ? "" : ":" + unitLoadout);
                    return SwordShieldPolicy.Tagged(unitKey, unitLoadout);
                }
            }
            if (preview != null && (type == 25 || type == 74))
            {
                FieldInfo field = type == 25 ? hoplites : borderRiders;
                MethodInfo method = type == 25 ? readHoplite : readBorder;
                object owner = field.GetValue(null);
                if (owner == null) { identity = "owner-unavailable"; return default; }
                object[] args = { id, 0, false };
                method.Invoke(owner, args);
                if ((bool)args[2])
                {
                    identity = (uint)(int)args[1] == global ? (type == 25 ? "byzantine:hoplite" : "byzantine:border_rider") : "stale-identity";
                    return (uint)(int)args[1] == global
                        ? SwordShieldPolicy.Tagged(type == 25 ? "byzantine:hoplite" : "byzantine:border_rider", null) : default;
                }
            }
            return SwordShieldPolicy.Stock(type, shieldHealth);
        }

        private static Type Find(string name) => AppDomain.CurrentDomain.GetAssemblies()
            .Select(a => a.GetType(name, false)).FirstOrDefault(t => t != null);
        private static FieldInfo RequiredField(Type type, string name) => type.GetField(name, BindingFlags.Static | BindingFlags.NonPublic)
            ?? throw new MissingFieldException(type.FullName, name);
        private static MethodInfo IdentityMethod(Type type) => type.GetMethod("ReadIdentity", BindingFlags.Instance | BindingFlags.NonPublic,
            null, new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null)
            ?? throw new MissingMethodException(type.FullName, "ReadIdentity");
    }
}
