using System;
using System.Reflection;

namespace ByzantineStats
{
    // Binds the existing saved tag reader without editing the ladder/preview plugin.
    internal sealed class HopliteIdentityReader
    {
        private readonly FieldInfo field;
        private readonly object placement;
        private readonly MethodInfo read;
        private HopliteIdentityReader(FieldInfo field, object placement, MethodInfo read)
        { this.field = field; this.placement = placement; this.read = read; }

        internal static HopliteIdentityReader Bind(Type previewType)
        {
            const BindingFlags statics = BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public;
            const BindingFlags instances = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            FieldInfo field = previewType.GetField("hoplites", statics);
            object placement = field?.GetValue(null);
            if (placement == null) throw new MissingFieldException("ByzantinePreview exact Hoplite placement is unavailable.");
            MethodInfo read = placement.GetType().GetMethod("ReadIdentity", instances, null,
                new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null);
            ParameterInfo[] parameters = read?.GetParameters();
            if (read?.ReturnType != typeof(void) || parameters?.Length != 3 ||
                !parameters[1].IsOut || !parameters[2].IsOut)
                throw new MissingMethodException("HoplitePlacement.ReadIdentity(int, out int, out bool) has changed.");
            return new HopliteIdentityReader(field, placement, read);
        }

        internal bool Ready => ReferenceEquals(field.GetValue(null), placement);

        internal string Resolve(int slot)
        {
            if (slot <= 0 || !Ready) return null;
            object[] arguments = { slot, 0, false };
            read.Invoke(placement, arguments);
            return arguments[1] is int global && global > 0 && arguments[2] is bool exact && exact
                ? "byzantine:hoplite" : null;
        }
    }
}
