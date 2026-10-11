using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Threading;
using BepInEx.Logging;

// Production bodies from an explicitly NONDEPLOYABLE fixture. Unity host
// allocation, detour/native construction and transaction disposal are boundaries.
internal static class LifecycleReplay
{
    private static readonly Dictionary<string, string> dependencies = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    private const BindingFlags Static = BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public;
    private const BindingFlags Instance = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
    private static Assembly sdk;
    private static Type plugin, api, owner, libraryType, nativeType;
    private static object library, shell, driver;
    private static List<string> messages;
    private static int allocations, callbacks, disposals, checks;
    private static bool hostFailure, partialHostLoss, immediate, loggerFailure, activationLoss;
    private static Action callback;

    private static int Main(string[] args)
    {
        foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            foreach (string file in Directory.GetFiles(Path.Combine(args[0], directory), "*.dll"))
                try { string name = AssemblyName.GetAssemblyName(file).Name; if (!dependencies.ContainsKey(name)) dependencies[name] = file; } catch (BadImageFormatException) { }
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) => dependencies.TryGetValue(new AssemblyName(e.Name).Name, out string file) ? Assembly.LoadFrom(file) : null;
        try { return Run(Path.GetFullPath(args[1])); }
        catch (Exception ex) { Console.Error.WriteLine("UNEXPECTED_LIFECYCLE_FAILURE " + ex); return 2; }
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Run(string path)
    {
        sdk = Assembly.LoadFrom(path);
        plugin = sdk.GetType("ByzantineSdk.SdkPlugin", true); api = sdk.GetType("ByzantineSdk.GameMapperAPI", true);
        owner = sdk.GetType("ByzantineSdkLifetime.PersistentOwner", false); nativeType = sdk.GetType("ByzantineSdk.NativeHooks", true);
        libraryType = Assembly.LoadFrom(dependencies["SHCDESE"]).GetType("SHCDESE.API.LowLevel.CrusaderLibrary", true);
        string cfg = Path.Combine(Path.GetDirectoryName(path), "standalone-core", "BepInEx.cfg"); Directory.CreateDirectory(Path.GetDirectoryName(cfg));
        plugin.BaseType.Assembly.GetType("BepInEx.Paths", true).GetProperty("BepInExConfigPath").SetValue(null, cfg);
        Reset(); CallShell("Awake"); SeedNative();
        Check(Available(), "Awake installs mapper readiness immediately");
        Check(Pending() != null, "actual SE delayed library subscription retained");
        CallShell("OnDestroy");
        if (owner == null)
        {
            Check(!Available() && Pending() == null && disposals == 1, "captured SDK teardown removes readiness/subscription/transaction");
            Console.WriteLine("BASELINE_RED TRANSIENT_SHELL_DESTROYED_SDK_HOOKS availability=0 callbacks-removed=1 native-dispose=1");
            return 1;
        }
        Check(Available() && Pending() != null && disposals == 0, "transient shell loss preserves mapper hooks and pending callback");
        Check(messages.Any(m => m.Contains("GARRISON_OWNER shell-destroyed")), "bounded shell marker is distinct from cleanup");
        Pending().DynamicInvoke(Context()); Check(callbacks == 1, "delayed callback after dead shell still executes managed initializer");
        CallShell("Awake"); Check(allocations == 1 && Pending().GetInvocationList().Length == 1, "duplicate Awake does not reinstall or resubscribe");
        CallDriver("OnApplicationQuit"); CheckStopped("quit removes original resources");
        Check(messages.Any(m => m.Contains("stage=owner-cleanup")), "cleanup trace phase is accurate");
        CallDriver("OnDestroy"); CallShell("OnDestroy"); Check(disposals == 1, "quit plus owner/shell destruction cleans exactly once");
        InvokeLibrary(); Check(callbacks == 1, "late callback after shutdown refused");
        CallShell("Awake"); Check(!Available() && allocations == 1, "stopped owner cannot resurrect hooks");

        Reset(); immediate = true; InstallContext(); CallShell("Awake"); SeedNative();
        Check(callbacks == 1 && Pending() == null && Available(), "actual SE ready add invokes immediately without retaining handler");
        CallShell("OnDestroy"); Check(disposals == 0 && Available(), "ready-library shell loss preserves runtime");
        CallDriver("OnDestroy"); CheckStopped("actual owner loss removes resources");

        Reset(); hostFailure = true; bool refused = false;
        try { CallShell("Awake"); } catch (InvalidOperationException ex) { refused = ex.Message == "Injected Unity allocation failure"; }
        Check(refused && !Available() && Pending() == null, "owner allocation failure aborts before new hooks/subscription");
        CallShell("OnDestroy"); Check(!Available(), "failed allocation shell loss stays closed");

        Reset(); partialHostLoss = true; refused = false;
        try { CallShell("Awake"); } catch (InvalidOperationException ex) { refused = ex.Message == "SDK owner lost during allocation"; }
        Check(refused && !Available() && Pending() == null, "partial owner loss cannot activate hooks");

        Reset(); activationLoss = true; refused = false;
        try { CallShell("Awake"); } catch (InvalidOperationException ex) { refused = ex.Message == "SDK owner lost during activation"; }
        Check(refused && !Available() && Pending() == null, "synchronous started logger owner loss cannot resurrect hooks");

        Reset(); sdk.GetType("ByzantineSdk.ManagedHooks").GetField("FixtureManagedBoundary", Static).SetValue(null, new Action(() => { api.GetMethod("SetAvailable", Static).Invoke(null, new object[] { true }); throw new InvalidOperationException("Injected Install failure"); }));
        refused = false; try { CallShell("Awake"); } catch (InvalidOperationException ex) { refused = ex.Message == "Injected Install failure"; }
        Check(refused && !Available() && Pending() == null, "post-owner Install exception stops owner and forwards same exception");
        CallShell("OnDestroy"); CallShell("Awake"); Check(!Available() && allocations == 1, "failed startup cannot resurrect on shell loss or duplicate Awake");

        Reset(); sdk.GetType("ByzantineSdk.ManagedHooks").GetField("FixtureManagedBoundary", Static).SetValue(null, new Action(() => { SeedNative(); CallDriver("OnDestroy"); Check(disposals == 0, "reentrant owner loss waits for post-Start Awake to finish"); }));
        CallShell("Awake"); CheckStopped("owner loss during Install leaves no resurrected readiness/subscription");
        InvokeLibrary(); Check(callbacks == 0, "post-Install shutdown refuses later native initialization");

        Reset(); immediate = true; InstallContext(); callback = () => { callbacks++; SeedNative(); throw new InvalidOperationException("Injected immediate library failure"); };
        refused = false; try { CallShell("Awake"); } catch (InvalidOperationException ex) { refused = ex.Message == "Injected immediate library failure"; }
        Check(refused && !Available() && disposals == 1, "actual immediate library add error cleans partial initializer exactly once");
        CallDriver("OnDestroy"); Check(disposals == 1, "startup catch and callback failure do not double dispose");

        Reset(); CallShell("Awake"); SeedNative(); loggerFailure = true;
        CallShell("OnDestroy"); Check(Available(), "throwing logger cannot turn shell loss into shutdown");
        CallDriver("OnApplicationQuit"); CheckStopped("throwing logger cannot prevent original cleanup");

        Reset(); CallShell("Awake"); SeedNative();
        callback = () => { callbacks++; throw new InvalidOperationException("Injected initializer failure"); };
        refused = false; try { InvokeLibrary(); } catch (InvalidOperationException ex) { refused = ex.Message == "Injected initializer failure"; }
        Check(refused, "initializer exception forwards unchanged");
        CallDriver("OnDestroy"); CheckStopped("callback finally releases owner gate after original error");

        Reset(); CallShell("Awake"); SeedNative();
        callback = () => { callbacks++; CallDriver("OnDestroy"); Check(disposals == 0, "reentrant destruction defers cleanup until callback exit"); };
        InvokeLibrary(); CheckStopped("reentrant initialization then owner loss cleans after callback finally");
        Check(messages.Any(m => m.Contains("stop-deferred")), "reentrant stop has a distinct bounded trace");

        Reset(); CallShell("Awake"); SeedNative();
        Type function = typeof(Func<>).MakeGenericType(libraryType), lazy = typeof(Lazy<>).MakeGenericType(libraryType);
        Delegate broken = Delegate.CreateDelegate(function, typeof(LifecycleReplay).GetMethod(nameof(BrokenLibrary), Static).MakeGenericMethod(libraryType));
        libraryType.GetField("lazy", Static).SetValue(null, Activator.CreateInstance(lazy, new object[] { broken }));
        CallDriver("OnDestroy"); Check(Available() && disposals == 0, "prior cleanup ordering limitation preserved if library getter throws before Uninstall");
        InvokeLibrary(); Check(callbacks == 0, "even cleanup failure leaves owner stopped and callback initialization refused");
        Check(messages.Any(m => m.Contains("cleanup-failed")), "prior cleanup failure is reported without a complete-detachment claim");

        Reset(); CallShell("Awake"); SeedNative();
        nativeType.GetField("FixtureNativeCleanup", Static).SetValue(null, new Action(() => { disposals++; throw new InvalidOperationException("Injected native disposal failure"); }));
        CallDriver("OnApplicationQuit"); Check(!Available() && Pending() == null && disposals == 1, "native dispose failure still leaves prior managed cleanup complete");
        CallDriver("OnDestroy"); Check(disposals == 1, "native disposal failure is bounded and not repeated");
        Check(messages.Any(m => m.Contains("cleanup-failed")), "failed cleanup logs its bounded reason");

        Reset(); CallShell("Awake"); SeedNative();
        var entered = new ManualResetEventSlim(false); var release = new ManualResetEventSlim(false); var stopped = new ManualResetEventSlim(false);
        callback = () => { callbacks++; entered.Set(); release.Wait(); };
        Exception callbackError = null, stopError = null;
        var initialization = new Thread(() => { try { InvokeLibrary(); } catch (Exception ex) { callbackError = ex; } }); initialization.Start();
        Check(entered.Wait(3000), "callback entered owner guard");
        var shutdown = new Thread(() => { try { CallDriver("OnDestroy"); } catch (Exception ex) { stopError = ex; } finally { stopped.Set(); } }); shutdown.Start();
        Check(!stopped.Wait(100), "cleanup waits for in-flight initialization");
        release.Set(); Check(initialization.Join(3000) && shutdown.Join(3000) && callbackError == null && stopError == null, "callback and cleanup serialize successfully");
        CheckStopped("serialized shutdown reaches original cleanup once");
        InvokeLibrary(); Check(callbacks == 1, "post-stop callback cannot acquire owner gate");

        Console.WriteLine("CANDIDATE_GREEN " + checks + " actual CLR lifecycle assertions: immediate/delayed library, dead shell, original cleanup route once, allocation/partial failure, duplicate/no resurrection, logger/native failure, callback exception/finally and concurrent shutdown.");
        Console.WriteLine("BOUNDARIES: Unity host allocation/dispatched callbacks are fixture-controlled; native initialization/transaction disposal and managed detour construction are stubbed. No game execution, Unity survival, real native detachment, save/load or author acceptance inferred.");
        return 0;
    }
    private static void Reset()
    {
        allocations = callbacks = disposals = 0; hostFailure = partialHostLoss = immediate = loggerFailure = activationLoss = false; callback = () => { callbacks++; };
        messages = new List<string>(); var logger = new ManualLogSource("SDK production lifetime fixture"); logger.LogEvent += (_, e) => { if (loggerFailure) throw new InvalidOperationException("Injected logger failure"); string m = e.Data.ToString(); messages.Add(m); if (activationLoss && m.Contains("GARRISON_OWNER started")) CallDriver("OnDestroy"); };
        shell = FormatterServices.GetUninitializedObject(plugin); plugin.BaseType.GetField("<Logger>k__BackingField", Instance).SetValue(shell, logger);
        library = FormatterServices.GetUninitializedObject(libraryType); libraryType.GetField("_sync", Instance).SetValue(library, new object());
        Type function = typeof(Func<>).MakeGenericType(libraryType), lazy = typeof(Lazy<>).MakeGenericType(libraryType);
        Delegate factory = Delegate.CreateDelegate(function, typeof(LifecycleReplay).GetMethod(nameof(Library), Static).MakeGenericMethod(libraryType));
        libraryType.GetField("lazy", Static).SetValue(null, Activator.CreateInstance(lazy, new object[] { factory }));
        plugin.GetField("FixtureLibraryBoundary", Static).SetValue(null, new Action(() => callback()));
        sdk.GetType("ByzantineSdk.ManagedHooks").GetField("FixtureManagedBoundary", Static).SetValue(null, new Action(() => { }));
        nativeType.GetField("FixtureNativeCleanup", Static).SetValue(null, new Action(() => { disposals++; }));
        api.GetMethod("SetAvailable", Static).Invoke(null, new object[] { false });
        if (owner != null)
        {
            foreach (string name in new[] { "active", "stopping", "shellLogged" }) owner.GetField(name, Static).SetValue(null, false);
            foreach (string name in new[] { "cleanup", "log" }) owner.GetField(name, Static).SetValue(null, null);
            owner.GetField("callbackDepth", Static).SetValue(null, 0); owner.GetField("stopReason", Static).SetValue(null, null);
            driver = FormatterServices.GetUninitializedObject(owner);
            owner.GetField("FixtureHostBoundary", Static).SetValue(null, new Action(() => { allocations++; if (partialHostLoss) CallDriver("OnDestroy"); if (hostFailure) throw new InvalidOperationException("Injected Unity allocation failure"); }));
        }
    }
    private static T Library<T>() { return (T)library; }
    private static T BrokenLibrary<T>() { throw new InvalidOperationException("Injected library getter failure"); }
    private static object Context() { return FormatterServices.GetUninitializedObject(libraryType.Assembly.GetType("SHCDESE.API.LowLevel.CrusaderLibraryLoadContext", true)); }
    private static void InstallContext() { if (immediate) libraryType.GetField("_loadContext", Instance).SetValue(library, Context()); }
    private static Delegate Pending() { return (Delegate)libraryType.GetField("_libraryLoaded", Instance).GetValue(library); }
    private static bool Available() { return (bool)api.GetProperty("IsAvailable").GetValue(null); }
    private static void SeedNative() { plugin.GetField("nativeHooks", Instance).SetValue(shell, FormatterServices.GetUninitializedObject(nativeType)); }
    private static void CheckStopped(string label) { Check(!Available() && Pending() == null && disposals == 1, label); }
    private static void CallShell(string method) { Invoke(plugin.GetMethod(method, Instance), shell, null); }
    private static void CallDriver(string method) { Invoke(owner.GetMethod(method, Instance), driver, null); }
    private static void InvokeLibrary() { Invoke(plugin.GetMethod("OnLibraryLoaded", Instance), shell, new[] { Context() }); }
    private static void Invoke(MethodInfo method, object receiver, object[] args) { try { method.Invoke(receiver, args); } catch (TargetInvocationException ex) { System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(ex.InnerException).Throw(); throw; } }
    private static void Check(bool condition, string label) { if (!condition) throw new InvalidOperationException(label); checks++; }
}
