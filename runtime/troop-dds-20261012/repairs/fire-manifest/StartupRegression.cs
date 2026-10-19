using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.Interop.Enums;

// One production assembly per process: the old and candidate modules have the
// same CLR identity and must never be loaded together in the default context.
// StartupFixture is linked unchanged. Its private mapped native image, API
// singletons and native leaf callees remain explicitly synthetic boundaries.
internal static class FireManifestStartupRegression
{
    private const string OriginalManifest = "A33678A6903D0365542024B742CA048A933A5D1D30F05A20C55CC2368803174F";
    // Actual embedded resource in the captured b701 release, independently
    // supplied by the patch operator; not the editable source TSV's EOL bytes.
    private const string SocketHash = "0E10B1839E543EC910490D46AA4797E9B4B9E92AE92A81062D0D1153E1E8FFD7";
    private const string Mismatch = "Fire Siphoner atlas differs from the nozzle socket source; refusing mismatched effect placement.";
    private const BindingFlags ObserverFields = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
    private static readonly string[] MapRoutes = { "OnUnloadMap", "OnLoadMap", "OnLoadSave", "OnStartMap" };
    private static readonly List<Observation> Observations = new List<Observation>();
    private static string observedAtlasConstant;
    private static string observedSocketHash;
    private static string observedPluginVersion;
    private static bool fixtureCreated, constructorAttempted, constructorSucceeded, fixtureDisposed;

