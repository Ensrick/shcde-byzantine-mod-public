using System;
using System.IO;
using System.Reflection;
using System.Runtime.Loader;
using ByzantineArmorerUI;

// Stage B2b: the string-based capability probe against the real APIShared assemblies: develop d2c9e9f
// (0.76.0, NativeStorage) must be capable; the installed release 0.73.4 must not be. Each assembly is
// loaded into its own collectible context next to its own APIShared.Content.dll.
internal static class ProbeChecks
{
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }

    internal static void Run(string capableDir, string incapableDir)
    {
        // Before any APIShared is loaded (AppDomain.GetAssemblies lists every load context).
        Check(!SharedStorageProbe.Probe().Capable && SharedStorageProbe.Probe().Detail == "apishared-absent",
            "no loaded APIShared reads as absent");
        var capable = Inspect(capableDir);
        Check(capable.Capable && capable.Detail == "native-storage-contract", "develop APIShared is capable: " + capable.Detail);
        var old = Inspect(incapableDir);
        Check(!old.Capable && old.Detail == "missing-type:APIShared.Economy.NativeStorageClient", "0.73.4 is incapable: " + old.Detail);
        Console.WriteLine($"Medium capability probe checks passed: {checks}. capable={capable.Version} incapable={old.Version} ({old.Detail}).");
    }

    private static SharedStorageCapability Inspect(string directory)
    {
        var context = new AssemblyLoadContext("probe-" + Path.GetFileName(directory.TrimEnd('\\', '/')), true);
        context.Resolving += (ctx, name) =>
        {
            string candidate = Path.Combine(directory, name.Name + ".dll");
            return File.Exists(candidate) ? ctx.LoadFromAssemblyPath(candidate) : null;
        };
        try
        {
            Assembly assembly = context.LoadFromAssemblyPath(Path.GetFullPath(Path.Combine(directory, "APIShared.dll")));
            return SharedStorageProbe.Inspect(assembly);
        }
        finally { context.Unload(); }
    }
}
