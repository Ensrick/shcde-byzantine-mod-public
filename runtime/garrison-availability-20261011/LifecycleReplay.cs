using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using BepInEx.Logging;

// Actual CLR Awake/OnDestroy run from an explicitly non-deployable fixture.
// Only ManagedHooks.Install is stubbed to avoid detour/native construction.
// SDK/BepInEx/Unity plugin constructors and CrusaderLibrary constructor never run.
internal static class LifecycleReplay
{
    private static readonly Dictionary<string, string> dependencies = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    private const BindingFlags HiddenStatic = BindingFlags.NonPublic | BindingFlags.Static;
    private static object library;
    private static bool libraryFailure;
    private static int Main(string[] args)
    {
        foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            foreach (string file in Directory.GetFiles(Path.Combine(args[0], directory), "*.dll"))
                try { string name = AssemblyName.GetAssemblyName(file).Name; if (!dependencies.ContainsKey(name)) dependencies[name] = file; } catch (BadImageFormatException) { }
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) => dependencies.TryGetValue(new AssemblyName(e.Name).Name, out string file) ? Assembly.LoadFrom(file) : null;
        return Run(Path.GetFullPath(args[1]));
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Run(string path)
    {
        Assembly sdk = Assembly.LoadFrom(path);
        Type plugin = sdk.GetType("ByzantineSdk.SdkPlugin", true), api = sdk.GetType("ByzantineSdk.GameMapperAPI", true), lifetime = sdk.GetType("ByzantineSdkDiagnostics.LifetimeTrace", false);
        var messages = new List<string>(); var logger = new ManualLogSource("Garrison actual lifecycle fixture"); logger.LogEvent += (_, e) => messages.Add(e.Data.ToString());
        object component = FormatterServices.GetUninitializedObject(plugin);
        plugin.BaseType.GetField("<Logger>k__BackingField", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(component, logger);
        Assembly extender = Assembly.LoadFrom(dependencies["SHCDESE"]);
        Type lib = extender.GetType("SHCDESE.API.LowLevel.CrusaderLibrary", true);
        library = FormatterServices.GetUninitializedObject(lib);
        lib.GetField("_sync", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(library, new object());
        BindLibrary(lib);
        // Configure only this harness process's BepInEx core path in the ignored
        // fixture directory, so its managed registry can initialize without any
        // write to the live game's config. This named setter is a pure field store.
        string corePath = Path.Combine(Path.GetDirectoryName(path), "standalone-core", "BepInEx.cfg");
        Directory.CreateDirectory(Path.GetDirectoryName(corePath));
        plugin.BaseType.Assembly.GetType("BepInEx.Paths", true).GetProperty("BepInExConfigPath").SetValue(null, corePath);
        Type bootstrap = plugin.BaseType.Assembly.GetType("BepInEx.Bootstrap.Chainloader", true);
        IDictionary registry = null;
        try
        {
            registry = (IDictionary)bootstrap.GetProperty("PluginInfos").GetValue(null);
            Type infoType = plugin.BaseType.Assembly.GetType("BepInEx.PluginInfo", true);
            object info = Activator.CreateInstance(infoType);
            infoType.GetProperty("Instance").SetValue(info, component);
            registry["byzantine.sdk"] = info;
        }
        catch (Exception e) { throw new InvalidOperationException("Isolated managed registry setup failed", e); }
        MethodInfo awake = plugin.GetMethod("Awake", BindingFlags.NonPublic | BindingFlags.Instance), destroy = plugin.GetMethod("OnDestroy", BindingFlags.NonPublic | BindingFlags.Instance);
        awake.Invoke(component, null);
        Require((bool)api.GetProperty("IsAvailable").GetValue(null), "Actual Awake did not reach fixture's readiness write");
        Require(ReferenceEquals(sdk.GetType("ByzantineSdk.LogHelper").GetField("Source", HiddenStatic).GetValue(null), logger), "Actual Awake logger assignment changed");
        Delegate subscribed = (Delegate)lib.GetField("_libraryLoaded", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(library);
        Require(subscribed != null && subscribed.GetInvocationList().Length == 1 && ReferenceEquals(subscribed.Target, component), "Actual Awake library subscription changed");
        if (lifetime != null)
        {
            Action<string> sink = (Action<string>)lifetime.GetField("Log", HiddenStatic).GetValue(null);
            Require(sink != null && sink.Method.Name == "Information", "Actual Awake diagnostic delegate binding invalid");
            sink("LIFECYCLE_DELEGATE_PROBE");
            Require(messages.Any(m => m == "LIFECYCLE_DELEGATE_PROBE") && messages.Any(m => m.Contains("stage=awake")) && messages.Any(m => m.Contains("stage=availability-written value=1")), "Actual Awake bound sink did not execute");
            if (registry != null) Require(messages.Any(m => m.Contains("stage=awake") && m.Contains("same-assembly=1") && m.Contains("same-component=1")), "Registered/caller identity not observed on actual lifecycle");
        }
        destroy.Invoke(component, null);
        Require(!(bool)api.GetProperty("IsAvailable").GetValue(null) && lib.GetField("_libraryLoaded", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(library) == null, "Actual OnDestroy unsubscribe/cleanup changed");
        if (lifetime != null) Require(messages.Any(m => m.Contains("stage=destroy")) && messages.Any(m => m.Contains("value=0") && m.Contains("SdkPlugin.OnDestroy")), "Pre-click lifetime origin lost");
        Console.WriteLine("PASS actual CLR Awake/OnDestroy and diagnostic delegate injection: existing logger assignment/contracts/subscription/unsubscribe/cleanup run; only detour construction is fixture-stubbed. No Unity/native constructors or calls.");
        Console.WriteLine(lifetime == null ? "RED baseline actual lifecycle: pre-click teardown has no writer/lifetime identity records." : "GREEN candidate actual lifecycle: pre-click false store names SdkPlugin.OnDestroy via Uninstall, with assembly/thread correlation.");
        if (lifetime != null)
        {
            awake.Invoke(component, null);
            lifetime.GetField("Log", HiddenStatic).SetValue(null, new Action<string>(_ => { throw new InvalidOperationException("Injected diagnostic logger failure"); }));
            destroy.Invoke(component, null);
            Require(!(bool)api.GetProperty("IsAvailable").GetValue(null) && lib.GetField("_libraryLoaded", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(library) == null, "Diagnostic failure interrupted actual destroy lifecycle");
            Console.WriteLine("PASS actual OnDestroy forwarding with throwing lifetime sink: original unsubscribe and availability cleanup remain exact.");
            Assembly copy = Assembly.Load(File.ReadAllBytes(path));
            Type copyPlugin = copy.GetType("ByzantineSdk.SdkPlugin", true);
            object copyComponent = FormatterServices.GetUninitializedObject(copyPlugin);
            copyPlugin.BaseType.GetField("<Logger>k__BackingField", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(copyComponent, logger);
            messages.Clear(); copyPlugin.GetMethod("Awake", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(copyComponent, null);
            Require(messages.Any(m => m.Contains("stage=awake") && m.Contains("same-assembly=0") && m.Contains("same-component=0")), "Same-MVID independent initialized copy was not distinguished from registered plugin");
            copyPlugin.GetMethod("OnDestroy", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(copyComponent, null);
            Console.WriteLine("PASS actual registry getter positive/negative identity controls: registered component matches; explicitly byte-loaded initialized same-MVID copy differs. This is a standalone CLR control, not live Mono load evidence.");
        }
        awake.Invoke(component, null); libraryFailure = true; BindLibrary(lib);
        bool rejected = false;
        try { destroy.Invoke(component, null); } catch (TargetInvocationException e) { rejected = e.InnerException is InvalidOperationException && e.InnerException.Message == "Injected library unavailable"; }
        Require(rejected && (bool)api.GetProperty("IsAvailable").GetValue(null), "Original library failure ordering changed or cleanup was forced");
        Console.WriteLine("PASS original OnDestroy dependency-error boundary: library failure propagates before cleanup; no forced readiness/lifecycle correction.");
        if (registry != null) registry.Remove("byzantine.sdk");
        return 0;
    }
    private static T Library<T>() { if (libraryFailure) throw new InvalidOperationException("Injected library unavailable"); return (T)library; }
    private static void BindLibrary(Type lib)
    {
        Type function = typeof(Func<>).MakeGenericType(lib), lazy = typeof(Lazy<>).MakeGenericType(lib);
        Delegate factory = Delegate.CreateDelegate(function, typeof(LifecycleReplay).GetMethod(nameof(Library), HiddenStatic).MakeGenericMethod(lib));
        lib.GetField("lazy", HiddenStatic).SetValue(null, Activator.CreateInstance(lazy, new object[] { factory }));
    }
    private static void Require(bool condition, string reason) { if (!condition) throw new InvalidOperationException(reason); }
}
