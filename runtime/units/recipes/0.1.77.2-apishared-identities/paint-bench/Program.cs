// PaintBench --api <APIShared.dll> --game <game folder> [--runs 3]
// FW-26 adoption check for ByzantineUnits (UnitSprites) and ByzantinePreview (SpriteSwap) on SetBodySprite:
// today's private MonoMod hooks against registrations on APIShared's real BodySprite broker, bound through its
// own production site code to static stand-ins (as APIShared's PaintPerformanceTests do). Both consumers must
// see every file (they record each native paint of a renderer they track, so a reused renderer never replays a
// stale request), so the registrations use files: null. The consumer bodies are the always-run prefixes of the
// two hooks; Unity's overloaded renderer == null is replaced by a reference check (identical on both sides).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Serialization;
using APIShared.Presentation;
using MonoMod.RuntimeDetour;
using UnityEngine;

internal static class Program
{
    private const int Calls = 200000, Rounds = 11, Warmup = 20000;
    private static int sink;
    private delegate void BodyCall(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int transparency);

    // ---- Consumer state, shaped like the real fields --------------------------------------------------------
    private sealed class RefComparer : IEqualityComparer<SpriteRenderer>
    {
        internal static readonly RefComparer Instance = new RefComparer();
        public bool Equals(SpriteRenderer a, SpriteRenderer b) => ReferenceEquals(a, b);
        public int GetHashCode(SpriteRenderer value) => RuntimeHelpers.GetHashCode(value);
    }
    private sealed class UnitsBinding { internal int File, Image, Colour, ChopFeet, Transparency; internal bool Alternate, HasFrame, Drawn, CheerDrawn, StockCheerDrawn; internal object DrawnVariant; }
    private sealed class PreviewBinding { internal int File, Image, Colour, ChopFeet, Transparency; internal bool Alternate, HasFrame, PreviewingCelebrate, PreviewingRest, PreviewingDig, PreviewingLadder, PreviewingLord, PreviewingBorder, PreviewingAlert, AlertStarted, PreviewingRun, PlaybackActive; }
    private static readonly bool[] unitsCovered = new bool[1024];
    private static readonly object[] previewArt = new object[1024];
    private static readonly Dictionary<SpriteRenderer, UnitsBinding> unitsBindings = new Dictionary<SpriteRenderer, UnitsBinding>(RefComparer.Instance);
    private static readonly Dictionary<SpriteRenderer, PreviewBinding> previewBindings = new Dictionary<SpriteRenderer, PreviewBinding>(RefComparer.Instance);
    private static readonly Dictionary<SpriteRenderer, object> borderGhosts = new Dictionary<SpriteRenderer, object>(RefComparer.Instance);
    private static SpriteRenderer unitsGhost, previewGhost;
    private static bool cheerActive;
    private static int hits;

    // UnitSprites.SetBodySpriteHook after original(...), up to its covered-file early return.
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private static void UnitsWork(SpriteRenderer renderer, int file, int image, int colour, bool alt, int chop, int transparency)
    {
        if (!ReferenceEquals(renderer, null) && unitsBindings.TryGetValue(renderer, out UnitsBinding binding))
        {
            binding.File = file; binding.Image = image; binding.Colour = colour; binding.Alternate = alt; binding.ChopFeet = chop;
            binding.Transparency = transparency; binding.HasFrame = true;
            binding.Drawn = false; binding.DrawnVariant = null; binding.CheerDrawn = false; binding.StockCheerDrawn = false;
        }
        if (ReferenceEquals(unitsGhost, renderer)) sink++;
        if ((uint)file >= (uint)unitsCovered.Length || ReferenceEquals(renderer, null) || (!unitsCovered[file] && !cheerActive)) return;
        hits++;
    }

