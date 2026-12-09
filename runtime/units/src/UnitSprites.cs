using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Threading;
using UnityEngine;
using GameGM = Enums.GM;
using ByzantineHorse;
using ByzantineStartupArt;
using ByzantineTeamHeraldry;

namespace ByzantineUnits
{
    /// <summary>
    /// After the game's own SpriteMapping.SetBodySprite, draw our frame for the same slot, but only
    /// on a renderer bound to a live unit whose exact global ID we tagged. The stock call (and any
    /// other mod's hook in the chain) runs first, so colour, transparency and sort order stay native;
    /// if the sprite on the renderer is then not the stock one, another mod changed it and we leave
    /// it alone. A slot our atlas lacks keeps the native frame. Adapted from ByzantinePreview's
    /// committed SpriteSwap.
    /// </summary>
    internal static class UnitSprites
    {
        private delegate void SetBodySpriteDelegate(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency);

        private const int MissingSlotLogLimit = 40;
        private static readonly MissingSlotLogBudget missingSlotLog =
            new MissingSlotLogBudget(UnitCatalog.Variants.Length, MissingSlotLogLimit);

        // Static roots: the hook and its art live for the whole process.
        private static readonly VariantArt[] artByVariant = new VariantArt[UnitCatalog.Variants.Length];
        private static VariantArt[] cataphractCoats;
        private static VariantArt[] cataphractGoldCoats;
        private static VariantArt[] vanguardShields;
        private static IReadOnlyDictionary<int, VariantArt[]> varangianAppearances;
        // PERF-02 (0.1.77.1): page numbers each variant draws first once armed or placed, read and verified in the
        // background ahead of that first draw (first-use pages in S1 run-20261127-130606). A page not listed is still
        // realized on first use exactly as before; listing one only moves its read and SHA-256 earlier and off this thread.
        private static readonly Dictionary<string, int[]> firstUsePages = new Dictionary<string, int[]>(StringComparer.Ordinal)
        {
            // 0.1.77.10: page 1 (alert idle) too. A placed Vanguard reaches it while already drawn, and its synchronous read
            // was four of the five Unity-thread page reads of cold S1 run-20261203-155841 and both reads of read-delay #38.
            ["byzantine:vanguard"] = new[] { 0, 1 },
            ["byzantine:sentinel"] = new[] { 2, 21, 20 },
            ["byzantine:fire_siphoner"] = new[] { 1, 0 },
            ["byzantine:cataphract"] = new[] { 0, 2, 1 },
            ["byzantine:icon_bearer"] = new[] { 0 },
            ["byzantine:varangian"] = new[] { 0 },
        };
        // Loader directory of each bank, filled once in Install (Unity thread) and only read afterwards.
        private static readonly Dictionary<VariantArt, string> artContexts = new Dictionary<VariantArt, string>();
        private static int prefetchFaults;

        private static void IndexContexts(IEnumerable<VariantArt> banks)
        {
            if (banks == null) return;
            foreach (VariantArt bank in banks)
            {
                if (bank == null || artContexts.ContainsKey(bank)) continue;
                FrameArt first = Array.Find(bank.Normal, f => f != null) ?? Array.Find(bank.Alternate, f => f != null);
                string context = first == null ? null : DeferredArt.ContextOf(first);
                if (context != null) artContexts.Add(bank, context);
            }
        }

        private static void Prefetch(VariantArt bank)
        {
            if (bank != null && firstUsePages.TryGetValue(bank.Variant.Key, out int[] numbers) &&
                artContexts.TryGetValue(bank, out string context))
                DeferredArt.Prefetch(context, numbers);
        }

        private static void PrefetchFault(Exception error)
        {
            if (Interlocked.Increment(ref prefetchFaults) <= 3)
                log?.LogWarning("Art prefetch skipped; pages still load on first use: " + error.Message);
        }

