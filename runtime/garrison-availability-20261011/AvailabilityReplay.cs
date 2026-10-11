using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using BepInEx.Logging;

// Runs the captured production SDK's managed availability and cleanup path.
// No Unity methods, detour constructors, native calls or plugin constructors run.
internal static class AvailabilityReplay
{
    private static readonly Dictionary<string, string> dependencies = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    private static readonly List<string> messages = new List<string>();
    private const BindingFlags HiddenStatic = BindingFlags.NonPublic | BindingFlags.Static;

    private static int Main(string[] args)
    {
        foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            foreach (string file in Directory.GetFiles(Path.Combine(args[0], directory), "*.dll"))
                try { string name = AssemblyName.GetAssemblyName(file).Name; if (!dependencies.ContainsKey(name)) dependencies[name] = file; } catch (BadImageFormatException) { }
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) => dependencies.TryGetValue(new AssemblyName(e.Name).Name, out string file) ? Assembly.LoadFrom(file) : null;
        return Run(Path.GetFullPath(args[1]));
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Run(string sdkPath)
    {
        Assembly sdk = Assembly.LoadFrom(sdkPath);
        Type api = sdk.GetType("ByzantineSdk.GameMapperAPI", true);
        Type hooks = sdk.GetType("ByzantineSdk.ManagedHooks", true);
        Type helper = sdk.GetType("ByzantineSdkDiagnostics.MapperTrace", true);
        var logger = new ManualLogSource("Garrison availability offline replay");
        logger.LogEvent += (_, e) => messages.Add(e.Data.ToString());
        SetSource(sdk, logger);
        Require(!Available(api), "Fresh managed state unexpectedly available");
        SetAvailable(api, true);
        Require(Available(api), "Actual setter did not make getter true");
        object started = api.GetField("OnStarted").GetValue(null);
        object placement = api.GetField("OnPlacement").GetValue(null);
        Require(started != null && placement != null && Available(api), "Event initialization cleared flag");
        Console.WriteLine("PASS actual getter/setter and event initialization: IsAvailable stores the supplied Boolean; event access does not clear it.");

        // Hooks stay null: actual cleanup takes its existing null-safe branches.
        Require(hooks.GetFields(HiddenStatic).Where(f => f.Name == "startMapper" || f.Name == "placeMapper" || f.Name == "setUpInBuilding" || f.Name == "guiUpdate").All(f => f.GetValue(null) == null), "Unexpected live hook objects in offline replay");
        messages.Clear();
        hooks.GetMethod("Uninstall", HiddenStatic).Invoke(null, null);
        Require(!Available(api), "Actual Uninstall did not clear availability");
        Type lifetime = sdk.GetType("ByzantineSdkDiagnostics.LifetimeTrace", false);
        if (lifetime == null) Require(messages.Count == 0, "First-click-gated diagnostic unexpectedly recorded earlier cleanup");
        else Require(messages.Any(m => m.Contains("stage=availability-written value=0") && m.Contains("ManagedHooks.Uninstall")), "Actual pre-first-click flag writer not recorded");
        bool result = Begin(api);
        Require(!result, "Unavailable SDK admitted placement");
        Require(messages.Any(m => m.Contains("stage=sdk-available mapper=87 value=0")) && !messages.Any(m => m.Contains("stage=dispatch-enter")), "Actual unavailable entry did not reproduce author rejection stage");
        Console.WriteLine("PASS conditional causal replay: true state -> actual Uninstall -> false state -> actual BeginPlacement returns false before Unity/native dispatch. This reproduces cleanup's effect, not its live caller.");
        Console.WriteLine(lifetime == null ? "RED current lifetime coverage: actual pre-first-click Uninstall is silent because the mapper diagnostic has not activated." : "GREEN actual private setter records the pre-first-click false write and Uninstall caller before mapper activation.");

        SetAvailable(api, true); messages.Clear();
        hooks.GetMethod("Uninstall", HiddenStatic).Invoke(null, null);
        Require(!Available(api) && messages.Any(m => m.Contains("stage=sdk-uninstall")), "Post-first-click Uninstall lost trace");
        Console.WriteLine("PASS existing cleanup trace appears only after explicit Begin activation.");

        // Identical bytes/MVID can still have independent state in this CLR load mode.
        // This is a negative identity control, not evidence that the game uses it.
        Assembly copy = Assembly.Load(File.ReadAllBytes(sdkPath));
        Require(!ReferenceEquals(sdk, copy) && sdk.ManifestModule.ModuleVersionId == copy.ManifestModule.ModuleVersionId, "Duplicate-load negative control unavailable");
        Type copyApi = copy.GetType("ByzantineSdk.GameMapperAPI", true);
        SetAvailable(api, true);
        Require(!Available(copyApi) && Available(api), "Same-MVID load copies unexpectedly share flag state");
        messages.Clear();
        Require(!Begin(copyApi) && messages.Count == 0, "Uninitialized copy should reject silently with its null logger");
        SetSource(copy, logger);
        Require(!Begin(copyApi) && messages.Any(m => m.Contains("stage=sdk-available mapper=87 value=0")), "Explicitly seeded copy did not record its independent false state");
        Console.WriteLine("PASS .NET CLR duplicate-load negative control: identical MVID has independent flags; untouched copy has null logger and is silent. Artificial logger seeding is explicitly required to mimic the observed trace.");
        if (lifetime != null)
        {
            FieldInfo count = lifetime.GetField("count", HiddenStatic), output = lifetime.GetField("Log", HiddenStatic);
            MethodInfo mark = lifetime.GetMethod("Mark", HiddenStatic);
            count.SetValue(null, 0); messages.Clear();
            for (int i = 0; i < 200; i++) mark.Invoke(null, new object[] { "test", null });
            Require(messages.Count == 64 && messages.Last() == "GARRISON_LIFETIME schema=1 stage=budget-exhausted record=64", "Independent lifetime budget/marker failed");
            count.SetValue(null, 0); messages.Clear();
            output.SetValue(null, null); SetAvailable(api, false); Require(!Available(api) && messages.Count == 0, "Missing lifetime sink changed flag store");
            output.SetValue(null, new Action<string>(_ => { throw new InvalidOperationException("Injected lifetime logger failure"); }));
            foreach (bool value in new[] { true, false }) { SetAvailable(api, value); Require(Available(api) == value, "Throwing lifetime logger changed flag store"); }
            SetAvailable(api, true); hooks.GetMethod("Uninstall", HiddenStatic).Invoke(null, null); Require(!Available(api), "Throwing lifetime logger interrupted original cleanup");
            Console.WriteLine("PASS actual independent lifetime64/200 cap and missing/throwing logger: original setter/cleanup values preserved.");
        }
        return 0;
    }

    private static bool Begin(Type api)
    {
        MethodInfo method = api.GetMethod("BeginPlacement");
        object mapper = Enum.ToObject(method.GetParameters()[0].ParameterType, 87);
        return (bool)method.Invoke(null, new[] { mapper });
    }
    private static bool Available(Type api) => (bool)api.GetProperty("IsAvailable").GetValue(null);
    private static void SetAvailable(Type api, bool value) => api.GetMethod("SetAvailable", HiddenStatic).Invoke(null, new object[] { value });
    private static void SetSource(Assembly sdk, ManualLogSource source)
    {
        Type log = sdk.GetType("ByzantineSdk.LogHelper", true);
        log.GetField("Source", HiddenStatic).SetValue(null, source);
        Type lifetime = sdk.GetType("ByzantineSdkDiagnostics.LifetimeTrace", false);
        if (lifetime != null) lifetime.GetField("Log", HiddenStatic).SetValue(null, Delegate.CreateDelegate(typeof(Action<string>), log.GetMethod("Information", HiddenStatic)));
    }
    private static void Require(bool condition, string reason) { if (!condition) throw new InvalidOperationException(reason); }
}