    // SpriteSwap.SetBodySpriteHook after original(...), up to its art == null early return.
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    private static void PreviewWork(SpriteRenderer renderer, int file, int image, int colour, bool alt, int chop, int transparency)
    {
        bool privateLord = IsLordGM(file) && cheerActive;
        object art = privateLord ? null : (uint)file < (uint)previewArt.Length ? previewArt[file] : null;
        if (!ReferenceEquals(renderer, null) && previewBindings.TryGetValue(renderer, out PreviewBinding previous))
        {
            previous.File = file; previous.Image = image; previous.Colour = colour; previous.Alternate = alt; previous.ChopFeet = chop;
            previous.Transparency = transparency; previous.HasFrame = true;
            previous.PreviewingCelebrate = false; previous.PreviewingRest = false; previous.PreviewingDig = false;
            previous.PreviewingLadder = false; previous.PreviewingLord = false; previous.PreviewingBorder = false;
            if (file != 40) { previous.PreviewingAlert = false; previous.AlertStarted = false; }
        }
        if (!ReferenceEquals(renderer, null) && previewBindings.TryGetValue(renderer, out PreviewBinding run)) { run.PreviewingRun = false; run.PlaybackActive = false; }
        if (ReferenceEquals(previewGhost, renderer)) sink++;
        if (!ReferenceEquals(renderer, null)) borderGhosts.Remove(renderer);
        if (art == null || ReferenceEquals(renderer, null)) return;
        hits++;
    }
    private static bool IsLordGM(int gm) { switch (gm) { case 100: case 205: case 226: case 227: case 228: case 230: case 231: case 232: return true; default: return false; } }

    // ---- Stand-ins: same parameters, same trivial body ------------------------------------------------------
    [MethodImpl(MethodImplOptions.NoInlining)] private static void Plain(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int t) => sink += file;
    [MethodImpl(MethodImplOptions.NoInlining)] private static void UnitsHookOnly(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int t) => sink += file;
    [MethodImpl(MethodImplOptions.NoInlining)] private static void UnitsBroker(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int t) => sink += file;
    [MethodImpl(MethodImplOptions.NoInlining)] private static void BothHooks(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int t) => sink += file;
    [MethodImpl(MethodImplOptions.NoInlining)] private static void BothBroker(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int t) => sink += file;

    // Hook shapes as in UnitSprites/SpriteSwap: static hook method, static trampoline field.
    private static BodyCall unitsOnlyOriginal, bothUnitsOriginal, bothPreviewOriginal;
    private static void UnitsOnlyHook(SpriteRenderer r, int f, int i, int c, bool a, int ch, int t) { unitsOnlyOriginal(r, f, i, c, a, ch, t); UnitsWork(r, f, i, c, a, ch, t); }
    private static void BothUnitsHook(SpriteRenderer r, int f, int i, int c, bool a, int ch, int t) { bothUnitsOriginal(r, f, i, c, a, ch, t); UnitsWork(r, f, i, c, a, ch, t); }
    private static void BothPreviewHook(SpriteRenderer r, int f, int i, int c, bool a, int ch, int t) { bothPreviewOriginal(r, f, i, c, a, ch, t); PreviewWork(r, f, i, c, a, ch, t); }
    private static void UnitsRegistration(ref BodySpritePaint p) => UnitsWork(p.Renderer, p.File, p.Image, p.Colour, p.AlternateFrame, p.ChopFeet, p.Transparency);
    private static void PreviewRegistration(ref BodySpritePaint p) => PreviewWork(p.Renderer, p.File, p.Image, p.Colour, p.AlternateFrame, p.ChopFeet, p.Transparency);

    private struct UnitsSlot { }
    private struct BothSlot { }
    private static readonly List<object> roots = new List<object>();