        /// <summary>Unity thread, after an editor button armed a variant: the base bank its ghost and a default
        /// appearance draw.</summary>
        /// <summary>
        /// PERF-02d, Unity thread: the Byzantine editor tab just opened. Queue every variant's editor ghost page (the frame
        /// the cursor and the placement preview draw first) for realization over the next frames, in catalog order.
        /// </summary>
        internal static void PrepareEditorGhosts()
        {
            try
            {
                int queued = 0;
                foreach (UnitVariant variant in UnitCatalog.Variants)
                {
                    VariantArt art = ArtFor(variant, new CataphractAppearance(HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel));
                    if (art == null) continue;
                    int slot = EditorGhostFrame.IdleSlot(variant, art.HasFrameAt);
                    if (slot < 0 || slot >= art.Normal.Length || art.Normal[slot] == null) continue;
                    if (DeferredArt.PrefetchFrame(art.Normal[slot])) queued++;
                }
                if (queued > 0 && loggedOnce.Add("editor-ghosts-queued"))
                {
                    DeferredArt.WarmStatistics(out long warmed, out long warmedBytes, out long warmFailures, out double warmMs);
                    log?.LogInfo($"Byzantine units: {queued} editor ghost pages queued for realization when the Byzantine tab opened (one upload per frame); " +
                        $"background file warm so far: {warmed} files, {warmedBytes >> 20} MiB, {warmFailures} failures, {warmMs:0} ms.");
                }
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        /// <summary>
        /// Units 0.1.77.8, Unity thread: map-editor mode just opened. Every variant's editor ghost page files are read once on
        /// a low-priority background thread (DeferredArt.WarmFrameFiles), so the Byzantine tab, opened later, finds them in
        /// the file cache. Nothing is realized here; PrepareEditorGhosts still queues the pages when the tab opens.
        /// </summary>
        internal static void WarmEditorGhostFiles()
        {
            try
            {
                int pages = 0;
                foreach (UnitVariant variant in UnitCatalog.Variants)
                {
                    VariantArt art = ArtFor(variant, new CataphractAppearance(HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel));
                    if (art == null) continue;
                    int slot = EditorGhostFrame.IdleSlot(variant, art.HasFrameAt);
                    if (slot < 0 || slot >= art.Normal.Length || art.Normal[slot] == null) continue;
                    if (DeferredArt.WarmFrameFiles(art.Normal[slot])) pages++;
                }
                if (pages > 0 && loggedOnce.Add("editor-ghost-warm"))
                    log?.LogInfo($"Byzantine units: {pages} editor ghost pages queued for a background file read when map-editor mode opened.");
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        internal static void PrefetchArmed(UnitVariant variant)
        {
            try { if (variant != null) Prefetch(artByVariant[variant.Index]); }
            catch (Exception error) { PrefetchFault(error); }
        }

        /// <summary>Any thread, right after a unit is tagged: the bank it will draw, and for a Vanguard also the bank its
        /// owner's bags deal next (-1 when not yet shuffled). Only queues background reads.</summary>
        internal static void PrefetchTagged(UnitVariant variant, int global, int nextVanguardBank)
        {
            try
            {
                if (variant == null || placement == null) return;
                CataphractAppearance appearance = variant.Key == "byzantine:cataphract"
                    ? placement.CataphractAppearanceFor(global)
                    : new CataphractAppearance(HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel);
                VariantArt bank = ArtFor(variant, appearance);
                if (variant.Key == "byzantine:vanguard") bank = VanguardArt(bank, global);
                if (variant.Key == "byzantine:varangian") bank = VarangianArt(bank, variant, global);
                Prefetch(bank);
                if (variant.Key == "byzantine:vanguard" && vanguardShields != null &&
                    nextVanguardBank >= 0 && nextVanguardBank < vanguardShields.Length)
                    Prefetch(vanguardShields[nextVanguardBank]);
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        private static VariantArt VanguardArt(VariantArt fallback, int global) => vanguardShields == null || global <= 0 ? fallback : vanguardShields[placement.VanguardShieldFor(global)];

        private static VariantArt VarangianArt(VariantArt fallback, UnitVariant variant, int global) =>
            global > 0 && varangianAppearances != null && varangianAppearances.TryGetValue(variant.Index, out VariantArt[] banks)
                ? banks[VarangianAppearance.BankFor(global)] : fallback;
        private static readonly bool[] coveredFile = new bool[1024];
        private static readonly SpriteLogState spriteLogs =
            new SpriteLogState(UnitCatalog.Variants.Length, coveredFile.Length);
        private static readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private static readonly Dictionary<SpriteRenderer, Binding> bindings =
            new Dictionary<SpriteRenderer, Binding>(RendererReferenceComparer.Instance);
        private static readonly List<SpriteRenderer> staleBindings = new List<SpriteRenderer>();
        private static readonly List<RefreshRequest> pendingRefresh = new List<RefreshRequest>();
        private static readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private static readonly FieldInfo cursorField = typeof(GameMap).GetField("mouseCursorGO", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo secondCursorField = typeof(GameMap).GetField("mouseCursorGO2", BindingFlags.Instance | BindingFlags.NonPublic);
        private static ManualLogSource log;
        private static UnitPlacement placement;
        private static Hook hook;
        private static SetBodySpriteDelegate original;
        private static int lastRefreshRevision = -1, cursorCacheFrame = -1;
        private static SpriteRenderer cursorRenderer, secondCursorRenderer;
        private static SpriteRenderer ghostRenderer;
        private static Sprite ghostNativeSprite;
        private static Material ghostNativeMaterial;
        private static bool cheerActive;
        private static float cheerStarted;
        private static int lastCheerStep = -1;
        private static long simulationTick;
        private static Action<int> simulationTickHandler;

        internal static void StartCheer()
        {
            if (placement == null) return;
            cheerStarted = Time.realtimeSinceStartup;
            lastCheerStep = -1;
            cheerActive = true;
            log?.LogInfo("Developer Cheer preview started for idle Archers, Spearmen, Macemen, Swordsmen and Knights, stock and Byzantine, plus tagged Fire Siphoners and Vanguards.");
        }

        internal static void StopCheer()
        {
            if (!cheerActive && lastCheerStep < 0) return;
            cheerActive = false;
            lastCheerStep = -1;
            RefreshCheer(force: true);
        }

        /// <summary>True when this variant's art is installed in the hook.</summary>
        internal static bool Covers(UnitVariant variant) => artByVariant[variant.Index] != null;

        // Unity thread only. Return the final displayed pose, including low/high remaps;
        // an editor cursor, dead unit or renderer reused for another identity never qualifies.
        internal static bool TryGetFireVisual(int unitId, int global, out SpriteRenderer renderer,
            out int artSlot, out bool alternate)
        {
            renderer = null; artSlot = -1; alternate = false;
            if (placement == null || !placement.IsLiveFireSiphoner(unitId, global, out _)) return false;
            foreach (var pair in bindings)
            {
                Binding b = pair.Value;
                if (b.UnitId != unitId || pair.Key == null || !b.Drawn || b.CheerDrawn ||
                    b.Chimp == null || b.FireAnimation.Global != global ||
                    b.DrawnVariant?.Key != "byzantine:fire_siphoner" || IsEditorCursor(pair.Key)) continue;
                renderer = pair.Key; artSlot = b.DrawnArtSlot;
                VariantArt art = artByVariant[b.DrawnVariant.Index];
                alternate = b.Alternate && art.Alternate[artSlot] != null;
                return true;
            }
            return false;
        }

        internal static long SimulationTick => Interlocked.Read(ref simulationTick);

        private static VariantArt ArtFor(UnitVariant variant, CataphractAppearance appearance) =>
            variant.Key == "byzantine:cataphract" &&
            appearance.Lamellar == CataphractLamellar.Gold && cataphractGoldCoats != null
                ? cataphractGoldCoats[(int)appearance.Coat] :
            variant.Key == "byzantine:cataphract" && cataphractCoats != null
                ? cataphractCoats[(int)appearance.Coat] : artByVariant[variant.Index];

        internal static void Install(ManualLogSource logSource, IEnumerable<VariantArt> art, UnitPlacement route,
            VariantArt[] horseCoats = null, VariantArt[] goldCoats = null, VariantArt[] shieldPatterns = null,
            IReadOnlyDictionary<int, VariantArt[]> varangianBanks = null)
        {
            if (hook != null) throw new InvalidOperationException("The sprite hook is already installed.");
            log = logSource;
            placement = route ?? throw new ArgumentNullException(nameof(route));
            if (horseCoats != null && (horseCoats.Length != 4 ||
                Array.Exists(horseCoats, a => a == null || a.Variant.Key != "byzantine:cataphract")))
                throw new ArgumentException("Cataphract horse-coat atlases must contain all four exact variants.", nameof(horseCoats));
            if (goldCoats != null && (goldCoats.Length != 4 ||
                Array.Exists(goldCoats, a => a == null || a.Variant.Key != "byzantine:cataphract")))
                throw new ArgumentException("Cataphract gold atlases must contain all four exact variants.", nameof(goldCoats));
            cataphractCoats = horseCoats;
            cataphractGoldCoats = goldCoats;
            if (shieldPatterns != null && (shieldPatterns.Length != 18 || Array.Exists(shieldPatterns, a => a == null || a.Variant.Key != "byzantine:vanguard")))
                throw new ArgumentException("Vanguard requires nine exact paints on both approved shield shapes.", nameof(shieldPatterns));
            vanguardShields = shieldPatterns;
            varangianAppearances = varangianBanks;
            try
            {
                foreach (VariantArt entry in art)
                {
                    int gm = entry.Variant.File.Gm;
                    if (gm < 0 || gm >= coveredFile.Length)
                        throw new ArgumentOutOfRangeException(nameof(art), $"GM {gm} is outside the hook's table.");
                    artByVariant[entry.Variant.Index] = entry;
                    coveredFile[gm] = true;
                    if (entry.Variant.Key == "byzantine:fire_siphoner")
                        log.LogInfo(entry.HasFrameAt(FireSiphonerAnimation.ReadyFirst) &&
                            entry.HasFrameAt(FireSiphonerAnimation.MaxSlot)
                            ? "Fire Siphoner private animation banks present: directional alert/rest/inspection, reserve run, second bash, cheer and low/high aim. Flames are separate."
                            : "Fire Siphoner uses the native replacement fallback; private animation banks are not installed.");
                    if (entry.IdleClipLengths != null)
                        log.LogInfo(RelaxedIdle.Describe(entry.Variant.DisplayName, entry.Variant.IdleClips,
                            entry.IdleClipLengths, entry.HasFrameAt));
                }
                IndexContexts(artByVariant);
                IndexContexts(cataphractCoats);
                IndexContexts(cataphractGoldCoats);
                IndexContexts(vanguardShields);
                if (varangianAppearances != null)
                    foreach (VariantArt[] banks in varangianAppearances.Values) IndexContexts(banks);
                MethodInfo method = typeof(SpriteMapping).GetMethod(nameof(SpriteMapping.SetBodySprite),
                    BindingFlags.Public | BindingFlags.Static, null,
                    new[] { typeof(SpriteRenderer), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(int), typeof(int) }, null)
                    ?? throw new MissingMethodException(nameof(SpriteMapping), nameof(SpriteMapping.SetBodySprite));
                hook = new Hook(method, (SetBodySpriteDelegate)SetBodySpriteHook);
                original = hook.GenerateTrampoline<SetBodySpriteDelegate>();
                subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualSpawn.Observable.Subscribe(args =>
                {
                    if (args != null && args.UnitId > 0 && args.SpriteRenderer != null)
                        bindings[args.SpriteRenderer] = new Binding { UnitId = args.UnitId };
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualInterpolate.Observable.Subscribe(args =>
                {
                    try
                    {
                        Chimp chimp = args?.Chimp;
                        if (chimp == null || chimp.objectID <= 0 || chimp.sprRenderer == null) return;
                        if (!bindings.TryGetValue(chimp.sprRenderer, out Binding binding) || binding.UnitId != chimp.objectID)
                            bindings[chimp.sprRenderer] = binding = new Binding { UnitId = chimp.objectID };
                        binding.Chimp = chimp;
                        if (!binding.HasFrame)
                        {
                            // A renderer bound after its first native paint: paint it once through the hook.
                            if ((uint)chimp.file1 >= (uint)coveredFile.Length ||
                                (!coveredFile[chimp.file1] &&
                                 !(cheerActive && EditorCheerSequence.HasVictoryArt(chimp.file1)))) return;
                            SpriteMapping.SetBodySprite(chimp.sprRenderer, chimp.file1, chimp.image1, chimp.colour1,
                                chimp.altFrame1Set, chimp.chopFeet, chimp.transparency);
                            return;
                        }
                        // A celebrate remap or an idle clip follows the live AI state, but the game does not
                        // repaint while the image number stays the same, so repaint when the decision changes.
                        if (binding.Drawn && (SlotRemap.MayRemap(binding.File, binding.Image - 1) || binding.Idle.IsPlaying ||
                            (binding.DrawnVariant != null && binding.DrawnVariant.Key == "byzantine:sentinel")) &&
                            RemapChanged(binding))
                            SpriteMapping.SetBodySprite(chimp.sprRenderer, binding.File, binding.Image, binding.Colour,
                                binding.Alternate, binding.ChopFeet, binding.Transparency);
                    }
                    catch (Exception ex) { LogFailure("visual interpolation", ex); }
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(args =>
                {
                    SpriteRenderer renderer = args?.Chimp?.sprRenderer;
                    if (ReferenceEquals(renderer, null)) return;
                    if (bindings.TryGetValue(renderer, out Binding binding) &&
                        (binding.Drawn || binding.CheerDrawn) && renderer != null && original != null)
                    {
                        // The renderer may be pooled for an ordinary unit: put its native frame back first.
                        try
                        {
                            original(renderer, binding.File, binding.Image, binding.Colour, binding.Alternate,
                                binding.ChopFeet, binding.Transparency);
                        }
                        catch (Exception ex) { LogFailure("visual removal", ex); }
                    }
                    bindings.Remove(renderer);
                }));
                simulationTickHandler = _ => Interlocked.Increment(ref simulationTick);
                GameTimeManagerAPI.Instance.OnTick += simulationTickHandler;
            }
            catch
            {
                if (simulationTickHandler != null)
                {
                    GameTimeManagerAPI.Instance.OnTick -= simulationTickHandler;
                    simulationTickHandler = null;
                }
                for (int i = subscriptions.Count - 1; i >= 0; i--)
                {
                    try { subscriptions[i].Dispose(); }
                    catch (Exception ex) { log?.LogWarning("Visual subscription could not unwind: " + ex.Message); }
                }
                subscriptions.Clear();
                bool hookDisposed = hook == null;
                try { hook?.Dispose(); hookDisposed = true; }
                catch (Exception ex) { log?.LogWarning("Sprite hook could not unwind: " + ex.Message); }
                // If Dispose itself fails, keep its trampoline: with the tables cleared below, a
                // still-active detour passes every stock sprite through untouched.
                if (hookDisposed) { hook = null; original = null; }
                Array.Clear(artByVariant, 0, artByVariant.Length);
                cataphractCoats = null;
                cataphractGoldCoats = null;
                vanguardShields = null;
                varangianAppearances = null;
                Array.Clear(coveredFile, 0, coveredFile.Length);
                bindings.Clear();
                placement = null;
                cheerActive = false;
                lastCheerStep = -1;
                throw;
            }
        }

        /// <summary>
        /// Each frame, on the Unity thread: give the editor cursor its native sprite back once our
        /// session has ended, and when tags changed (a placement, a load, a delete, a map close),
        /// repaint every bound renderer whose tag state no longer matches what it shows, from its
        /// last native request.
        /// </summary>
        internal static void Refresh()
        {
            // PERF-02b: one first-use texture upload per frame, then repaint renderers whose page is now realized.
            try { DeferredArt.Pump(); } catch (Exception ex) { LogFailure("first-use art", ex); }
            RepaintFirstUse();
            UnitPlacement route = placement;
            if (route == null) return;
            // Every way a session can end (another tool, leaving the tab, a map unload) lands here.
            if (ghostRenderer != null && route.ArmedVariant == null) ReleaseGhost();
            RefreshCheer(force: false);
            RefreshFireAnimations();
            RefreshSentinelMeleeAnimations();
            RefreshVanguardAnimations();
            int revision = route.Revision;
            if (revision == lastRefreshRevision) return;
            staleBindings.Clear();
            pendingRefresh.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                try
                {
                    SpriteRenderer renderer = pair.Key;
                    Binding binding = pair.Value;
                    if (renderer == null) { staleBindings.Add(renderer); continue; }
                    if (!binding.HasFrame || (uint)binding.File >= (uint)coveredFile.Length || !coveredFile[binding.File]) continue;
                    route.TryReadTagTimed(binding.UnitId, out int global, out UnitVariant variant, out _, out _);
                    bool shouldDraw = variant != null && variant.File.Gm == binding.File && artByVariant[variant.Index] != null;
                    CataphractAppearance appearance = new CataphractAppearance(
                        HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel);
                    if (shouldDraw && variant.Key == "byzantine:cataphract" &&
                        route.TryReadTagTimed(binding.UnitId, out int coatGlobal, out _, out _, out _))
                        appearance = route.CataphractAppearanceFor(coatGlobal);
                    if (binding.Drawn == shouldDraw && ReferenceEquals(binding.DrawnVariant, shouldDraw ? variant : null) &&
                        (!shouldDraw || variant.Key != "byzantine:varangian" || binding.DrawnGlobal == global) &&
                        (!shouldDraw || variant.Key != "byzantine:cataphract" ||
                         (binding.DrawnCoat == appearance.Coat && binding.DrawnWeapon == appearance.Weapon &&
                          binding.DrawnLamellar == appearance.Lamellar))) continue;
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
                }
                catch (Exception ex) { LogFailure("visual refresh", ex); }
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
            {
                try
                {
                    SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                        request.Alternate, request.ChopFeet, request.Transparency);
                }
                catch (Exception ex) { LogFailure("visual refresh", ex); }
            }
            staleBindings.Clear();
            pendingRefresh.Clear();
            lastRefreshRevision = revision;
        }

        private static void RefreshCheer(bool force)
        {
            int update = cheerActive ? (int)((Time.realtimeSinceStartup - cheerStarted) *
                EditorCheerSequence.UpdatesPerSecond) : -1;
            bool expired = cheerActive && update >= EditorCheerSequence.TotalUpdates;
            if (expired) cheerActive = false;
            int step = cheerActive ? update / 5 : -1;
            // A paint can display the audition before its first refresh. Even when the
            // remembered step is still -1, expiry needs one final native replay pass.
            if (!force && step == lastCheerStep && !expired) return;
            lastCheerStep = step;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key;
                Binding binding = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                // Preserve the private-art early gate below. A retained stock draw alone
                // also needs its latest native request replayed when its context disappears.
                if (binding.HasFrame && binding.StockCheerDrawn &&
                    (binding.Chimp == null || IsEditorCursor(renderer)))
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
                if (!binding.HasFrame || binding.Chimp == null || IsEditorCursor(renderer)) continue;
                bool eligible = cheerActive && placement != null &&
                    placement.TryReadTag(binding.UnitId, out _, out UnitVariant cheerVariant, out _, out _) &&
                    cheerVariant.File.Gm == binding.File && EditorCheerSequence.TrySlot(binding.File,
                    binding.Image - 1, update, binding.Chimp.rotation8TargetFacing & 7, out _);
                eligible |= cheerActive && TryStockCheerSlot(binding, binding.File,
                    binding.Image - 1, update, out _, out _);
                eligible |= cheerActive && binding.DrawnVariant?.Key == "byzantine:fire_siphoner" &&
                    FireSiphonerAnimation.CanCheer(binding.Image - 1, binding.LastState);
                eligible |= cheerActive && binding.DrawnVariant?.Key == "byzantine:vanguard" &&
                    VanguardAnimation.CanCheer(binding.Image - 1, binding.LastState);
                if (eligible || binding.CheerDrawn)
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image,
                    request.Colour, request.Alternate, request.ChopFeet, request.Transparency); }
                catch (Exception ex) { LogFailure("developer Cheer refresh", ex); }
            }
            pendingRefresh.Clear();
            staleBindings.Clear();
        }

        private static void RefreshVanguardAnimations()
        {
            pendingRefresh.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (pair.Key == null || !binding.Drawn || binding.CheerDrawn ||
                    binding.DrawnVariant?.Key != "byzantine:vanguard") continue;
                try { if (RemapChanged(binding)) pendingRefresh.Add(new RefreshRequest(pair.Key, binding)); }
                catch (Exception ex) { LogFailure("Vanguard visual refresh", ex); }
            }
            foreach (RefreshRequest request in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image,
                    request.Colour, request.Alternate, request.ChopFeet, request.Transparency); }
                catch (Exception ex) { LogFailure("Vanguard visual paint", ex); }
            }
            pendingRefresh.Clear();
        }

        private static void RefreshSentinelMeleeAnimations()
        {
            // Native Archer images can hold or reverse. Dense melee follows
            // completed simulation ticks, including when the native image holds.
            pendingRefresh.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (pair.Key == null || !binding.Drawn || binding.CheerDrawn ||
                    binding.DrawnVariant?.Key != "byzantine:sentinel") continue;
                try
                {
                    if (RemapChanged(binding)) pendingRefresh.Add(new RefreshRequest(pair.Key, binding));
                }
                catch (Exception ex) { LogFailure("Sentinel melee refresh", ex); }
            }
            foreach (RefreshRequest request in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image,
                    request.Colour, request.Alternate, request.ChopFeet, request.Transparency); }
                catch (Exception ex) { LogFailure("Sentinel melee paint", ex); }
            }
            pendingRefresh.Clear();
        }

