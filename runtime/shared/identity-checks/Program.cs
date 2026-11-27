// IdentityChecks --old <APIShared 0.73.4 DLL> --new <APIShared develop DLL> --game <game folder>
// Offline proof for runtime/shared/ApiSharedUnitIdentities.cs (Units 0.1.77.2, Preview 0.1.18.3):
//   1. binding against the real APIShared DLLs (one child process each): 0.73.4 refuses, develop binds every member;
//   2. the variant IDs both plugins register are valid and distinct in APIShared's own registry code;
//   3. SharedIdentityPublisher behaviour with fakes: new marks, multiplayer, readiness, pacing, cancellation, restarts;
//   4. measured cost: APIShared's real UnitIdentityRegistry.Mark at growing mark counts (its per-mark republish), the
//      publisher's idle tick, and this route's reflection call.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using ByzantineSharedIdentity;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }

    // Exactly the IDs and carriers Units 0.1.77.2 (UnitCatalog + SharedVariantId) and Preview 0.1.18.3 register.
    internal static readonly KeyValuePair<string, int>[] UnitsVariants =
    {
        V("byzantine:vanguard", 0), V("byzantine:sentinel", 0), V("byzantine:fire_siphoner", 0), V("byzantine:cataphract", 0),
        V("byzantine:icon_bearer", 0), V("byzantine:varangian/danish_axe", 0), V("byzantine:varangian/sword_shield", 0),
        V("byzantine:varangian/one_hand_axe", 0),
    };
    internal static readonly KeyValuePair<string, int>[] PreviewVariants = { V("byzantine:hoplite", 0), V("byzantine:border_rider", 0) };
    private static KeyValuePair<string, int> V(string id, int carrier) => new KeyValuePair<string, int>(id, carrier);

    private static int Main(string[] args)
    {
        var a = new Dictionary<string, string>();
        for (int i = 0; i + 1 < args.Length; i += 2) a[args[i]] = args[i + 1];
        string game = a["--game"];
        string[] dirs = { Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core"),
            Path.Combine(game, "BepInEx", "plugins", "000shcdese") };
        if (a.ContainsKey("--child")) return Child(a["--child"], a["--api"], a.ContainsKey("--units") ? a["--units"] : null, dirs);

        string self = Assembly.GetExecutingAssembly().Location;
        Console.WriteLine("== 1. binding against the real APIShared DLLs");
        Check(Run(self, game, "bind-old", a["--old"]) == 0, "APIShared 0.73.4: binding refuses (no UnitIdentities); private path only");
        Check(Run(self, game, "bind-new", a["--new"]) == 0, "APIShared develop: every member binds");
        Check(Run(self, game, "register-offline", a["--new"]) == 0, "APIShared develop: the registration call path runs offline without crashing");
        Console.WriteLine("== 2. variant IDs in APIShared's own registry");
        Check(Run(self, game, "ids", a["--new"], a.ContainsKey("--units") ? a["--units"] : null) == 0, "variant IDs valid and distinct; Units IDs match its built catalog");
        Console.WriteLine("== 3. SharedIdentityPublisher");
        PublisherChecks();
        Console.WriteLine("== 4. measured cost");
        Check(Run(self, game, "time", a["--old"]) == 0, "capability probe startup cost measured (installed 0.73.4)");
        Check(Run(self, game, "time", a["--new"]) == 0, "capability probe startup cost measured (develop)");
        Check(Run(self, game, "cost", a["--new"]) == 0, "APIShared registry mark cost measured");
        IdleTickCost();
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    private static int Run(string self, string game, string mode, string api, string units = null)
    {
        var info = new ProcessStartInfo(self) { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true,
            Arguments = $"--child {mode} --api \"{api}\" --game \"{game}\"" + (units != null ? $" --units \"{units}\"" : "") };
        using (Process child = Process.Start(info))
        {
            string output = child.StandardOutput.ReadToEnd() + child.StandardError.ReadToEnd();
            child.WaitForExit();
            foreach (string line in output.Split('\n').Where(l => l.Trim().Length > 0)) Console.WriteLine("  [" + mode + "] " + line.TrimEnd());
            return child.ExitCode;
        }
    }

    // ---- child modes ---------------------------------------------------------------------------------------------
    private static int Child(string mode, string apiPath, string unitsPath, string[] dirs)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name;
            if (name == "APIShared") return Assembly.LoadFrom(apiPath);
            foreach (string d in dirs.Concat(new[] { Path.GetDirectoryName(apiPath) }))
            { string p = Path.Combine(d, name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        Assembly api = Assembly.LoadFrom(apiPath);
        Console.WriteLine($"APIShared {api.GetName().Version}");
        var logs = new List<string>();
        switch (mode)
        {
            case "time":
            {
                // Startup cost of the capability probe as the plugins run it: FindLoaded + TryBind (cold, then warm).
                var clock = Stopwatch.StartNew();
                Assembly found = ApiSharedUnitIdentities.FindLoaded();
                var cold = ApiSharedUnitIdentities.TryBind(found, "ByzantinePreview", PreviewVariants, logs.Add, out string coldReason);
                double coldMs = clock.Elapsed.TotalMilliseconds;
                clock.Restart();
                for (int i = 0; i < 100; i++) ApiSharedUnitIdentities.TryBind(ApiSharedUnitIdentities.FindLoaded(), "ByzantinePreview", PreviewVariants, logs.Add, out _);
                double warmMs = clock.Elapsed.TotalMilliseconds / 100;
                Console.WriteLine($"probe against APIShared {api.GetName().Version}: cold {coldMs:0.00} ms (JIT and first reflection), warm {warmMs:0.000} ms; {(cold == null ? "refused: " + coldReason : "bound")}");
                return 0;
            }
            case "bind-old":
            {
                var route = ApiSharedUnitIdentities.TryBind(api, "ByzantineUnits", UnitsVariants, logs.Add, out string reason);
                Console.WriteLine("TryBind: " + (route == null ? "null, " + reason : "BOUND"));
                return route == null && reason.Contains("UnitIdentities") ? 0 : 1;
            }
            case "bind-new":
            {
                var units = ApiSharedUnitIdentities.TryBind(api, "ByzantineUnits", UnitsVariants, logs.Add, out string r1);
                var preview = ApiSharedUnitIdentities.TryBind(api, "ByzantinePreview", PreviewVariants, logs.Add, out string r2);
                Console.WriteLine("TryBind Units: " + (units == null ? "null, " + r1 : "bound") + "; Preview: " + (preview == null ? "null, " + r2 : "bound"));
                return units != null && preview != null && !units.Registered && units.VariantCount == 0 ? 0 : 1;
            }
            case "register-offline":
            {
                // WhenReady never fires without the game; call the route's ready callback directly so the real
                // ForMod -> UnitIdentities -> TryRegisterVariant reflection path runs. Outside the game APIShared may
                // refuse (no runtime); the check is that the call path works and failures stay inside the route.
                var route = ApiSharedUnitIdentities.TryBind(api, "ByzantineUnits", UnitsVariants, logs.Add, out string reason);
                if (route == null) { Console.WriteLine("bind failed: " + reason); return 1; }
                MethodInfo onReady = typeof(ApiSharedUnitIdentities).GetMethod("OnReady", BindingFlags.NonPublic | BindingFlags.Instance);
                // The plugin's Awake captured "Unity's" context; a ready callback from another thread posts to it.
                var unity = new RecordingContext();
                SynchronizationContext.SetSynchronizationContext(unity);
                ApiSharedUnitIdentities.CaptureUnityThread();
                SynchronizationContext.SetSynchronizationContext(null);
                onReady.Invoke(route, new object[] { null });
                Console.WriteLine($"ready callback off the captured thread: {unity.Posted} registration post(s), registered so far {route.Registered}");
                if (unity.Posted != 1 || route.Registered) return 1;
                unity.RunPosted(); // on the "Unity" thread: APIShared still refuses outside the game, inside the route
                foreach (string l in logs) Console.WriteLine("route log: " + l);
                Console.WriteLine($"registered {route.Registered}, variants {route.VariantCount}, faults {route.Faults}, diagnostic {route.Diagnostic ?? "none"}");
                bool marked = route.TryMark("byzantine:vanguard", 5, 77u, out string markReason);
                Console.WriteLine($"TryMark outside a native world: {marked}, {markReason}");
                bool unknown = route.TryMark("byzantine:not_registered", 5, 77u, out string unknownReason);
                Console.WriteLine($"TryMark unknown variant: {unknown}, {unknownReason}");
                return !marked && !unknown ? 0 : 1;
            }
            case "ids":
            {
                Type registryType = api.GetType("APIShared.Units.UnitIdentityRegistry", true);
                MethodInfo valid = registryType.GetMethod("ValidText", BindingFlags.NonPublic | BindingFlags.Static);
                object registry = NewRegistry(api, out _);
                MethodInfo register = registryType.GetMethod("Register", BindingFlags.NonPublic | BindingFlags.Instance);
                int ok = 0;
                foreach (var set in new[] { ("ByzantineUnits", UnitsVariants), ("ByzantinePreview", PreviewVariants) })
                    foreach (var v in set.Item2)
                    {
                        object[] rargs = { set.Item1, v.Key, 74, null, null };
                        bool validText = (bool)valid.Invoke(null, new object[] { v.Key });
                        bool registered = (bool)register.Invoke(registry, rargs);
                        if (validText && registered) ok++; else Console.WriteLine($"refused {set.Item1}/{v.Key}: {rargs[4]}");
                    }
                Console.WriteLine($"{ok} of {UnitsVariants.Length + PreviewVariants.Length} IDs valid and registered once each");
                object[] dup = { "ByzantineUnits", "byzantine:vanguard", 74, null, null };
                bool duplicate = (bool)register.Invoke(registry, dup);
                Console.WriteLine($"duplicate registration refused: {!duplicate} ({dup[4]})");
                bool catalogMatches = true;
                if (unitsPath != null)
                {
                    // The real catalog: UnitCatalog.Variants mapped through UnitPlacement.SharedVariantId from the built DLL.
                    try
                    {
                        Assembly unitsAssembly = Assembly.LoadFrom(unitsPath);
                        var variants = (Array)unitsAssembly.GetType("ByzantineUnits.UnitCatalog", true).GetField("Variants").GetValue(null);
                        MethodInfo id = unitsAssembly.GetType("ByzantineUnits.UnitPlacement", true).GetMethod("SharedVariantId", BindingFlags.NonPublic | BindingFlags.Static);
                        var built = variants.Cast<object>().Select(v => (string)id.Invoke(null, new[] { v })).ToList();
                        catalogMatches = built.SequenceEqual(UnitsVariants.Select(v => v.Key));
                        Console.WriteLine("built Units catalog IDs: " + string.Join(", ", built) + (catalogMatches ? " (match)" : " (DIFFER)"));
                    }
                    catch (Exception ex) { Console.WriteLine("Units catalog read failed: " + (ex.InnerException ?? ex).Message); catalogMatches = false; }
                }
                return ok == UnitsVariants.Length + PreviewVariants.Length && !duplicate && catalogMatches ? 0 : 1;
            }
            case "cost":
            {
                object registry = NewRegistry(api, out Type registryType);
                MethodInfo register = registryType.GetMethod("Register", BindingFlags.NonPublic | BindingFlags.Instance);
                MethodInfo markMethod = registryType.GetMethod("Mark", BindingFlags.NonPublic | BindingFlags.Instance);
                object[] rargs = { "ByzantineUnits", "byzantine:vanguard", 74, null, null };
                if (!(bool)register.Invoke(registry, rargs)) { Console.WriteLine("register failed: " + rargs[4]); return 1; }
                object definition = rargs[3];
                var mark = (MarkCall)Delegate.CreateDelegate(typeof(MarkCall), registry, markMethod, false);
                if (mark == null) { mark = (d, s, g) => { object[] m = { d, s, g, null }; return (bool)markMethod.Invoke(registry, m); }; }
                var sw = new Stopwatch();
                var marks = new List<string>();
                int done = 0;
                foreach (int size in new[] { 16, 256, 1024, 2048, 4096 })
                {
                    sw.Restart();
                    int start = done;
                    for (; done < size; done++) if (!mark(definition, done + 1, (uint)(done + 1001))) { Console.WriteLine("mark refused at " + done); return 1; }
                    double total = sw.Elapsed.TotalMilliseconds;
                    // 16 more marks at this size: the worst single native tick of a migration of this many units.
                    sw.Restart();
                    for (int k = 0; k < SharedIdentityPublisher.MarksPerTick; k++, done++) mark(definition, done + 1, (uint)(done + 1001));
                    double tick = sw.Elapsed.TotalMilliseconds;
                    marks.Add($"{size} marks: last batch {(total * 1000 / Math.Max(1, size - start)):0.0} us per mark; one tick of {SharedIdentityPublisher.MarksPerTick} at this size {tick:0.00} ms");
                }
                foreach (string line in marks) Console.WriteLine(line);
                return 0;
            }
        }
        return 2;
    }

    private delegate bool MarkCall(object definition, int slot, uint globalId);

    private sealed class RecordingContext : SynchronizationContext
    {
        private readonly List<(SendOrPostCallback, object)> queue = new List<(SendOrPostCallback, object)>();
        internal int Posted => queue.Count;
        public override void Post(SendOrPostCallback d, object state) => queue.Add((d, state));
        internal void RunPosted()
        {
            SynchronizationContext.SetSynchronizationContext(this);
            foreach (var (d, state) in queue.ToArray()) d(state);
            SynchronizationContext.SetSynchronizationContext(null);
        }
    }

    // APIShared's real registry with a fake native reader: every slot is an alive unit of carrier 74, GlobalId slot+1000.
    private static object NewRegistry(Assembly api, out Type registryType)
    {
        registryType = api.GetType("APIShared.Units.UnitIdentityRegistry", true);
        Type probe = api.GetType("APIShared.Units.UnitIdentityProbe", true);
        Type table = typeof(ProbeTable<>).MakeGenericType(probe);
        table.GetMethod("Fill").Invoke(null, new object[] { 20000 });
        Delegate reader = Delegate.CreateDelegate(typeof(Func<,>).MakeGenericType(typeof(int), probe), table.GetMethod("Read"));
        object world = new object();
        Func<object> currentWorld = () => world;
        Func<bool> canMutate = () => true;
        ConstructorInfo ctor = registryType.GetConstructors(BindingFlags.NonPublic | BindingFlags.Instance).Single();
        object[] cargs = ctor.GetParameters().Length == 5
            ? new object[] { reader, currentWorld, canMutate, 1, null } : new object[] { reader, currentWorld, canMutate, 1 };
        return ctor.Invoke(cargs);
    }

    public static class ProbeTable<T> where T : struct
    {
        private static T[] items;
        public static void Fill(int count)
        {
            items = new T[count + 1];
            for (int slot = 1; slot <= count; slot++)
            {
                object boxed = default(T);
                typeof(T).GetField("Alive", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(boxed, true);
                typeof(T).GetField("GlobalId", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(boxed, (uint)(slot + 1000));
                typeof(T).GetField("NativeType", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(boxed, 74);
                typeof(T).GetField("TransformType", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(boxed, 0);
                items[slot] = (T)boxed;
            }
        }
        public static T Read(int slot) => (uint)slot < (uint)items.Length ? items[slot] : default(T);
    }

    // ---- publisher behaviour with fakes --------------------------------------------------------------------------
    private sealed class World
    {
        internal readonly Dictionary<int, (string Variant, uint Global)> Tagged = new Dictionary<int, (string, uint)>();
        internal readonly List<(string, int, uint)> Marks = new List<(string, int, uint)>();
        internal readonly HashSet<int> RefuseSlots = new HashSet<int>();
        internal readonly object Lock = new object();
        internal bool Multiplayer, Ready = true, LockHeldAtMark = true;
        internal readonly List<string> Log = new List<string>();
        internal SharedIdentityPublisher Make() => new SharedIdentityPublisher("Test", Lock,
            (int id, out string v, out uint g) =>
            {
                if (!System.Threading.Monitor.IsEntered(Lock)) LockHeldAtMark = false;
                if (Tagged.TryGetValue(id, out var t)) { v = t.Variant; g = t.Global; return true; }
                v = null; g = 0; return false;
            },
            () => 3000, () => Multiplayer, () => Ready,
            (v, id, g) => { if (!System.Threading.Monitor.IsEntered(Lock)) LockHeldAtMark = false; Marks.Add((v, id, g)); return !RefuseSlots.Contains(id); },
            Log.Add);
    }

    private static void PublisherChecks()
    {
        var w = new World();
        var p = w.Make();
        p.Tick();
        Check(w.Marks.Count == 0 && w.Log.Count == 0, "idle tick does nothing");
        lock (w.Lock) p.MarkNew("byzantine:vanguard", 12, 345);
        Check(w.Marks.Count == 1 && w.Marks[0] == ("byzantine:vanguard", 12, 345u), "a new tag is marked once with its slot and global");
        w.Multiplayer = true; lock (w.Lock) p.MarkNew("byzantine:vanguard", 13, 346); w.Multiplayer = false;
        Check(w.Marks.Count == 1, "real multiplayer: a new tag is not marked");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 40; id++) w.Tagged[id * 7] = (id % 2 == 0 ? "byzantine:hoplite" : "byzantine:border_rider", (uint)(id + 5000));
        w.Ready = false;
        p.RequestMigration(); p.Tick();
        Check(w.Marks.Count == 0 && p.Requested && !p.Active, "migration waits while APIShared's world is not ready");
        w.Ready = true; p.Tick();
        Check(p.Queued == 40 && w.Marks.Count == SharedIdentityPublisher.MarksPerTick, "ready: all 40 restored tags queued, first 16 marked in the same tick");
        p.Tick(); p.Tick();
        Check(w.Marks.Count == 40 && !p.Active && p.Accepted == 40 && p.RefusedCount == 0, "40 marked over three ticks (16 + 16 + 8)");
        Check(w.Marks.All(m => w.Tagged[m.Item2].Global == m.Item3 && w.Tagged[m.Item2].Variant == m.Item1), "every mark carries the tag's own variant and global");
        Check(w.LockHeldAtMark, "candidate reads and marks run with the engine lock held");
        int logs = w.Log.Count; p.Tick();
        Check(w.Marks.Count == 40 && w.Log.Count == logs, "finished migration: later ticks are idle");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 20; id++) w.Tagged[id] = ("byzantine:vanguard", (uint)(id + 100));
        w.RefuseSlots.Add(3); w.RefuseSlots.Add(4);
        p.RequestMigration(); p.Tick(); p.Tick();
        Check(p.Accepted == 18 && p.RefusedCount == 2, "refused marks are counted and the rest continue");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 50; id++) w.Tagged[id] = ("byzantine:vanguard", (uint)id);
        p.RequestMigration(); p.Tick();
        p.CancelMigration(); p.Tick();
        Check(w.Marks.Count == 16 && !p.Active, "unload mid-migration stops the remaining marks");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 50; id++) w.Tagged[id] = ("byzantine:vanguard", (uint)id);
        p.RequestMigration(); p.Tick();
        w.Tagged.Clear(); for (int id = 101; id <= 105; id++) w.Tagged[id] = ("byzantine:sentinel", (uint)id);
        p.RequestMigration(); p.Tick();
        Check(w.Marks.Count == 21 && w.Marks.Skip(16).All(m => m.Item1 == "byzantine:sentinel") && !p.Active, "a new load restarts the queue from the new world only");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 50; id++) w.Tagged[id] = ("byzantine:vanguard", (uint)id);
        p.RequestMigration(); p.Tick();
        w.Multiplayer = true; p.Tick(); p.Tick();
        Check(w.Marks.Count == 16 && !p.Active && w.Log.Count(l => l.Contains("real multiplayer")) == 1, "multiplayer during migration: stops, noted once");

        w = new World(); p = w.Make();
        for (int id = 1; id <= 30; id++) w.Tagged[id] = ("byzantine:vanguard", (uint)id);
        p.RequestMigration(); p.Tick();
        w.Tagged.Remove(20); w.Tagged.Remove(21);
        p.Tick();
        Check(p.Accepted == 28 && p.RefusedCount == 2, "a unit that lost its tag (died) between queueing and marking is skipped");

        // Time budget: a slow mark (0.3 ms, about APIShared's cost near 800 existing marks) runs at most 2 per tick.
        w = new World(); p = new SharedIdentityPublisher("Slow", w.Lock,
            (int id, out string v, out uint g) => { v = "byzantine:vanguard"; g = (uint)id; return id <= 10; },
            () => 3000, () => false, () => true,
            (v, id, g) => { var t = Stopwatch.StartNew(); while (t.Elapsed.TotalMilliseconds < 0.3) { } w.Marks.Add((v, id, g)); return true; }, w.Log.Add);
        p.RequestMigration(); p.Tick();
        int first = w.Marks.Count;
        while (p.Active) p.Tick();
        Check(first >= 1 && first <= 2 && w.Marks.Count == 10, $"0.5 ms budget: {first} slow marks in the first tick, all 10 eventually");
    }

    private static void IdleTickCost()
    {
        var w = new World();
        var p = w.Make();
        const int n = 10_000_000;
        for (int i = 0; i < 100000; i++) p.Tick();
        var sw = Stopwatch.StartNew();
        for (int i = 0; i < n; i++) p.Tick();
        double ns = sw.Elapsed.TotalMilliseconds * 1e6 / n;
        Console.WriteLine($"  idle publisher tick: {ns:0.00} ns (no request, no queue)");
        Check(ns < 20, "idle tick under 20 ns");
        MethodInfo stand = typeof(Program).GetMethod(nameof(StandInMark), BindingFlags.NonPublic | BindingFlags.Static);
        object[] args = { 5, 77u, null };
        for (int i = 0; i < 10000; i++) stand.Invoke(null, args);
        sw.Restart();
        for (int i = 0; i < 200000; i++) stand.Invoke(null, new object[] { 5, 77u, null });
        Console.WriteLine($"  reflection call shape of one TryMark (MethodInfo.Invoke, 3 arguments, out string): {sw.Elapsed.TotalMilliseconds * 1e6 / 200000:0} ns");
    }

    private static bool StandInMark(int unitId, uint globalId, out string reason) { reason = null; return unitId > 0 && globalId > 0; }
}
