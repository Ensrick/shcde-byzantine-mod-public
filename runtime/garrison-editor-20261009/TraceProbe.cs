using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BepInEx.Logging;

internal static class TraceProbe
{
    public static int Main(string[] args)
    {
        // Resolve assemblies only. No plugin constructors, Unity methods or native calls.
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string directory in new[] { "BepInEx/core", "Stronghold Crusader Definitive Edition_Data/Managed" }) {
                string path = Path.Combine(args[0], directory, name);
                if (File.Exists(path)) return Assembly.LoadFrom(path);
            }
            return null;
        };
        return Run(args[1]);
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Run(string candidate)
    {
        Type helper = Assembly.LoadFile(Path.GetFullPath(candidate)).GetType("ByzantineGarrisonDiagnostics.ClickTrace", true);
        MethodInfo emit = helper.GetMethod("Emit", BindingFlags.Static | BindingFlags.NonPublic);
        FieldInfo count = helper.GetField("count", BindingFlags.Static | BindingFlags.NonPublic);
        var messages = new List<string>();
        var logger = new ManualLogSource("Garrison offline diagnostic probe");
        EventHandler<LogEventArgs> capture = (_, e) => messages.Add(e.Data.ToString());
        logger.LogEvent += capture;
        for (int n = 0; n < 200; n++) emit.Invoke(null, new object[] { logger, "probe" });
        Require(messages.Count == 64, "64-message session budget");
        Require(messages.TrueForAll(m => m == "GARRISON_CLICK schema=1 stage=probe"), "machine-readable prefix/stage");
        count.SetValue(null, 0);
        logger.LogEvent -= capture;
        logger.LogEvent += (_, __) => { throw new InvalidOperationException("Injected logging failure"); };
        emit.Invoke(null, new object[] { logger, "throw" });
        emit.Invoke(null, new object[] { null, "missing-logger" });
        Require((int)count.GetValue(null) == 2, "logging exceptions contained without retry/flood");
        Console.WriteLine("PASS actual candidate helper: cap64/200 calls, exact prefix, throwing and missing logger contained. No UI/native/game startup.");
        return 0;
    }
    private static void Require(bool pass, string message) { if (!pass) throw new Exception(message); }
}