    private enum Variant { Plain, UnitsHook, UnitsBroker, BothHooks, BothBroker }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run(Variant v, SpriteRenderer r, int file, int count)
    {
        switch (v)
        {
            case Variant.Plain: for (int i = 0; i < count; i++) Plain(r, file, 1, 0, false, 0, 0); break;
            case Variant.UnitsHook: for (int i = 0; i < count; i++) UnitsHookOnly(r, file, 1, 0, false, 0, 0); break;
            case Variant.UnitsBroker: for (int i = 0; i < count; i++) UnitsBroker(r, file, 1, 0, false, 0, 0); break;
            case Variant.BothHooks: for (int i = 0; i < count; i++) BothHooks(r, file, 1, 0, false, 0, 0); break;
            case Variant.BothBroker: for (int i = 0; i < count; i++) BothBroker(r, file, 1, 0, false, 0, 0); break;
        }
    }

    private static int Main(string[] args)
    {
        var a = new Dictionary<string, string>();
        for (int i = 0; i + 1 < args.Length; i += 2) a[args[i]] = args[i + 1];
        string apiPath = Path.GetFullPath(a["--api"]), game = a["--game"];
        int runs = a.ContainsKey("--runs") ? int.Parse(a["--runs"]) : 3;
        string[] dirs = { Path.GetDirectoryName(apiPath), Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"),
            Path.Combine(game, "BepInEx", "core"), Path.Combine(game, "BepInEx", "plugins", "000shcdese") };
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name;
            if (name == "APIShared") return Assembly.LoadFrom(apiPath);
            foreach (string d in dirs) { string p = Path.Combine(d, name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        return Bench(runs);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static int Bench(int runs, int args0 = 0)
    {
        Assembly api = typeof(PaintEvents).Assembly;
        Console.WriteLine($"APIShared {api.GetName().Version} ({api.Location}); runtime {Environment.Version}, x64 {Environment.Is64BitProcess}");
        // Real consumer shape: Units covers six carrier files, Preview its Hoplite/Border Rider files; 256 tracked renderers each.
        foreach (int f in new[] { 23, 25, 28, 30, 36, 38 }) unitsCovered[f] = true;
        previewArt[40] = new object(); previewArt[29] = new object();
        SpriteRenderer bound = Fake(), loose = Fake();
        unitsGhost = Fake(); previewGhost = Fake(); cheerActive = args0 > 99; // live values: a ghost exists elsewhere, no cheer
        for (int i = 0; i < 256; i++) { unitsBindings[Fake()] = new UnitsBinding(); previewBindings[Fake()] = new PreviewBinding(); }
        unitsBindings[bound] = new UnitsBinding(); previewBindings[bound] = new PreviewBinding();

        Install(nameof(UnitsHookOnly), UnitsOnlyHook, t => unitsOnlyOriginal = t);
        Install(nameof(BothHooks), BothUnitsHook, t => bothUnitsOriginal = t);
        Install(nameof(BothHooks), BothPreviewHook, t => bothPreviewOriginal = t);
        object unitsRegistry = BindSite(typeof(UnitsSlot), nameof(UnitsBroker));
        Register(unitsRegistry, "ByzantineUnits", "unit-art", UnitsRegistration, -100);
        object bothRegistry = BindSite(typeof(BothSlot), nameof(BothBroker));
        Register(bothRegistry, "ByzantineUnits", "unit-art", UnitsRegistration, -100);
        Register(bothRegistry, "ByzantinePreview", "preview-art", PreviewRegistration, -100);

        // Sanity: the same consumer work runs on both sides (renderer records reach the bindings).
        unitsBindings[bound].File = -1; previewBindings[bound].File = -1;
        BothBroker(bound, 17, 3, 0, false, 0, 0);
        if (unitsBindings[bound].File != 17 || previewBindings[bound].File != 17) { Console.WriteLine("FAIL broker did not deliver"); return 1; }
        unitsBindings[bound].File = -1; previewBindings[bound].File = -1;
        BothHooks(bound, 17, 3, 0, false, 0, 0);
        if (unitsBindings[bound].File != 17 || previewBindings[bound].File != 17) { Console.WriteLine("FAIL hooks did not run"); return 1; }

        var variants = (Variant[])Enum.GetValues(typeof(Variant));
        foreach (var scenario in new[] { ("untracked renderer, uncovered file 17", loose, 17), ("tracked renderer, uncovered file 17", bound, 17) })
        {
            Console.WriteLine("== " + scenario.Item1);
            var perRun = variants.ToDictionary(v => v, v => new List<double>());
            for (int run = 0; run < runs; run++)
            {
                foreach (Variant v in variants) Run(v, scenario.Item2, scenario.Item3, Warmup);
                var samples = variants.ToDictionary(v => v, v => new List<double>());
                for (int round = 0; round < Rounds; round++)
                    for (int k = 0; k < variants.Length; k++)
                    {
                        Variant v = variants[(k + round) % variants.Length];
                        long start = Stopwatch.GetTimestamp();
                        Run(v, scenario.Item2, scenario.Item3, Calls);
                        samples[v].Add((Stopwatch.GetTimestamp() - start) * 1e9 / Stopwatch.Frequency / Calls);
                    }
                foreach (Variant v in variants) perRun[v].Add(Median(samples[v]));
            }
            long before = GC.GetAllocatedBytesForCurrentThread();
            Run(Variant.BothBroker, scenario.Item2, scenario.Item3, Calls);
            long allocated = GC.GetAllocatedBytesForCurrentThread() - before;
            foreach (Variant v in variants)
                Console.WriteLine($"  {v,-12} {string.Join(" / ", perRun[v].Select(x => x.ToString("0.0")))} ns per paint (median of {Rounds} rounds x {Calls}, per run)");
            Console.WriteLine($"  BothBroker allocated {allocated} B over {Calls} paints");
        }
        Console.WriteLine($"broker status {PaintEvents.GetStatus(PaintSite.BodySprite)} (game site; the stand-ins are separate slots); hits {hits}, sink {sink}");
        return 0;
    }

    private static double Median(List<double> values) { var s = values.OrderBy(x => x).ToList(); return s[s.Count / 2]; }

    private static SpriteRenderer Fake() => (SpriteRenderer)FormatterServices.GetUninitializedObject(typeof(SpriteRenderer));

    private static MethodInfo Target(string name) => typeof(Program).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static);

    private static void Install(string target, BodyCall hook, Action<BodyCall> publish)
    {
        var h = new Hook(Target(target), hook);
        publish(h.GenerateTrampoline<BodyCall>());
        roots.Add(h);
    }

    // APIShared's own test seam (internal): BodySpriteSite<TSlot>.Bind(PaintBinding.StandIn(...), null), then its Registry.
    private static object BindSite(Type slot, string target)
    {
        Assembly api = typeof(PaintEvents).Assembly;
        const BindingFlags any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
        Type site = api.GetType("APIShared.Presentation.BodySpriteSite`1", true).MakeGenericType(slot);
        Type bindingType = api.GetType("APIShared.Presentation.PaintBinding", true);
        Type calls = api.GetType("APIShared.Presentation.PaintCalls", true);
        var signature = (Type[])calls.GetField("BodySignature", any).GetValue(null);
        Func<MethodInfo> resolve = () => Target(target);
        object binding = bindingType.GetMethod("StandIn", any).Invoke(null, new object[] { resolve, typeof(void), signature });
        site.GetMethod("Bind", any).Invoke(null, new object[] { binding, null });
        return site.GetField("Registry", any).GetValue(null);
    }

    private static void Register(object registry, string owner, string id, PaintHandler<BodySpritePaint> handler, int order)
    {
        MethodInfo tryRegister = registry.GetType().GetMethod("TryRegister", BindingFlags.NonPublic | BindingFlags.Instance);
        object[] args = { owner, id, handler, order, null, false, null };
        if (!(bool)tryRegister.Invoke(registry, args)) throw new InvalidOperationException("registration refused: " + args[6]);
    }
}
