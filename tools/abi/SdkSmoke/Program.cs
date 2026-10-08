using R3;
using SHCDESE.EventAPI;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;

// usage: SdkSmoke <game folder> <ByzantineSdk.dll>
internal static class Program
{
    private static readonly Dictionary<string, string> index = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    private static int failures;

    private static void Check(bool ok, string what) { Console.WriteLine((ok ? "PASS " : "FAIL ") + what); if (!ok) failures++; }

    private static int Main(string[] args)
    {
        string game = args[0], sdkPath = Path.GetFullPath(args[1]);
        foreach (var dir in new[] { Path.Combine(game, "BepInEx", "plugins", "000shcdese"), Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core") })
            foreach (var f in Directory.GetFiles(dir, "*.dll"))
                try { var n = AssemblyName.GetAssemblyName(f).Name; if (!index.ContainsKey(n)) index[n] = f; } catch { }
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            var name = new AssemblyName(e.Name).Name;
            if (name == "mscorlib" || name == "netstandard") return null;
            return index.TryGetValue(name, out var p) ? Assembly.LoadFrom(p) : null;
        };
        return Run(sdkPath);
    }

    private static int Run(string sdkPath)
    {
        var sdk = Assembly.LoadFrom(sdkPath);
        Console.WriteLine("ByzantineSdk " + sdk.GetName().Version + " against SHCDESE " + typeof(EventHookBase).Assembly.GetName().Version);

        // 1. Every startup contract resolves on the real assemblies (the code path Contracts.Verify runs).
        var contracts = sdk.GetType("ByzantineSdk.Contracts", true);
        var all = (Array)contracts.GetField("All", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null);
        foreach (var entry in all)
        {
            var t = entry.GetType();
            string name = (string)t.GetField("Item1").GetValue(entry);
            var present = (Delegate)t.GetField("Item2").GetValue(entry);
            bool ok;
            try { ok = (bool)present.DynamicInvoke(); } catch (Exception ex) { Console.WriteLine("    " + (ex.InnerException ?? ex).Message); ok = false; }
            Check(ok, "contract resolves at run time: " + name);
        }

        // 2. A mapper event raised through SeCompat.Raise (SE's internal R3EventHook.Raise) reaches a subscriber.
        var mapperApi = sdk.GetType("ByzantineSdk.GameMapperAPI", true);
        var startedType = sdk.GetType("ByzantineSdk.MapperStartedEventArgs", true);
        var placementType = sdk.GetType("ByzantineSdk.MapperPlacementEventArgs", true);
        var raise = sdk.GetType("ByzantineSdk.SeCompat", true).GetMethod("Raise", BindingFlags.Static | BindingFlags.NonPublic);
        int seenMapper = -1, seenResult = -1;
        var started = mapperApi.GetField("OnStarted").GetValue(null);
        var observable = started.GetType().GetProperty("Observable").GetValue(started);
        // Subscribe with R3's own extension (Subscribe<T>(Observable<T>, Action<T>)), as the Garrison does.
        var subscribe = typeof(ObservableSubscribeExtensions).GetMethods(BindingFlags.Public | BindingFlags.Static)
            .First(m => m.Name == "Subscribe" && m.IsGenericMethodDefinition && m.GetParameters().Length == 2 &&
                        m.GetParameters()[1].ParameterType.IsGenericType && m.GetParameters()[1].ParameterType.GetGenericTypeDefinition() == typeof(Action<>))
            .MakeGenericMethod(startedType);
        relayTarget = e => { seenMapper = (int)startedType.GetProperty("Mapper").GetValue(e); seenResult = (int)startedType.GetProperty("Result").GetValue(e); };
        var handler = Delegate.CreateDelegate(typeof(Action<>).MakeGenericType(startedType),
            typeof(Program).GetMethod(nameof(Relay), BindingFlags.Static | BindingFlags.NonPublic).MakeGenericMethod(startedType));
        var subscription = (IDisposable)subscribe.Invoke(null, new[] { observable, handler });
        var args = Activator.CreateInstance(startedType, BindingFlags.Instance | BindingFlags.NonPublic, null, new object[] { 42, 7 }, null);
        raise.MakeGenericMethod(startedType).Invoke(null, new[] { started, args });
        Check(seenMapper == 42 && seenResult == 7, $"OnStarted raised through SE's internal Raise reaches a subscriber (mapper {seenMapper}, result {seenResult})");
        subscription.Dispose();

        // 3. Placement args keep SkipOriginal across the observer, as the Garrison relies on.
        var placement = mapperApi.GetField("OnPlacement").GetValue(null);
        var pargs = Activator.CreateInstance(placementType, BindingFlags.Instance | BindingFlags.NonPublic, null,
            new object[] { EventHookPhase.Pre, 9, 10, 11, 5, 1, true, false, 1 }, null);
        var pobs = placement.GetType().GetProperty("Observable").GetValue(placement);
        relayTarget = e => placementType.GetProperty("SkipOriginal").SetValue(e, true);
        var psub = (IDisposable)typeof(ObservableSubscribeExtensions).GetMethods(BindingFlags.Public | BindingFlags.Static)
            .First(m => m.Name == "Subscribe" && m.IsGenericMethodDefinition && m.GetParameters().Length == 2 &&
                        m.GetParameters()[1].ParameterType.IsGenericType && m.GetParameters()[1].ParameterType.GetGenericTypeDefinition() == typeof(Action<>))
            .MakeGenericMethod(placementType)
            .Invoke(null, new[] { pobs, Delegate.CreateDelegate(typeof(Action<>).MakeGenericType(placementType), typeof(Program).GetMethod(nameof(Relay), BindingFlags.Static | BindingFlags.NonPublic).MakeGenericMethod(placementType)) });
        raise.MakeGenericMethod(placementType).Invoke(null, new[] { placement, pargs });
        Check((bool)placementType.GetProperty("SkipOriginal").GetValue(pargs) && (bool)placementType.GetProperty("IsCommittedClick").GetValue(pargs),
            "OnPlacement observer can claim a committed click (SkipOriginal round-trips)");
        psub.Dispose();

        Console.WriteLine(failures == 0 ? "ALL SDK SMOKE CHECKS PASSED" : failures + " SDK SMOKE CHECK(S) FAILED");
        return failures == 0 ? 0 : 2;
    }

    private static Action<object> relayTarget;
    private static void Relay<T>(T e) => relayTarget(e);
}