    private static int Main(string[] args)
    {
        if (args.Length != 7 || (args[0] != "old-red" && args[0] != "candidate-green"))
            throw new ArgumentException("old-red|candidate-green <DLL> <captured game-shaped root> <captured native DLL> <exact DDS manifest> <DDS manifest SHA256> <fresh private output root>");
        string mode = args[0], dll = Absolute(args[1]), game = Absolute(args[2]), native = Absolute(args[3]);
        string manifest = Absolute(args[4]), expected = args[5].ToUpperInvariant(), output = Absolute(args[6]);
        Require(expected.Length == 64 && expected.All(Uri.IsHexDigit) && expected != OriginalManifest,
            "A distinct exact DDS manifest SHA256 is required.");
        Require(Environment.Is64BitProcess && OperatingSystem.IsWindows(), "This existing startup fixture requires Windows x64.");
        Require(!Directory.Exists(output) && !File.Exists(output), "Output must be a fresh private directory.");
        Require(!Within(output, game), "Fixture output must remain outside the dependency/game root.");
        Directory.CreateDirectory(output);
        string failure = null;
        try
        {
            AssemblyLoadContext.Default.Resolving += (context, name) => Resolve(context, name, game);
            Run(mode, dll, game, native, manifest, expected, output);
        }
        catch (Exception error)
        {
            failure = error.ToString();
            Console.Error.WriteLine("FAIL " + error.Message);
        }
        var result = new
        {
            schema = "dds_fire_manifest_startup_regression/1", mode, passed = failure == null, failure,
            inputDll = Pin(dll), inputManifest = Pin(manifest), expectedDdsManifestSHA256 = expected,
            inputNative = Pin(native), scriptExtender = Pin(Path.Combine(game, "BepInEx/plugins/000shcdese/SHCDESE.dll")),
            linkedStartupFixtureUsed = true, actualCreateFlamesCalled = constructorAttempted,
            actualConstructorSucceeded = constructorSucceeded, fixtureCreated, fixtureDisposed,
            observedAtlasConstant, observedSocketHash, observedPluginVersion,
            observations = Observations,
            boundary = "Actual unchanged StartupFixture.CreateFlames and actual release constructor, embedded sockets, R3 subscriptions, registered Post-release/map-reset callbacks and Dispose. Private mapped pinned native image; synthetic unit/map/tick state and native leaf callees. No running game, combat constructor, native combat acceptance, Unity drawing/GPU upload, sound, or author visual acceptance. Observer identities are read from actual R3 Subject observer storage, never fabricated counters. Unknown observer layouts fail closed.",
            noGameStartedOrControlled = true
        };
        File.WriteAllText(Path.Combine(output, "result.json"), JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        return failure == null ? 0 : 1;
    }

    private static void Run(string mode, string dll, string game, string native, string manifest, string expected, string output)
    {
        byte[] manifestBytes = File.ReadAllBytes(manifest);
        Require(manifestBytes.Length > 0 && manifestBytes.Length <= 1024 * 1024, "Only the bounded small manifest may be copied.");
        Require(Hash(manifestBytes) == expected, "Supplied DDS manifest bytes differ from their pin.");
        using (JsonDocument document = JsonDocument.Parse(manifestBytes))
        {
            JsonElement root = document.RootElement;
            Require(root.GetProperty("schema").GetString() == "byzantine_preview_assets/1", "Unexpected actual atlas schema.");
            int index = 0;
            foreach (JsonElement page in root.GetProperty("pages").EnumerateArray())
            {
                Require(page.GetProperty("name").GetString() == "page" + index + ".dds" &&
                    page.GetProperty("mask").GetString() == "page" + index + "_m.dds", "The pinned manifest is not the canonical DDS transport.");
                index++;
            }
            Require(index > 0, "The pinned DDS manifest contains no pages.");
        }
        string known = UnitRoot(output, "exact-dds", manifestBytes);
        byte[] unknown = (byte[])manifestBytes.Clone(); unknown[0] ^= 1;
        string unknownRoot = UnitRoot(output, "unknown-one-byte", unknown);
        string missing = UnitRoot(output, "missing-manifest", null);
        var fixture = new StartupFixture(game, dll, native);
        fixtureCreated = true;
        try
        {
            Type flamesType = fixture.Candidate.GetType("ByzantineUnits.FireSiphonerFlames", true);
            observedAtlasConstant = (string)flamesType.GetField("AtlasHash", StartupFixture.Fields).GetRawConstantValue();
            observedPluginVersion = fixture.Candidate.GetType("ByzantineUnits.UnitsPlugin", true).CustomAttributes
                .Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin").ConstructorArguments[2].Value as string;
            using (Stream sockets = fixture.Candidate.GetManifestResourceStream("ByzantineUnits.FireSockets"))
            {
                Require(sockets != null, "Actual embedded nozzle sockets are absent.");
                using var bytes = new MemoryStream(); sockets.CopyTo(bytes);
                observedSocketHash = Hash(bytes.ToArray());
            }
            Check(observedSocketHash == SocketHash, mode + "/exact_embedded_socket_bytes_preserved");
            Check(observedAtlasConstant == (mode == "old-red" ? OriginalManifest : expected),
                mode + "/declared_atlas_constant_matches_the_expected_release");
            Dictionary<string, object[]> baseline = Snapshot();
            int baselineTicks = fixture.TickSubscriptions;
            if (mode == "old-red")
            {
                Reject(fixture, known, typeof(InvalidDataException), Mismatch,
                    "old-red/exact_current_dds_manifest_rejected_by_original_constructor", baseline, baselineTicks);
            }
            else
            {
                object flames = null;
                try
                {
                    constructorAttempted = true;
                    flames = fixture.CreateFlames(known);
                    constructorSucceeded = true;
                    Check(((IList)StartupFixture.Get(flames, "subscriptions")).Count == 5,
                        "candidate-green/actual_constructor_registers_five_flame_routes");
                    Check(((IDictionary)StartupFixture.Get(flames, "sockets")).Count == 768,
                        "candidate-green/actual_constructor_loads_all_768_embedded_firing_sockets");
                    Check(ExactlyOneAdded(baseline, Snapshot()),
                        "candidate-green/one_actual_observer_added_to_each_declared_route");
                    Check(fixture.TickSubscriptions == baselineTicks,
                        "candidate-green/flame_constructor_does_not_create_a_combat_tick_driver");
                    fixture.Spawn(1, 1001); fixture.SetTick(100);
                    RaiseRelease(1, EventHookPhase.Pre, 0x22);
                    RaiseRelease(1, EventHookPhase.Post, 0);
                    Check(Pending(flames) == 0, "candidate-green/pre_phase_and_unrelated_projectile_do_not_queue_visuals");
                    RaiseRelease(1, EventHookPhase.Post, 0x22);
                    RaiseRelease(1, EventHookPhase.Post, 0x24);
                    Check(Pending(flames) == 2 && (long)StartupFixture.Get(flames, "releases") == 2,
                        "candidate-green/registered_actual_post_routes_queue_both_native_fallback_projectiles");
                    foreach (string route in MapRoutes)
                    {
                        int generation = (int)StartupFixture.Get(flames, "generation");
                        RaiseMap(route);
                        Check(Pending(flames) == 0 && (int)StartupFixture.Get(flames, "generation") == generation + 1,
                            "candidate-green/registered_" + route + "_clears_the_visual_queue");
                        RaiseRelease(1, EventHookPhase.Post, 0x22);
                    }
                }
                finally
                {
                    if (flames is IDisposable disposable) disposable.Dispose();
                }
                Check(flames != null && ((IList)StartupFixture.Get(flames, "subscriptions")).Count == 0 && Pending(flames) == 0,
                    "candidate-green/actual_disposal_clears_subscriptions_and_pending_visuals");
                Check(Same(baseline, Snapshot()) && fixture.TickSubscriptions == baselineTicks,
                    "candidate-green/actual_disposal_restores_every_route_observer_identity");
                int disposedGeneration = (int)StartupFixture.Get(flames, "generation");
                long disposedReleases = (long)StartupFixture.Get(flames, "releases");
                RaiseRelease(1, EventHookPhase.Post, 0x22);
                foreach (string route in MapRoutes) RaiseMap(route);
                Check(Pending(flames) == 0 && (int)StartupFixture.Get(flames, "generation") == disposedGeneration &&
                    (long)StartupFixture.Get(flames, "releases") == disposedReleases,
                    "candidate-green/disposed_actual_object_receives_no_registered_callbacks");
                ((IDisposable)flames).Dispose();
                Check(Same(baseline, Snapshot()), "candidate-green/repeated_actual_disposal_is_safe");
            }
            Reject(fixture, unknownRoot, typeof(InvalidDataException), Mismatch,
                mode + "/one_byte_unknown_manifest_rejected_before_subscriptions", baseline, baselineTicks);
            Reject(fixture, missing, typeof(FileNotFoundException), null,
                mode + "/missing_manifest_rejected_before_subscriptions", baseline, baselineTicks);
            if (mode == "candidate-green")
            {
                // Last case: disposing this private-process Subject intentionally
                // makes the fifth real Subscribe fail after four successful ones.
                ((IDisposable)StartupFixture.Get(MapHook("OnStartMap"), "_subject")).Dispose();
                Reject(fixture, known, typeof(ObjectDisposedException), null,
                    "candidate-green/actual_fifth_subscription_failure_rolls_back_four_prior_routes", baseline, baselineTicks);
            }
        }
        finally
        {
            fixture.Dispose();
            fixtureDisposed = true;
        }
    }

    private static void Reject(StartupFixture fixture, string root, Type expected, string message,
        string label, Dictionary<string, object[]> baseline, int ticks)
    {
        Exception caught = null; object unexpected = null;
        try
        {
            constructorAttempted = true; unexpected = fixture.CreateFlames(root);
            if (unexpected != null) constructorSucceeded = true;
        }
        catch (Exception error)
        {
            while (error is TargetInvocationException && error.InnerException != null) error = error.InnerException;
            caught = error;
        }
        finally { if (unexpected is IDisposable disposable) disposable.Dispose(); }
        Check(unexpected == null && caught != null && caught.GetType() == expected && (message == null || caught.Message == message), label);
        Check(Same(baseline, Snapshot()) && fixture.TickSubscriptions == ticks, label + "/no_route_or_tick_subscription_leak");
    }

    private static int Pending(object flames) => (int)StartupFixture.Get(flames, "pending").GetType()
        .GetProperty("Count").GetValue(StartupFixture.Get(flames, "pending"));

    private static void RaiseRelease(int unit, EventHookPhase phase, int projectile)
    {
        var shot = new ProjectileSpawnEventArgs(phase, unit, 1, 1, 800, 800, 0, 840, 800, 30, (ProjectileType)projectile, 0);
        StartupFixture.Raise(ProjectileR3EventHooks.OnProjectileSpawn, shot);
        Require(!shot.SkipOriginalFunction, "The flame-only route unexpectedly suppressed a native attack.");
    }

    private static object MapHook(string name) => typeof(MapLoaderR3EventHooks).GetField(name, StartupFixture.Fields).GetValue(null);
    private static void RaiseMap(string name)
    {
        object hook = MapHook(name);
        Type eventType = hook.GetType().GetGenericArguments().Single();
        StartupFixture.Raise(hook, RuntimeHelpers.GetUninitializedObject(eventType));
    }

    private static Dictionary<string, object[]> Snapshot()
    {
        var result = new Dictionary<string, object[]> { ["OnProjectileSpawn"] = Observers(ProjectileR3EventHooks.OnProjectileSpawn) };
        foreach (string name in MapRoutes) result.Add(name, Observers(MapHook(name)));
        return result;
    }

    // The pinned R3 Subject stores a linked list of ObserverNode values.
    // Inspect that actual list without calling or replacing any production route.
    private static object[] Observers(object hook)
    {
        object subject = StartupFixture.Get(hook, "_subject");
        Type type = subject.GetType();
        Require(type.IsGenericType && type.GetGenericTypeDefinition().FullName == "R3.Subject`1",
            "Unsupported actual R3 subject type: " + type.FullName);
        FieldInfo rootField = type.GetField("root", ObserverFields);
        Require(rootField != null && rootField.FieldType.Name == "ObserverNode",
            "Unsupported actual R3 linked observer root");
        object first = rootField.GetValue(subject);
        if (first == null) return Array.Empty<object>();
        var values = new List<object>();
        var seen = new HashSet<object>(ReferenceEqualityComparer.Instance);
        object node = first;
        while (node != null)
        {
            if (!seen.Add(node))
            {
                Require(ReferenceEquals(node, first), "Unexpected R3 observer-list cycle");
                break;
            }
            Require(seen.Count <= 1024 && node.GetType() == rootField.FieldType, "Unbounded or foreign R3 observer node");
            Type nt = node.GetType();
            FieldInfo observer = nt.GetField("Observer", ObserverFields), parent = nt.GetField("parent", ObserverFields);
            FieldInfo next = nt.GetField("<Next>k__BackingField", ObserverFields);
            Require(observer != null && parent != null && next != null && next.FieldType == nt,
                "Unknown pinned R3 ObserverNode field layout");
            object value = observer.GetValue(node);
            Require(value != null && ReferenceEquals(parent.GetValue(node), subject), "Detached or empty R3 observer node");
            values.Add(value); node = next.GetValue(node);
        }
        return values.ToArray();
    }

    private static bool Same(Dictionary<string, object[]> a, Dictionary<string, object[]> b) =>
        a.Keys.OrderBy(x => x).SequenceEqual(b.Keys.OrderBy(x => x)) && a.All(p =>
            p.Value.Length == b[p.Key].Length && new HashSet<object>(p.Value, ReferenceEqualityComparer.Instance).SetEquals(b[p.Key]));
    private static bool ExactlyOneAdded(Dictionary<string, object[]> a, Dictionary<string, object[]> b) =>
        a.Keys.OrderBy(x => x).SequenceEqual(b.Keys.OrderBy(x => x)) && a.All(p =>
            b[p.Key].Length == p.Value.Length + 1 && p.Value.All(x => b[p.Key].Any(y => ReferenceEquals(x, y))));

    private static string UnitRoot(string output, string name, byte[] manifest)
    {
        string root = Path.Combine(output, name), directory = Path.Combine(root, "FireSiphoner/body_arab_grenadier");
        Directory.CreateDirectory(directory);
        if (manifest != null) File.WriteAllBytes(Path.Combine(directory, "manifest.json"), manifest);
        return root;
    }
    private static Assembly Resolve(AssemblyLoadContext context, AssemblyName name, string root)
    {
        foreach (string relative in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed", "BepInEx/plugins/ByzantineSdk", "BepInEx/plugins/ByzantineTeamHeraldry" })
        {
            string path = Path.Combine(root, relative, name.Name + ".dll");
            if (File.Exists(path)) return context.LoadFromAssemblyPath(path);
        }
        return null;
    }
    private static string Absolute(string path)
    {
        Require(Path.IsPathFullyQualified(path), "All fixture paths must be explicit absolute paths.");
        return Path.GetFullPath(path);
    }
    private static bool Within(string path, string root) => path.Equals(root, StringComparison.OrdinalIgnoreCase) ||
        path.StartsWith(root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);
    private static object Pin(string path) => new { path, sha256 = Hash(File.ReadAllBytes(path)), bytes = new FileInfo(path).Length };
    private static string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes));
    private static void Check(bool value, string name)
    {
        Observations.Add(new Observation(name, value));
        Require(value, name);
        Console.WriteLine("PASS " + name);
    }
    private static void Require(bool value, string message) { if (!value) throw new InvalidDataException(message); }
    private sealed record Observation(string name, bool passed);
}
