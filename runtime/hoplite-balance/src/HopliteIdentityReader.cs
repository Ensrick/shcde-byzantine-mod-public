using System;
using System.Reflection;

namespace ByzantineStats
{
    // Binds the existing saved tag reader without editing the ladder/preview plugin.
    internal sealed class HopliteIdentityReader
    {
        private readonly FieldInfo field;
        private readonly object placement;
        private delegate void IdentityRead(int slot, out int global, out bool exact);
        private readonly IdentityRead read;
        private HopliteIdentityReader(FieldInfo field, object placement, IdentityRead read)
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
                parameters[0].ParameterType != typeof(int) ||
                parameters[1].ParameterType != typeof(int).MakeByRefType() ||
                parameters[2].ParameterType != typeof(bool).MakeByRefType() ||
                !parameters[1].IsOut || !parameters[2].IsOut)
                throw new MissingMethodException("HoplitePlacement.ReadIdentity(int, out int, out bool) has changed.");
            var invoke = (IdentityRead)Delegate.CreateDelegate(typeof(IdentityRead), placement, read);
            return new HopliteIdentityReader(field, placement, invoke);
        }

        internal bool Ready => ReferenceEquals(field.GetValue(null), placement);

        internal string Resolve(int slot)
        {
            if (slot <= 0 || !Ready) return null;
            int global; bool exact;
            try { read(slot, out global, out exact); }
            catch (Exception error)
            {
                // Preserve MethodInfo.Invoke's ordinary target-exception contract.
                throw new TargetInvocationException(error);
            }
            return global > 0 && exact ? "byzantine:hoplite" : null;
        }
    }
}
