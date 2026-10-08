using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;

// usage: JitCheck <game folder> <SE plugin folder> <plugin.dll>... [--plugins-dir <dir>]
// Loads each plugin with every dependency resolved by simple name from: the given SE folder, the
// game's Managed folder, BepInEx/core and the game's plugin folders (like Mono under BepInEx), then
// calls RuntimeHelpers.PrepareMethod on every non-generic method with a body. Prints, per plugin,
// the number of methods compiled and every binding failure (exception type + message + method).
// Binding failures are what the game hit on 2026-10-08; other failures (for example a Unity
// internal type the desktop CLR cannot lay out) are reported separately as ENVIRONMENT so a
// before/after comparison isolates real regressions.
internal static class Program
{
    private static readonly Dictionary<string, string> index = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

    private static int Main(string[] args)
    {
        string game = args[0], seDir = args[1];
        var plugins = args.Skip(2).Where(a => a.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)).ToList();
        Index(seDir, true);
        Index(Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), false);
        Index(Path.Combine(game, "BepInEx", "core"), false);
        foreach (var dir in Directory.GetDirectories(Path.Combine(game, "BepInEx", "plugins")))
            if (!dir.EndsWith("000shcdese", StringComparison.OrdinalIgnoreCase)) Index(dir, true);
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            var name = new AssemblyName(e.Name).Name;
            // Called only when normal binding failed: framework assemblies come from the GAC first,
            // libraries the game ships (System.Memory, R3, ...) from the indexed folders.
            if (name == "mscorlib" || name == "netstandard") return null;
            return index.TryGetValue(name, out var p) ? Assembly.LoadFrom(p) : null;
        };
        int bindingFailures = 0;
        foreach (var path in plugins)
        {
            Assembly asm;
            try { asm = Assembly.LoadFile(Path.GetFullPath(path)); }
            catch (Exception e) { Console.WriteLine($"UNLOADABLE {path}: {e.GetType().Name}"); bindingFailures++; continue; }
            Type[] types;
            try { types = asm.GetTypes(); }
            catch (ReflectionTypeLoadException e) { types = e.Types.Where(t => t != null).ToArray(); Console.WriteLine($"  partial type list for {asm.GetName().Name}: {e.LoaderExceptions.FirstOrDefault()?.Message}"); }
            int ok = 0;
            var binding = new List<string>(); var environment = new List<string>();
            foreach (var t in types)
            {
                if (t.ContainsGenericParameters) continue;
                foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly).Cast<MethodBase>()
                         .Concat(t.GetConstructors(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly)))
                {
                    if (m.IsAbstract || m.ContainsGenericParameters || (m.MethodImplementationFlags & MethodImplAttributes.InternalCall) != 0 ||
                        (m.Attributes & MethodAttributes.PinvokeImpl) != 0) continue;
                    try { if (m.GetMethodBody() == null) continue; } catch { }
                    try { RuntimeHelpers.PrepareMethod(m.MethodHandle); ok++; }
                    catch (Exception e)
                    {
                        var x = e is TargetInvocationException tie && tie.InnerException != null ? tie.InnerException : e;
                        string line = $"{x.GetType().Name}: {x.Message.Split('\n')[0].Trim()}  in {t.FullName}::{m.Name}";
                        if (x is MissingFieldException || x is MissingMethodException || x is TypeLoadException || x is FileNotFoundException) binding.Add(line);
                        else environment.Add(line);
                    }
                }
            }
            bindingFailures += binding.Count;
            Console.WriteLine($"{(binding.Count == 0 ? "OK     " : "BROKEN ")} {asm.GetName().Name} {asm.GetName().Version}: {ok} methods compiled, {binding.Count} binding failures, {environment.Count} environment");
            foreach (var l in binding.Distinct().Take(12)) Console.WriteLine("    BIND " + l);
            foreach (var l in environment.Distinct().Take(3)) Console.WriteLine("    ENV  " + l);
        }
        Console.WriteLine(bindingFailures == 0 ? "PASS: no binding failures" : $"FAIL: {bindingFailures} binding failures");
        return bindingFailures == 0 ? 0 : 2;
    }

    private static void Index(string dir, bool recursive)
    {
        if (!Directory.Exists(dir)) return;
        foreach (var f in Directory.GetFiles(dir, "*.dll", recursive ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly))
        {
            if (f.IndexOf("\\ARM64\\", StringComparison.OrdinalIgnoreCase) >= 0) continue;
            try { var n = AssemblyName.GetAssemblyName(f).Name; if (!index.ContainsKey(n)) index[n] = f; } catch { }
        }
    }
}