        private static void RefreshFireAnimations()
        {
            // A front-only native idle may never change its image when the unit
            // turns. Re-evaluate our private, simulation-clocked bank separately.
            pendingRefresh.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (pair.Key == null || !binding.Drawn || binding.CheerDrawn ||
                    binding.DrawnVariant?.Key != "byzantine:fire_siphoner") continue;
                try
                {
                    if (RemapChanged(binding)) pendingRefresh.Add(new RefreshRequest(pair.Key, binding));
                }
                catch (Exception ex) { LogFailure("Fire Siphoner animation refresh", ex); }
            }
            foreach (RefreshRequest request in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image,
                    request.Colour, request.Alternate, request.ChopFeet, request.Transparency); }
                catch (Exception ex) { LogFailure("Fire Siphoner animation paint", ex); }
            }
            pendingRefresh.Clear();
        }

        /// <summary>Put the editor cursor's native sprite back when our placement session ends.</summary>
        internal static void ReleaseGhost()
        {
            SpriteRenderer renderer = ghostRenderer;
            Sprite sprite = ghostNativeSprite;
            Material material = ghostNativeMaterial;
            ForgetGhost();
            if (renderer != null)
            {
                try
                {
                    // Team heraldry (b2764241 Graft.cs): team-colour artwork, then the standing frame/mask.
                    renderer.sprite = SpriteArtwork.Resolve(renderer.color, sprite);
                    renderer.sharedMaterial = material;
                    StandingPreview.Apply(renderer);
                }
                catch (Exception ex) { LogFailure("editor ghost release", ex); }
            }
        }

        private static void ForgetGhost()
        {
            ghostRenderer = null;
            ghostNativeSprite = null;
            ghostNativeMaterial = null;
        }

        /// <summary>The map editor's two pooled cursor renderers, read once per frame.</summary>
        private static bool IsEditorCursor(SpriteRenderer renderer)
        {
            int frame = Time.frameCount;
            if (frame != cursorCacheFrame)
            {
                cursorCacheFrame = frame;
                cursorRenderer = secondCursorRenderer = null;
                GameMap map = GameMap.instance;
                if (map != null && cursorField != null)
                {
                    if (cursorField.GetValue(map) is GameObject first && first != null)
                        cursorRenderer = first.GetComponent<SpriteRenderer>();
                    if (secondCursorField != null && secondCursorField.GetValue(map) is GameObject second && second != null)
                        secondCursorRenderer = second.GetComponent<SpriteRenderer>();
                }
            }
            // Unity identity, not managed reference identity (the Expansion mod's EDITOR-01 finding).
            // #2: the troop placement preview is a pixie, not a cursor (EditorPixie).
            return (cursorRenderer != null && cursorRenderer == renderer) ||
                   (secondCursorRenderer != null && secondCursorRenderer == renderer) ||
                   EditorPixie.Is(renderer);
        }

        /// <summary>
        /// True when the art on show no longer matches what the live unit should get for the same
        /// native request: its celebrate remap now picks another slot, or its tag is gone.
        /// </summary>
        private static bool RemapChanged(Binding binding)
        {
            if (binding.CheerDrawn) return false; // the audition clock owns this frame until its next step
            UnitPlacement route = placement;
            UnitVariant drawn = binding.DrawnVariant;
            CataphractAppearance drawnAppearance = new CataphractAppearance(
                binding.DrawnCoat, binding.DrawnWeapon, binding.DrawnLamellar);
            VariantArt art = drawn == null ? null : ArtFor(drawn, drawnAppearance);
            if (drawn?.Key == "byzantine:vanguard") art = VanguardArt(art, binding.DrawnGlobal);
            if (drawn?.Key == "byzantine:varangian") art = VarangianArt(art, drawn, binding.DrawnGlobal);
            if (route == null || art == null) return false;
            CataphractAppearance liveAppearance;
            if (!route.TryReadTagTimed(binding.UnitId, out int global, out UnitVariant live, out int aiState, out int facing) ||
                !ReferenceEquals(live, drawn))
                return true;
            if (live.Key == "byzantine:cataphract")
            {
                liveAppearance = route.CataphractAppearanceFor(global);
                if (liveAppearance.Coat != drawnAppearance.Coat || liveAppearance.Weapon != drawnAppearance.Weapon ||
                    liveAppearance.Lamellar != drawnAppearance.Lamellar) return true;
            }
            if (live.Key == "byzantine:varangian" && binding.DrawnGlobal != global) return true;
            int owner = SlotRemap.EffectiveState(aiState, binding.LastState);
            if (aiState > 0) binding.LastState = aiState;
            int artSlot = SlotRemap.ArtSlot(binding.File, binding.Image - 1, owner, facing, art.HasFrameAt);
            if (live.Key == "byzantine:sentinel")
            {
                int sentinelAimBand = route.SentinelAimBandCached(binding.UnitId, global, out bool sentinelHasTarget);
                artSlot = SentinelSlots.ArtSlot(binding.Image - 1, artSlot, owner,
                    sentinelAimBand, global, false, art.HasFrameAt);
                artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, artSlot, art.HasFrameAt);
                artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, sentinelAimBand, sentinelHasTarget, artSlot, art.HasFrameAt, aiState);
            }
            if (live.Key == "byzantine:fire_siphoner")
            {
                route.TryReadFireMotionCached(binding.UnitId, global, out int speed, out int aimBand);
                artSlot = FireSiphonerAnimation.ArtSlot(ref binding.FireAnimation,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, speed, aimBand, -1, art.HasFrameAt);
            }
            if (live.Key == "byzantine:vanguard")
            {
                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariantCached(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));
                bool exactMotion = route.TryReadVanguardIntentCached(binding.UnitId, global, out int delay, out int standardDelay);
                artSlot = VanguardGait.Select(binding.Image - 1, artSlot, owner, facing,
                    delay, standardDelay, exactMotion, art.HasFrameAt);
            }
            if (live.Key == "byzantine:cataphract")
                artSlot = CataphractWeaponSlots.ArtSlot(artSlot, drawnAppearance.Weapon, art.HasFrameAt);
            if (art.IdleClipLengths != null && !(live.Key == "byzantine:vanguard" && VanguardAnimation.IsCurrentIdle(artSlot)))
            {
                int clipSlot = RelaxedIdle.ArtSlot(binding.Idle, live.IdleClips, art.IdleClipLengths, binding.Image - 1, owner);
                if (clipSlot != binding.Image - 1) artSlot = clipSlot;
            }
            return artSlot != binding.DrawnArtSlot;
        }

        private static void LogFailure(string operation, Exception ex)
        {
            if (loggedOnce.Add("failure:" + operation))
                log?.LogError("Byzantine units " + operation + " failed; stock art is kept: " + ex);
        }

        private static void SetBodySpriteHook(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency)
        {
            original(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
            Binding binding = null;
            bool newImage = false;
            if (!ReferenceEquals(renderer, null) && bindings.TryGetValue(renderer, out binding))
            {
                // Our own repaints replay the recorded request; only a new image steps idle clips.
                newImage = !binding.HasFrame || binding.File != file || binding.Image != image;
                // Record every native paint, covered or not, so a later refresh can never replay a
                // stale request onto a renderer the game has reused for another sprite file.
                binding.File = file; binding.Image = image; binding.Colour = colour;
                binding.Alternate = alternateFrame; binding.ChopFeet = chopFeet;
                binding.Transparency = transparency; binding.HasFrame = true;
                binding.Drawn = false; binding.DrawnVariant = null; binding.CheerDrawn = false; binding.StockCheerDrawn = false;
            }
            // The game just repainted this renderer, so any ghost art we put on it is gone.
            if (ReferenceEquals(ghostRenderer, renderer)) ForgetGhost();
            if ((uint)file >= (uint)coveredFile.Length || renderer == null ||
                (!coveredFile[file] && !(cheerActive && EditorCheerSequence.HasVictoryArt(file)))) return;
            UnitVariant variant = null;
            long coveredStart = FramePhases.Stamp(); // PERF-02c: this paint's share of the frame's covered-hook time
            long selected = 0, readied = 0, drawnAt = 0, standing = 0; // 0.1.77.8: phases of a paint of 50 ms or more
            try
            {
                UnitPlacement route = placement;
                if (route == null) return;
                bool ghost = false;
                int aiState = -1, facing = 0, global = 0;
                UnitVariant armed = route.ArmedVariant;
                if ((armed != null || binding != null) && IsEditorCursor(renderer))
                {
                    // The cursor has no unit ID; our armed button is its identity. A binding on the
                    // pooled cursor can only be stale, so it never counts as a unit.
                    if (binding != null) { bindings.Remove(renderer); binding = null; }
                    if (armed == null || armed.File.Gm != file) return;
                    if (ghostRenderer != null && !ReferenceEquals(ghostRenderer, renderer)) ReleaseGhost();
                    variant = armed;
                    ghost = true;
                }
                else
                {
                    if (binding == null) return;
                    if (!route.TryReadTagTimed(binding.UnitId, out global, out variant, out aiState, out facing) ||
                        variant.File.Gm != file)
                    {
                        // An ordinary Archer, Swordsman or Knight can join the temporary
                        // comparison without inheriting any Byzantine identity or stats.
                        TryDrawStockCheer(renderer, binding, file, image - 1, alternateFrame);
                        return;
                    }
                }
                CataphractAppearance appearance = variant.Key == "byzantine:cataphract" && !ghost
                    ? route.CataphractAppearanceFor(global)
                    : new CataphractAppearance(HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel);
                VariantArt art = ArtFor(variant, appearance);
                if (variant.Key == "byzantine:vanguard") art = VanguardArt(art, ghost ? 0 : global);
                if (variant.Key == "byzantine:varangian") art = VarangianArt(art, variant, ghost ? 0 : global);
                if (art == null) return;
                // All six carrier files map image to slot image - 1 (SpriteMapping.getBodyImage).
                int nativeState = aiState;
                int slot = image - 1;
                if (slot < 0 || slot >= art.Normal.Length) return;
                // A tagged unit's celebrate can draw from another art slot (SlotRemap, gated on the
                // state that owns the image); the conflict guard below still compares the native slot.
                if (binding != null)
                {
                    int owner = SlotRemap.EffectiveState(aiState, binding.LastState);
                    if (aiState > 0) binding.LastState = aiState;
                    aiState = owner;
                }
                int cheerSlot = -1;
                bool cheer = !ghost && cheerActive &&
                    EditorCheerSequence.TrySlot(file, slot, CheerUpdate(), facing, out cheerSlot);
                int artSlot = ghost ? EditorGhostFrame.IdleSlot(variant, art.HasFrameAt) : cheer ? cheerSlot :
                    SlotRemap.ArtSlot(file, slot, aiState, facing, art.HasFrameAt);
                if (variant.Key == "byzantine:sentinel")
                {
                    bool sentinelHasTarget = false;
                    int sentinelAimBand = ghost || binding == null ? 0 :
                        route.SentinelAimBandCached(binding.UnitId, global, out sentinelHasTarget);
                    artSlot = SentinelSlots.ArtSlot(slot, artSlot, aiState,
                        sentinelAimBand, global, ghost, art.HasFrameAt);
                    if (!ghost && binding != null)
                    {
                        artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, artSlot, art.HasFrameAt);
                        if (cheer) binding.SentinelRanged = default;
                        else artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, sentinelAimBand, sentinelHasTarget, artSlot, art.HasFrameAt, nativeState);
                    }
                }
                if (!ghost && binding != null && variant.Key == "byzantine:fire_siphoner")
                {
                    route.TryReadFireMotionCached(binding.UnitId, global, out int speed, out int aimBand);
                    int fireCheer = cheerActive && FireSiphonerAnimation.CanCheer(slot, aiState) ? CheerUpdate() : -1;
                    artSlot = FireSiphonerAnimation.ArtSlot(ref binding.FireAnimation,
                        Interlocked.Read(ref simulationTick), global, aiState, slot, facing, speed,
                        aimBand, fireCheer, art.HasFrameAt);
                    cheer = fireCheer >= 0 && artSlot >= FireSiphonerAnimation.CheerFirst &&
                        artSlot < FireSiphonerAnimation.CheerFirst + FireSiphonerAnimation.CheerPhases * 8;
                }
                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    int vanguardCheer = cheerActive && VanguardAnimation.CanCheer(slot, aiState) ? CheerUpdate() : -1;
                    artSlot = VanguardAnimation.ArtSlot(slot, artSlot, aiState, facing,
                        route.VanguardMeleeVariantCached(binding.UnitId, global), vanguardCheer, art.HasFrameAt, Interlocked.Read(ref simulationTick));
                    cheer = vanguardCheer >= 0 && artSlot >= VanguardAnimation.CheerFirst &&
                        artSlot <= VanguardAnimation.MaxSlot;
                }
                int vanguardDelay = -1, vanguardStandardDelay = -1;
                bool vanguardMotionRead = false;
                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    vanguardMotionRead = route.TryReadVanguardIntentCached(binding.UnitId, global,
                        out vanguardDelay, out vanguardStandardDelay);
                    artSlot = VanguardGait.Select(slot, artSlot, aiState, facing,
                        vanguardDelay, vanguardStandardDelay, vanguardMotionRead, art.HasFrameAt);
                }
                int[] clipLengths = ghost || cheer || binding == null ||
                    (variant.Key == "byzantine:vanguard" && artSlot >= VanguardAnimation.PassingFirst)
                    ? null : art.IdleClipLengths;
                if (clipLengths != null)
                {
                    // Occasional relaxed-idle clips (RelaxedIdle, IDLE_CLIPS.md), gated on the state
                    // that owns the image, like the celebrate remaps.
                    if (newImage) RelaxedIdle.Advance(ref binding.Idle, variant.IdleClips, clipLengths, slot, aiState, global);
                    int clipSlot = RelaxedIdle.ArtSlot(binding.Idle, variant.IdleClips, clipLengths, slot, aiState);
                    if (clipSlot != slot) artSlot = clipSlot;
                }
                bool idleClip = clipLengths != null && artSlot > variant.File.MaxSlot;
                if (!ghost && variant.Key == "byzantine:cataphract")
                    artSlot = CataphractWeaponSlots.ArtSlot(artSlot, appearance.Weapon, art.HasFrameAt);
                if (artSlot < 0 || artSlot >= art.Normal.Length) return;
                selected = FramePhases.Stamp();
                // The editor's preview is one still pose, even if the stock cursor requests
                // alternate walk frames. A live tagged unit retains its normal alternate frames.
                FrameArt frame = (!ghost && !cheer && alternateFrame ? art.Alternate[artSlot] : null) ?? art.Normal[artSlot];
                if (frame == null)
                {
                    MissingSlotLogResult missing = missingSlotLog.Observe(variant.Index, artSlot);
                    if (missing.EmitDetail)
                        log.LogInfo($"{variant.DisplayName}: no frame for {variant.File.Name} slot {artSlot}; leaving renderer unchanged at this hook (variant {variant.Index}, detail {missing.DetailCount}/{MissingSlotLogLimit}, observed misses {missing.ObservedCount}).");
                    if (missing.EmitCap)
                        log.LogInfo($"{variant.DisplayName}: missing-frame logging capped for variant {variant.Index} after {missing.DetailCount} distinct slots; observed misses={missing.ObservedCount}. Later misses for this variant are suppressed; other variant streams continue.");
                    return;
                }
                if (!ghost && !cheer && !idleClip && variant.Key != "byzantine:fire_siphoner" && variant.Key != "byzantine:sentinel" &&
                    artSlot != slot && spriteLogs.FirstRemap(variant.Index, slot - artSlot))
                    log.LogInfo($"{variant.DisplayName}: " + SlotRemap.Describe(file, aiState) +
                        $" request for {variant.File.Name} slot {slot} " +
                        $"(AI state {aiState}) drawn from our slot {artSlot}; later ones like it are not logged.");
                if (idleClip && spriteLogs.FirstClip(variant.Index, binding.Idle.Clip))
                {
                    IdleClip clip = variant.IdleClips[binding.Idle.Clip];
                    log.LogInfo($"{variant.DisplayName}: first relaxed idle clip '{clip.Name}' drawn over {variant.File.Name} " +
                        $"slot {slot} from our slots {clip.First}-{clip.Last}; later ones are not logged.");
                }
                if (spriteLoader.instance != null)
                {
                    Sprite stock = spriteLoader.instance.GetGMSprite((GameGM)file, slot, alternateFrame);
                    if (!ReferenceEquals(renderer.sprite, stock))
                    {
                        if (spriteLogs.FirstConflict(file))
                            log.LogWarning($"{variant.DisplayName}: another mod already changed a {variant.File.Name} sprite; that result is left alone.");
                        return;
                    }
                }
                // Deferred art (0fcff847): an undecodable page keeps the native frame.
                if (!DeferredArt.IsUsable(frame)) return;
                // PERF-02b: a placed unit that has not shown Byzantine art yet keeps its native frame for the few frames its
                // page needs (background read, one upload per frame); units already drawn stay synchronous. PERF-02d: the
                // editor cursor and the placement-preview pixie never wait (S1 run-20261127-153351 #2): their pages are
                // realized when the Byzantine tab opens, and otherwise synchronously here as before PERF-02b.
                if (!ghost && binding != null && !binding.ArtShown && !DeferredArt.TryReady(frame))
                {
                    firstUseWaiting[renderer] = new FirstUsePaint(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
                    return;
                }
                readied = FramePhases.Stamp();
                if (ghost)
                {
                    ghostRenderer = renderer;
                    ghostNativeSprite = renderer.sprite;
                    ghostNativeMaterial = renderer.sharedMaterial;
                }
                // 0.1.77.10 (Codex #63 diagnostic): compare the Vanguard route against the sprite actually assigned (a
                // yellow frame resolves to its companion sprite first); the standing preview may still replace it after.
                Sprite drawn = SpriteArtwork.Resolve(renderer.color, frame.Sprite);
                renderer.sprite = drawn;
                renderer.sharedMaterial = frame.ChopMaterials[chopFeet > 0 ? Math.Min(6, chopFeet / 4) : 0];
                drawnAt = FramePhases.Stamp();
                SentinelDeathDiagnostics.Observe(renderer, image, chopFeet, transparency);
                StandingPreview.Apply(renderer);
                standing = FramePhases.Stamp();
                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    VariantArt baseArt = ArtFor(variant, appearance);
                    FrameArt baseFrame = (!cheer && alternateFrame ? baseArt.Alternate[artSlot] : null) ?? baseArt.Normal[artSlot];
                    VanguardGait.Observe(log, global, slot, artSlot, aiState, facing, alternateFrame,
                        vanguardDelay, vanguardStandardDelay, vanguardMotionRead,
                        ReferenceEquals(frame, baseFrame), ReferenceEquals(renderer.sprite, drawn));
                }
                if (binding != null)
                {
                    binding.ArtShown = true;
                    binding.Drawn = true; binding.DrawnVariant = variant; binding.DrawnGlobal = global;
                    binding.DrawnArtSlot = artSlot; binding.CheerDrawn = cheer;
                    binding.DrawnCoat = appearance.Coat;
                    binding.DrawnWeapon = appearance.Weapon;
                    binding.DrawnLamellar = appearance.Lamellar;
                }
                if (!ghost && !cheer && binding != null && variant.Key == "byzantine:sentinel")
                {
                    string diagnosticKey = SentinelRangedAnimation.DiagnosticKey(artSlot, nativeState, binding.SentinelRanged.Ready, slot);
                    if (diagnosticKey != null && loggedOnce.Add(diagnosticKey))
                    {
                        route.SentinelAimBandCached(binding.UnitId, global, out bool sentinelTargetForDiagnostic);
                        log.LogInfo($"{diagnosticKey}: first managed frame assigned (global {global}, nativeAI {nativeState}, effectiveAI {aiState}, native {slot}, art {artSlot}, direction {facing}, targetAlive {sentinelTargetForDiagnostic}); native cadence unchanged. Author game acceptance pending.");
                    }
                }
                if (spriteLogs.FirstApplied(variant.Index, ghost))
                    log.LogInfo($"{variant.DisplayName}: first frame drawn over the {variant.Carrier} " +
                        $"({variant.File.Name} native slot {slot}, art slot {artSlot}{(ghost ? ", editor cursor idle" : "")}).");
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add($"error:{file}:{ex.GetType().Name}"))
                    log.LogError($"{variant?.DisplayName ?? "Byzantine unit"}: frame failed, stock frame kept: {ex}");
            }
            finally
            {
                FramePhases.AddCovered(coveredStart);
                FramePhases.SlowPaint(coveredStart, selected, readied, drawnAt, standing, variant?.Key);
            }
        }

        private static int CheerUpdate() => (int)((Time.realtimeSinceStartup - cheerStarted) *
            EditorCheerSequence.UpdatesPerSecond);

        private static void TryDrawStockCheer(SpriteRenderer renderer, Binding binding, int file,
            int nativeSlot, bool alternateFrame)
        {
            if (!cheerActive || binding.Chimp == null || IsEditorCursor(renderer) ||
                !TryStockCheerSlot(binding, file, nativeSlot, CheerUpdate(), out int cheerSlot, out int global) ||
                spriteLoader.instance == null) return;
            Sprite native = spriteLoader.instance.GetGMSprite((GameGM)file, nativeSlot, alternateFrame);
            if (!ReferenceEquals(renderer.sprite, native)) return;
            Sprite victory = spriteLoader.instance.GetGMSprite((GameGM)file, cheerSlot, false);
            if (victory == null) return;
            renderer.sprite = SpriteArtwork.Resolve(renderer.color, victory);
            binding.StockCheerGlobal = global;
            binding.CheerDrawn = true;
            binding.StockCheerDrawn = true;
        }

        private static bool TryStockCheerSlot(Binding binding, int file, int nativeSlot,
            int update, out int cheerSlot, out int global)
        {
            cheerSlot = -1; global = 0;
            if (placement == null || binding.Chimp == null || binding.UnitId <= 0 ||
                binding.Chimp.objectID != binding.UnitId ||
                !placement.TryReadStockCheerContext(binding.UnitId, binding.StockCheerGlobal, file,
                    out int observedGlobal, out int facing) ||
                !NativeStockCheerSequence.TrySlot(file, nativeSlot, update, facing, out cheerSlot)) return false;
            // Eligibility reads do not adopt a generation. The caller pins it only after
            // the stock-sprite guard, successful lookup and final sprite assignment.
            global = observedGlobal;
            return true;
        }

        private sealed class Binding
        {
            // LastState: the unit's last non-zero AI state, which owns the image while it decides in 0.
            internal int UnitId, File, Image, Colour, ChopFeet, Transparency, DrawnArtSlot, LastState;
            internal int StockCheerGlobal;
            internal bool Alternate, HasFrame, Drawn, CheerDrawn, StockCheerDrawn;
            // PERF-02b: this unit has shown Byzantine art at least once (later first-use pages realize synchronously).
            internal bool ArtShown;
            internal HorseCoat DrawnCoat;
            internal int DrawnGlobal;
            internal CataphractWeapon DrawnWeapon;
            internal CataphractLamellar DrawnLamellar;
            internal UnitVariant DrawnVariant;
            internal Chimp Chimp;
            // The unit's relaxed-idle clip clock (RelaxedIdle); stepped only by new native images.
            internal RelaxedIdle.State Idle;
            internal FireSiphonerAnimation.State FireAnimation;
            internal SentinelMeleeAnimation.State SentinelMelee;
            internal SentinelRangedAnimation.State SentinelRanged;
        }

        // PERF-02b (0.1.77.3): renderers that kept their native frame while a first-use page realized; repainted from
        // the per-frame driver (their latest recorded native request) until they draw. Unity thread only.
        private readonly struct FirstUsePaint
        {
            internal readonly SpriteRenderer Renderer;
            internal readonly int File, Image, Colour, ChopFeet, Transparency;
            internal readonly bool Alternate;
            internal FirstUsePaint(SpriteRenderer renderer, int file, int image, int colour, bool alternate, int chopFeet, int transparency)
            { Renderer = renderer; File = file; Image = image; Colour = colour; Alternate = alternate; ChopFeet = chopFeet; Transparency = transparency; }
        }
        private static readonly Dictionary<SpriteRenderer, FirstUsePaint> firstUseWaiting =
            new Dictionary<SpriteRenderer, FirstUsePaint>(RendererReferenceComparer.Instance);
        private static readonly List<FirstUsePaint> firstUseRepaint = new List<FirstUsePaint>();

        private static void RepaintFirstUse()
        {
            if (firstUseWaiting.Count == 0) return;
            firstUseRepaint.Clear();
            foreach (KeyValuePair<SpriteRenderer, FirstUsePaint> pair in firstUseWaiting)
            {
                FirstUsePaint paint = pair.Value;
                // A tracked unit replays its latest native request; the cursor its recorded one.
                if (bindings.TryGetValue(pair.Key, out Binding binding) && binding.HasFrame)
                    paint = new FirstUsePaint(pair.Key, binding.File, binding.Image, binding.Colour, binding.Alternate,
                        binding.ChopFeet, binding.Transparency);
                // An untracked renderer is replayed only while it is still the armed editor cursor (never a pooled
                // renderer the game has since given to another unit).
                else if (pair.Key == null || placement?.ArmedVariant == null || !IsEditorCursor(pair.Key)) continue;
                firstUseRepaint.Add(paint);
            }
            firstUseWaiting.Clear();
            foreach (FirstUsePaint paint in firstUseRepaint)
            {
                if (paint.Renderer == null) continue;
                try
                {
                    SpriteMapping.SetBodySprite(paint.Renderer, paint.File, paint.Image, paint.Colour, paint.Alternate,
                        paint.ChopFeet, paint.Transparency);
                }
                catch (Exception ex) { LogFailure("first-use repaint", ex); }
            }
            firstUseRepaint.Clear();
        }

        private readonly struct RefreshRequest
        {
            internal readonly SpriteRenderer Renderer;
            internal readonly int File, Image, Colour, ChopFeet, Transparency;
            internal readonly bool Alternate;

            internal RefreshRequest(SpriteRenderer renderer, Binding binding)
            {
                Renderer = renderer;
                File = binding.File; Image = binding.Image; Colour = binding.Colour;
                ChopFeet = binding.ChopFeet; Transparency = binding.Transparency;
                Alternate = binding.Alternate;
            }
        }

        private sealed class RendererReferenceComparer : IEqualityComparer<SpriteRenderer>
        {
            internal static readonly RendererReferenceComparer Instance = new RendererReferenceComparer();
            public bool Equals(SpriteRenderer x, SpriteRenderer y) => ReferenceEquals(x, y);
            public int GetHashCode(SpriteRenderer value) => RuntimeHelpers.GetHashCode(value);
        }
    }
}
