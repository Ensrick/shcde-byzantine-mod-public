using BepInEx.Bootstrap;
using System;
using System.Reflection;

namespace ByzantineMountedHybrid
{
    internal sealed class BorderIdentity
    {
        private const BindingFlags Hidden = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
        private PropertyInfo active;
        private MethodInfo read;
        internal bool Initialize()
        {
            if (!Chainloader.PluginInfos.TryGetValue("ByzantinePreview", out var plugin)) return false;
            object shell = plugin.Instance;
            if (ReferenceEquals(shell, null)) return false;
            var t = shell.GetType().Assembly.GetType("ByzantinePreview.BorderRiderPlacement", true);
            active = t.GetProperty("Active", Hidden); read = t.GetMethod("ReadIdentity", Hidden);
            var parameters=read?.GetParameters();
            if (active == null || active.PropertyType!=t || active.GetGetMethod(true)==null || !active.GetGetMethod(true).IsStatic ||
                read == null || read.IsStatic || read.ReturnType!=typeof(void) || parameters.Length!=3 ||
                parameters[0].ParameterType!=typeof(int) || parameters[1].ParameterType!=typeof(int).MakeByRefType() ||
                parameters[2].ParameterType!=typeof(bool).MakeByRefType() || !parameters[1].IsOut || !parameters[2].IsOut)
                throw new MissingMemberException("Border Rider exact identity ABI changed.");
            return active.GetValue(null) != null;
        }
        internal int Read(int id)
        {
            object owner = active?.GetValue(null);
            if (owner == null) return 0;
            object[] args = { id, 0, false }; read.Invoke(owner, args);
            return (bool)args[2] ? (int)args[1] : 0;
        }
    }
}
