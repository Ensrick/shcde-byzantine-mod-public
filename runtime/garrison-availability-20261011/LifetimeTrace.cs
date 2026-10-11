using System;
using System.Diagnostics;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Threading;
using BepInEx;
using BepInEx.Bootstrap;
using ByzantineSdk;

namespace ByzantineSdkDiagnostics
{
    // Compiled separately, then copied into the exact captured SDK. No extra DLL ships.
    internal static class LifetimeTrace
    {
#pragma warning disable CS0649 // Assigned by the guarded IL insertion in the SDK's Awake.
        internal static Action<string> Log;
#pragma warning restore CS0649
        private static int count;

        internal static void Mark(string stage, object component)
        {
            if (Log == null) return;
            try
            {
                int record = Interlocked.Increment(ref count);
                if (record > 64) return;
                if (record == 64) { Log("GARRISON_LIFETIME schema=1 stage=budget-exhausted record=64"); return; }
                Assembly assembly = typeof(GameMapperAPI).Assembly;
                string message = "GARRISON_LIFETIME schema=1 stage=" + stage + " record=" + record +
                    " thread=" + Thread.CurrentThread.ManagedThreadId + " sdk-assembly=" + RuntimeHelpers.GetHashCode(assembly) +
                    " sdk-mvid=" + assembly.ManifestModule.ModuleVersionId +
                    " component=" + (component == null ? 0 : RuntimeHelpers.GetHashCode(component));
                Log(message + Registry(assembly, component));
            }
            catch { } // Diagnostic failure cannot interrupt the original store/lifecycle/click.
        }

        internal static void Written(bool value)
        {
            if (Log == null || count >= 64) return;
            try
            {
                string origin = "";
                StackFrame[] frames = new StackTrace(false).GetFrames();
                int seen = 0;
                if (frames != null) foreach (StackFrame frame in frames)
                {
                    MethodBase method = frame.GetMethod();
                    if (method == null || method.DeclaringType == typeof(LifetimeTrace)) continue;
                    if (seen++ == 4) break;
                    if (origin.Length != 0) origin += ">";
                    origin += (method.DeclaringType == null ? "?" : method.DeclaringType.FullName) + "." + method.Name;
                }
                Mark("availability-written value=" + (value ? 1 : 0) + " origin=" + origin, null);
            }
            catch { }
        }

        internal static void Click(int mapper)
        {
            if (mapper == 87) Mark("begin", null);
        }

        private static string Registry(Assembly assembly, object component)
        {
            try
            {
                PluginInfo info;
                if (!Chainloader.PluginInfos.TryGetValue("byzantine.sdk", out info)) return " registry=missing";
                object instance = info.Instance; // Pinned getter only reads its managed backing field.
                if (instance == null) return " registry=instance-pending";
                Assembly registered = instance.GetType().Assembly;
                return " registry=present registered-assembly=" + RuntimeHelpers.GetHashCode(registered) +
                    " same-assembly=" + (ReferenceEquals(assembly, registered) ? 1 : 0) +
                    " registered-component=" + RuntimeHelpers.GetHashCode(instance) +
                    " same-component=" + (component == null ? "na" : ReferenceEquals(component, instance) ? "1" : "0");
            }
            catch { return " registry=error"; }
        }
    }
}
