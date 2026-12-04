using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using ByzantineStartupArt;
using ByzantineTeamHeraldry;
using UnityEngine;
using GameGM = Enums.GM;
using ByzantineHorse;

namespace ByzantinePreview
{
    /// <summary>
    /// After the game's own SpriteMapping.SetBodySprite, draw the preview frame for the same slot.
    /// Hoplites additionally require a renderer bound to an exact, editor-tagged Pikeman global ID.
    /// Byzantine Lords require a separate exact global-ID tag and one of the eight Lord GM files.
    /// The stock call runs first, preserving the game's colour, transparency and sort order.
    /// </summary>
    internal static class SpriteSwap
    {
        private delegate void SetBodySpriteDelegate(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency);

        private const int MissingSlotLogLimit = 40;

        // Static roots: the hook and its art live for the whole process.
        private static readonly FileArt[] artByFile = new FileArt[1024];
        private static readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private static readonly Dictionary<SpriteRenderer, Binding> bindings =
            new Dictionary<SpriteRenderer, Binding>(RendererReferenceComparer.Instance);
        private static readonly Dictionary<SpriteRenderer, GhostOriginal> borderGhosts =
            new Dictionary<SpriteRenderer, GhostOriginal>(RendererReferenceComparer.Instance);
        private static readonly List<SpriteRenderer> staleBindings = new List<SpriteRenderer>();
        private static readonly List<RefreshRequest> pendingRefresh = new List<RefreshRequest>();
        private static readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private static readonly FieldInfo cursorField = typeof(GameMap).GetField("mouseCursorGO", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo secondCursorField = typeof(GameMap).GetField("mouseCursorGO2", BindingFlags.Instance | BindingFlags.NonPublic);
        private static ManualLogSource log;
        private static HoplitePlacement hoplites;
        private static FileArt hopliteAlertArt;
        private static FileArt hopliteRestArt;
        private static FileArt hopliteDigArt;
        private static FileArt hopliteLadderArt;
        private static FileArt hopliteRunArt;
        private static HopliteAppearanceArt hopliteAppearances;
        private static HopliteLadderRoute hopliteLadderRoute;
        internal static HopliteCombatRuntime CombatRoute;
        private static BorderRiderPlacement borderRiders;
        private static FileArt[] borderHorseCoats;
        private static LordAppearanceRoute lords;
        private static FileArt lordArt;
        private static Hook hook;
        private static SetBodySpriteDelegate original;
        private static int missingSlotLogs, lastRefreshRevision = -1;
        private static int lastLordRevision = -1, lastBorderRevision = -1;
        private static float lastLordSweepAt;
        private static SpriteRenderer ghostRenderer;
        private static Sprite ghostNativeSprite;
        private static Material ghostNativeMaterial;
        private static bool celebratePreviewActive;
        private static float celebratePreviewStarted;

        /// <summary>True when preview art for one of the unit's files is installed in the hook.</summary>
        // PERF-02 (0.1.18.2): page 0 of the banks an exact Hoplite (body, alert, rest of its appearance) or Border Rider
        // (its horse coat and the shared top layer) draws first once armed or placed (first-use pages in S1
        // run-20261127-130606), read and verified in the background before that draw. Realization is unchanged.
        private static readonly int[] firstUsePages = { 0 };
        // Loader directory of each bank, filled once in Install (Unity thread) and only read afterwards.
        private static readonly Dictionary<FileArt, string> artContexts = new Dictionary<FileArt, string>();
        private static int prefetchFaults;

        private static void IndexContext(FileArt art)
        {
            if (art == null || artContexts.ContainsKey(art)) return;
            FrameArt first = Array.Find(art.Normal, f => f != null) ?? Array.Find(art.Alternate, f => f != null);
            string context = first == null ? null : DeferredArt.ContextOf(first);
            if (context != null) artContexts.Add(art, context);
        }

        private static void Prefetch(FileArt art)
        {
            if (art != null && artContexts.TryGetValue(art, out string context)) DeferredArt.Prefetch(context, firstUsePages);
        }

        private static void PrefetchFault(Exception error)
        {
            if (System.Threading.Interlocked.Increment(ref prefetchFaults) <= 3)
                log?.LogWarning("Art prefetch skipped; pages still load on first use: " + error.Message);
        }

        private static int Warm(FileArt art) =>
            art != null && artContexts.TryGetValue(art, out string context) ? DeferredArt.WarmFiles(context, firstUsePages) : 0;

        /// <summary>
        /// 0.1.18.8, Unity thread: map-editor mode just opened. The default Hoplite's and the Bay Border Rider's first-use
        /// page files (the ghost and the first placements) are read once on a low-priority background thread, so the
        /// editor menu, opened later, finds them in the file cache. Nothing is realized here.
        /// </summary>
        internal static void WarmEditorFiles()
        {
            try
            {
                int files = 0;
                HopliteAppearanceTracks tracks = hopliteAppearances?.Default;
                if (tracks != null) files += Warm(tracks.Main) + Warm(tracks.Alert) + Warm(tracks.Rest);
                if (borderHorseCoats != null) files += Warm(borderHorseCoats[(int)HorseCoat.Bay]);
                files += Warm(artByFile[194]);
                if (files > 0) log?.LogInfo($"Byzantine preview: {files} editor page files queued for a background file read when map-editor mode opened.");
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        // The editor cursor draws the default Main frame. Animation tracks
        // still prefetch when an actual Hoplite is armed or tagged.
        internal static void PrefetchHopliteGhost()
        {
            try { Prefetch(hopliteAppearances?.Default?.Main); }
            catch (Exception error) { PrefetchFault(error); }
        }

        /// <summary>Any thread: a Hoplite's first-use pages; 0 means the default appearance (arming, the ghost).</summary>
        internal static void PrefetchHoplite(int global)
        {
            try
            {
                HopliteAppearanceTracks tracks = hopliteAppearances == null ? null
                    : global > 0 ? hopliteAppearances.ForGlobal(global) : hopliteAppearances.Default;
                if (tracks == null) return;
                Prefetch(tracks.Main); Prefetch(tracks.Alert); Prefetch(tracks.Rest);
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        /// <summary>Any thread: a Border Rider's first-use pages; 0 means the Bay coat (arming, the ghost).</summary>
        internal static void PrefetchBorderRider(int global)
        {
            try
            {
                HorseCoat coat = global > 0 && borderRiders != null ? borderRiders.CoatFor(global) : HorseCoat.Bay;
                if (borderHorseCoats != null) Prefetch(borderHorseCoats[(int)coat]);
                Prefetch(artByFile[194]);
            }
            catch (Exception error) { PrefetchFault(error); }
        }

        internal static bool Covers(PreviewUnit unit)
        {
            foreach (CarrierFile file in unit.Files)
                if (file.Gm >= 0 && file.Gm < artByFile.Length && artByFile[file.Gm]?.Unit == unit) return true;
            return false;
        }

        internal static void Install(ManualLogSource logSource, IEnumerable<FileArt> files, HoplitePlacement placement,
            FileArt alertArt, FileArt restArt, FileArt digArt, FileArt ladderArt,
            HopliteLadderRoute ladderRoute,
            LordAppearanceRoute lordRoute, FileArt privateLordArt,
            BorderRiderPlacement borderRoute = null, FileArt[] horseCoats = null,
            HopliteAppearanceArt appearanceArt = null)
        {
            if (hook != null) throw new InvalidOperationException("The preview hook is already installed.");
            try
            {
            log = logSource;
            hoplites = placement;
            hopliteAlertArt = placement == null ? null : alertArt;
            hopliteRestArt = placement == null ? null : restArt;
            hopliteDigArt = placement == null ? null : digArt;
            hopliteLadderArt = placement == null ? null : ladderArt;
            hopliteLadderRoute = placement == null ? null : ladderRoute;
            hopliteAppearances = placement == null ? null : appearanceArt;
            hopliteRunArt = hopliteAppearances?.Default.Run;
            if (hopliteAppearances?.Default.Attack != null)
                log.LogInfo("Hoplite attacks ready: three single-strike styles, native 21/45-update windows, hit counter 3; exact identities only.");
            borderRiders = borderRoute;
            if (horseCoats != null && (horseCoats.Length != 4 || Array.Exists(horseCoats,
                a => a == null || a.File.Gm != 199 || a.Unit.Name != "BorderRider")))
                throw new ArgumentException("Border Rider horse coats must include all four horse-layer atlases.", nameof(horseCoats));
            borderHorseCoats = horseCoats;
            lords = lordRoute;
            lordArt = lordRoute == null ? null : privateLordArt;
            foreach (FileArt art in files)
            {
                if (art.File.Gm < 0 || art.File.Gm >= artByFile.Length)
                    throw new ArgumentOutOfRangeException(nameof(files), $"GM {art.File.Gm} is outside the hook's table.");
                if (LordAppearanceData.IsLordGM(art.File.Gm))
                    throw new InvalidOperationException("Lord art cannot be installed as a carrier-wide GM replacement.");
                artByFile[art.File.Gm] = art;
            }
            foreach (FileArt art in artByFile) IndexContext(art);
            if (borderHorseCoats != null) foreach (FileArt art in borderHorseCoats) IndexContext(art);
            if (hopliteAppearances != null)
                foreach (HopliteAppearanceTracks tracks in hopliteAppearances.All)
                    if (tracks != null) { IndexContext(tracks.Main); IndexContext(tracks.Alert); IndexContext(tracks.Rest); }
            MethodInfo method = typeof(SpriteMapping).GetMethod(nameof(SpriteMapping.SetBodySprite),
                BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(SpriteRenderer), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(int), typeof(int) }, null)
                ?? throw new MissingMethodException(nameof(SpriteMapping), nameof(SpriteMapping.SetBodySprite));
            hook = new Hook(method, (SetBodySpriteDelegate)SetBodySpriteHook);
            original = hook.GenerateTrampoline<SetBodySpriteDelegate>();
            if (hoplites != null || lords != null || borderRiders != null)
            {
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
                        if (chimp == null || chimp.objectID <= 0) return;
                        if (chimp.sprRenderer != null)
                        {
                            if (!bindings.TryGetValue(chimp.sprRenderer, out Binding binding) || binding.UnitId != chimp.objectID)
                                bindings[chimp.sprRenderer] = binding = new Binding { UnitId = chimp.objectID };
                            binding.Chimp = chimp;
                            if (chimp.file1 == 40 && hoplites != null)
                            {
                                hoplites.ReadIdentityCached(binding.UnitId, out int global, out bool tagged);
                                bool ladder = tagged && hopliteLadderArt != null && hopliteLadderRoute != null &&
                                    hopliteLadderRoute.TryPrivateSlot(binding.UnitId, global, chimp.image1, out _);
                                if (binding.Global != global || binding.WasHoplite != tagged || !binding.HasFrame ||
                                    binding.PreviewingLadder != ladder)
                                    SpriteMapping.SetBodySprite(chimp.sprRenderer, chimp.file1, chimp.image1, chimp.colour1,
                                        chimp.altFrame1Set, chimp.chopFeet, chimp.transparency);
                            }
                            else if (LordAppearanceData.IsLordGM(chimp.file1) && lords != null)
                            {
                                bool tagged = lords.TryReadCached(binding.UnitId, out uint global, out byte owner);
                                if (binding.LordGlobal != global || binding.LordOwner != owner ||
                                    binding.WasLord != tagged || !binding.HasFrame)
                                    SpriteMapping.SetBodySprite(chimp.sprRenderer, chimp.file1, chimp.image1, chimp.colour1,
                                        chimp.altFrame1Set, chimp.chopFeet, chimp.transparency);
                            }
                            else if (chimp.file1 == 199 && borderRiders != null)
                                RefreshBorderLayer(chimp.sprRenderer, binding, chimp.file1, chimp.image1,
                                    chimp.colour1, chimp.altFrame1Set, chimp.chopFeet, chimp.transparency);
                        }
                        if (chimp.file2 == 194 && chimp.sprRenderer2 != null && borderRiders != null)
                        {
                            if (!bindings.TryGetValue(chimp.sprRenderer2, out Binding second) || second.UnitId != chimp.objectID)
                                bindings[chimp.sprRenderer2] = second = new Binding { UnitId = chimp.objectID };
                            second.Chimp = chimp;
                            RefreshBorderLayer(chimp.sprRenderer2, second, chimp.file2, chimp.image2,
                                chimp.colour2, false, chimp.chopFeet, chimp.transparency);
                        }
                    }
                    catch (Exception ex) { LogFailure("visual interpolation", ex); }
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(args =>
                {
                    ReleaseVisualRenderer(args?.Chimp?.sprRenderer);
                    ReleaseVisualRenderer(args?.Chimp?.sprRenderer2);
                }));
            }
            }
            catch
            {
                for (int i = subscriptions.Count - 1; i >= 0; i--)
                {
                    try { subscriptions[i].Dispose(); }
                    catch (Exception ex) { log?.LogWarning("Preview visual subscription could not unwind: " + ex.Message); }
                }
                subscriptions.Clear();
                bool hookDisposed = hook == null;
                try { hook?.Dispose(); hookDisposed = true; }
                catch (Exception ex) { log?.LogWarning("Preview sprite hook could not unwind: " + ex.Message); }
                // If Dispose itself fails, retain its trampoline. Clearing the art table below
                // makes a still-active detour pass stock sprites through safely.
                if (hookDisposed) { hook = null; original = null; }
                hoplites = null;
                hopliteAlertArt = null;
                hopliteRestArt = null;
                hopliteDigArt = null;
                hopliteLadderArt = null;
                hopliteRunArt = null;
                hopliteAppearances = null;
                hopliteLadderRoute = null;
                borderRiders = null;
                borderHorseCoats = null;
                lords = null;
                lordArt = null;
                celebratePreviewActive = false;
                ReleaseBorderRiderGhost();
                Array.Clear(artByFile, 0, artByFile.Length);
                bindings.Clear();
                throw;
            }
        }

        private static void RefreshBorderLayer(SpriteRenderer renderer, Binding binding, int file, int image,
            int colour, bool alternate, int chopFeet, int transparency)
        {
            borderRiders.ReadIdentityCached(binding.UnitId, out int global, out bool tagged);
            HorseCoat coat = tagged ? borderRiders.CoatFor(global) : HorseCoat.Bay;
            if (binding.BorderGlobal != global || binding.WasBorder != tagged ||
                (file == 199 && borderHorseCoats != null && binding.BorderCoat != coat) || !binding.HasFrame)
                SpriteMapping.SetBodySprite(renderer, file, image, colour, alternate, chopFeet, transparency);
        }

        private static void ReleaseVisualRenderer(SpriteRenderer renderer)
        {
            if (ReferenceEquals(renderer, null)) return;
            if (bindings.TryGetValue(renderer, out Binding binding) &&
                (binding.PreviewingCelebrate || binding.PreviewingAlert || binding.PreviewingRest ||
                 binding.PreviewingDig || binding.PreviewingRun || binding.PlaybackActive ||
                 binding.PreviewingLord || binding.PreviewingBorder))
            {
                if (binding.PreviewingCelebrate) celebratePreviewActive = false;
                // A pooled renderer must return to its latest native sprite before its old
                // exact identity binding is discarded, including the rider's second layer.
                if (renderer != null && original != null)
                {
                    try { original(renderer, binding.File, binding.Image, binding.Colour,
                        binding.Alternate, binding.ChopFeet, binding.Transparency); }
                    catch (Exception ex) { LogFailure("visual removal", ex); }
                }
            }
            bindings.Remove(renderer);
        }

        /// <summary>
        /// Start a short, visual-only action on idle Hoplites and stock Pikemen. It never changes the
        /// native unit state, orders, animation counters or save data.
        /// </summary>
        internal static void PreviewHopliteCelebrate()
        {
            if (hoplites == null || artByFile[40] == null) return;
            foreach (Binding binding in bindings.Values) binding.HasPreviewSelection = false;
            celebratePreviewStarted = Time.realtimeSinceStartup;
            celebratePreviewActive = true;
            log?.LogInfo("Developer Cheer preview started for idle Hoplites and ordinary Pikemen.");
        }

        /// <summary>Stop the preview and repaint any held renderers from their native frames.</summary>
        internal static void CancelHopliteCelebratePreview()
        {
            celebratePreviewActive = false;
            try { RefreshCelebratePreview(); }
            catch (Exception ex) { FailCelebratePreview(ex); }
        }

        /// <summary>Repaint held poses when saved identities or the temporary victory phase change.</summary>
        // Hoplite R50 (9fd6e0f7): the dig slot comes from the unit's own dig state and native substep.
        private static bool TryDigSlot(int nativeSlot, bool exact, bool alternate,
            out int slot, Binding binding)
        {
            slot = -1;
            if (!exact || alternate || hoplites == null || binding == null ||
                nativeSlot < 482 || nativeSlot > 601) return false;
            if (!hoplites.TryReadDigCached(binding.UnitId, binding.Global,
                out int state, out _, out _, out int substep)) return false;
            return HopliteDigSequence.DenseSlot(nativeSlot, state, substep, exact, alternate, out slot);
        }

        // Hoplite R50: repaint renderers that show or may show the private dig track every frame.
        private static void RefreshDigTrack()
        {
            if (hopliteDigArt == null || hoplites == null) return;
            pendingRefresh.Clear(); staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key; Binding b = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!b.HasFrame || b.File != 40) continue;
                int native = b.Image - 1;
                if (b.PreviewingDig || b.WasHoplite && native >= 482 && native <= 601)
                    pendingRefresh.Add(new RefreshRequest(renderer, b));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest r in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(r.Renderer, r.File, r.Image, r.Colour,
                    r.Alternate, r.ChopFeet, r.Transparency); }
                catch (Exception ex) { LogFailure("private dig track", ex); }
            }
            pendingRefresh.Clear(); staleBindings.Clear();
        }

        internal static void Refresh()
        {
            // PERF-02b: one first-use texture upload per frame, then repaint renderers whose page is now realized.
            try { DeferredArt.Pump(); }
            catch (Exception ex) { if (loggedOnce.Add("error:first-use-art")) log?.LogError("Preview first-use art step failed: " + ex); }
            RepaintFirstUse();
            RefreshDigTrack();
            RefreshLords();
            RefreshBorderRiders();
            if (hoplites == null) return;
            try { RefreshCelebratePreview(); }
            catch (Exception ex) { FailCelebratePreview(ex); }
            try { RefreshAlertTrack(); }
            catch (Exception ex) { FailAlertTrack(ex); }
            try { RefreshRestTrack(); }
            catch (Exception ex) { FailRestTrack(ex); }
            try { RefreshRunTrack(); }
            catch (Exception ex) { hopliteRunArt = null; LogFailure("private run track", ex); }
            int revision = hoplites.Revision;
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
                    if (!binding.HasFrame || binding.File != 40) continue;
                    hoplites.ReadIdentityCached(binding.UnitId, out int global, out bool tagged);
                    if (binding.Global == global && binding.WasHoplite == tagged) continue;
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

        private static void RefreshBorderRiders()
        {
            if (borderRiders == null) return;
            int revision = borderRiders.Revision;
            if (revision == lastBorderRevision) return;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                try
                {
                    SpriteRenderer renderer = pair.Key;
                    Binding binding = pair.Value;
                    if (renderer == null) { staleBindings.Add(renderer); continue; }
                    if (!binding.HasFrame || (binding.File != 199 && binding.File != 194)) continue;
                    borderRiders.ReadIdentityCached(binding.UnitId, out int global, out bool tagged);
                    HorseCoat coat = tagged ? borderRiders.CoatFor(global) : HorseCoat.Bay;
                    if (binding.BorderGlobal != global || binding.WasBorder != tagged ||
                        (binding.File == 199 && borderHorseCoats != null && binding.BorderCoat != coat))
                        pendingRefresh.Add(new RefreshRequest(renderer, binding));
                }
                catch (Exception ex) { LogFailure("Border Rider identity refresh", ex); }
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
            {
                try
                {
                    SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                        request.Alternate, request.ChopFeet, request.Transparency);
                }
                catch (Exception ex) { LogFailure("Border Rider identity refresh", ex); }
            }
            pendingRefresh.Clear();
            staleBindings.Clear();
            lastBorderRevision = revision;
        }

        /// <summary>
        /// Repaint exact Lords after a profile or save choice changes. A small periodic sweep
        /// also resolves AI metadata that arrives after the native Lord creation callback.
        /// An unbound renderer is never eligible for this private atlas.
        /// </summary>
        private static void RefreshLords()
        {
            if (lords == null || lordArt == null) return;
            float now = Time.realtimeSinceStartup;
            int revision = lords.Revision;
            if (revision == lastLordRevision && now - lastLordSweepAt < 1.0f) return;
            lastLordSweepAt = now;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                try
                {
                    SpriteRenderer renderer = pair.Key;
                    Binding binding = pair.Value;
                    if (renderer == null) { staleBindings.Add(renderer); continue; }
                    if (!binding.HasFrame || !LordAppearanceData.IsLordGM(binding.File)) continue;
                    bool tagged = lords.TryReadCached(binding.UnitId, out uint global, out byte owner);
                    if (binding.LordGlobal != global || binding.LordOwner != owner || binding.WasLord != tagged)
                        pendingRefresh.Add(new RefreshRequest(renderer, binding));
                }
                catch (Exception ex) { LogFailure("Lord identity refresh", ex); }
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
            {
                try
                {
                    SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                        request.Alternate, request.ChopFeet, request.Transparency);
                }
                catch (Exception ex) { LogFailure("Lord visual refresh", ex); }
            }
            pendingRefresh.Clear();
            staleBindings.Clear();
            lastLordRevision = lords.Revision;
        }

        private static void FailCelebratePreview(Exception ex)
        {
            celebratePreviewActive = false;
            LogFailure("victory preview", ex);
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key;
                Binding binding = pair.Value;
                if (!binding.PreviewingCelebrate) continue;
                binding.PreviewingCelebrate = false;
                if (renderer == null || original == null) continue;
                try { original(renderer, binding.File, binding.Image, binding.Colour,
                    binding.Alternate, binding.ChopFeet, binding.Transparency); }
                catch (Exception restore) { LogFailure("victory preview native restore", restore); }
            }
        }

        private static bool IsStockPikemanCheerIdle(int nativeSlot) =>
            nativeSlot >= 192 && nativeSlot <= 253;

        private static bool TryStockPikemanCheerSlot(SpriteRenderer renderer, Binding binding,
            int nativeSlot, int update, out int slot, out int global)
        {
            slot = 0; global = 0;
            if (renderer == null || binding == null || hoplites == null || !binding.HasFrame ||
                binding.File != 40 || binding.WasHoplite || binding.Global <= 0 ||
                binding.Chimp == null || binding.Chimp.objectID != binding.UnitId || IsEditorCursor(renderer) ||
                !IsStockPikemanCheerIdle(nativeSlot) ||
                (binding.StockCheerGlobal != 0 && binding.StockCheerGlobal != binding.Global)) return false;
            int currentGlobal = binding.Global;
            if (!hoplites.TryReadStockCheerFacingCached(binding.UnitId, currentGlobal, out int facing) ||
                !HopliteCelebrateSequence.TrySlot(update, facing, out slot)) return false;
            global = currentGlobal;
            return true;
        }

        private static void TryDrawStockPikemanCheer(SpriteRenderer renderer, Binding binding,
            int file, int nativeSlot, bool alternateFrame)
        {
            if (!celebratePreviewActive || file != 40 || spriteLoader.instance == null) return;
            int update = (int)Math.Floor((Time.realtimeSinceStartup - celebratePreviewStarted) *
                HopliteCelebrateSequence.UpdatesPerSecond);
            if (!TryStockPikemanCheerSlot(renderer, binding, nativeSlot, update,
                out int stockCheerSlot, out int global)) return;
            Sprite native = spriteLoader.instance.GetGMSprite((GameGM)file, nativeSlot, alternateFrame);
            if (!ReferenceEquals(renderer.sprite, native)) return;
            Sprite victory = spriteLoader.instance.GetGMSprite((GameGM)file, stockCheerSlot, false);
            if (victory == null) return;
            renderer.sprite = SpriteArtwork.Resolve(renderer.color, victory);
            // ReadIdentity is refreshed on every native paint; keep the successful draw's
            // generation until the existing renderer binding is removed or replaced.
            binding.StockCheerGlobal = global;
            binding.PreviewingCelebrate = true;
        }

        private static void RefreshCelebratePreview()
        {
            if (hoplites == null) return;
            int update = celebratePreviewActive
                ? (int)Math.Floor((Time.realtimeSinceStartup - celebratePreviewStarted) *
                                  HopliteCelebrateSequence.UpdatesPerSecond) : -1;
            if (!HopliteCelebrateSequence.TrySlot(update, 0, out _)) celebratePreviewActive = false;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key;
                Binding binding = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!binding.HasFrame || binding.File != 40) continue;
                bool idle = IsStockPikemanCheerIdle(binding.Image - 1);
                bool selected = false;
                bool taggedEligible = celebratePreviewActive && idle && binding.WasHoplite &&
                    hoplites.TryReadIdlePreviewFacingCached(binding.UnitId, binding.Global, out _, out selected);
                bool stockEligible = celebratePreviewActive &&
                    TryStockPikemanCheerSlot(renderer, binding, binding.Image - 1, update, out _, out _);
                bool eligible = taggedEligible || stockEligible;
                // A selection, deletion, identity change or new order ends the whole audition.
                if (binding.HasPreviewSelection &&
                    (!eligible || binding.PreviewSelection != selected)) celebratePreviewActive = false;
                if ((celebratePreviewActive && eligible) || binding.PreviewingCelebrate)
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
            {
                try
                {
                    SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                        request.Alternate, request.ChopFeet, request.Transparency);
                }
                catch (Exception ex)
                {
                    FailCelebratePreview(ex);
                    break;
                }
            }
            pendingRefresh.Clear();
            staleBindings.Clear();
            if (!celebratePreviewActive)
                foreach (Binding binding in bindings.Values) binding.HasPreviewSelection = false;
        }

        /// <summary>
        /// Advance only exact-tagged idle Hoplites on the optional private B4 clock. Calling the
        /// public sprite mapper replays the latest native request, then our detour selects the
        /// current private frame; no unit state, movement or save data is changed.
        /// </summary>
        private static void RefreshAlertTrack()
        {
            if (hopliteAlertArt == null || hoplites == null) return;
            float now = Time.realtimeSinceStartup;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key;
                Binding binding = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!binding.HasFrame || binding.File != 40)
                { binding.PreviewingAlert = false; binding.AlertStarted = false; continue; }
                int nativeSlot = binding.Image - 1;
                bool idle = HopliteAlertSequence.IsNativeIdleSlot(nativeSlot);
                int facing = 0;
                bool eligible = idle && binding.WasHoplite &&
                    hoplites.TryReadIdlePreviewFacingCached(binding.UnitId, binding.Global, out facing, out _);
                if (!eligible)
                {
                    if (binding.PreviewingAlert) pendingRefresh.Add(new RefreshRequest(renderer, binding));
                    binding.PreviewingAlert = false;
                    binding.AlertStarted = false;
                    continue;
                }
                if (binding.PreviewingCelebrate) continue;
                if (!binding.AlertStarted) { binding.AlertStarted = true; binding.AlertStartedAt = now; }
                int update = (int)Math.Floor(Math.Max(0.0, now - binding.AlertStartedAt) *
                                             HopliteAlertSequence.UpdatesPerSecond);
                if (!HopliteAlertSequence.TrySlot(update, facing, out int slot)) continue;
                if (!binding.PreviewingAlert || binding.AlertSlot != slot)
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
                SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                    request.Alternate, request.ChopFeet, request.Transparency);
            pendingRefresh.Clear();
            staleBindings.Clear();
        }

        private static void FailAlertTrack(Exception ex)
        {
            hopliteAlertArt = null;
            LogFailure("private alert track", ex);
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (!binding.PreviewingAlert) continue;
                binding.PreviewingAlert = false;
                binding.AlertStarted = false;
                if (pair.Key == null || original == null) continue;
                try { original(pair.Key, binding.File, binding.Image, binding.Colour,
                    binding.Alternate, binding.ChopFeet, binding.Transparency); }
                catch (Exception restore) { LogFailure("alert native restore", restore); }
            }
        }

        /// <summary>
        /// Native Pikeman rest art has no direction variants. Repaint a tagged
        /// Hoplite when its live direction changes even if the native sit phase
        /// did not advance; retain the native phase and all game timing.
        /// </summary>
        private static void RefreshRestTrack()
        {
            if (hopliteRestArt == null || hoplites == null) return;
            pendingRefresh.Clear();
            staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key;
                Binding binding = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!binding.HasFrame || binding.File != 40) continue;
                int facing = 0;
                int slot = -1;
                bool eligible = binding.WasHoplite && !binding.PreviewingCelebrate &&
                    hoplites.TryReadRestPreviewFacingCached(binding.UnitId, binding.Global, out facing) &&
                    HopliteRestSequence.TrySlot(binding.Image - 1, facing, true, false, out slot);
                if (!eligible)
                {
                    if (binding.PreviewingRest) pendingRefresh.Add(new RefreshRequest(renderer, binding));
                    continue;
                }
                if (!binding.PreviewingRest || binding.RestSlot != slot)
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
                SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                    request.Alternate, request.ChopFeet, request.Transparency);
            pendingRefresh.Clear();
            staleBindings.Clear();
        }

        private static bool TryHoplitePlayback(Binding binding, out int slot, out int kind)
        {
            slot = -1; kind = 0;
            if (!binding.WasHoplite || binding.PreviewingCelebrate)
            { binding.Travel.Reset(); return false; }
            int native = binding.Image - 1;
            HopliteTravelSample sample = default;
            bool travel = native >= 0 && native <= 127 &&
                hoplites.TryReadTravelCached(binding.UnitId, binding.Global, out sample);
            if (binding.Travel.TrySlot(native, travel, sample, out slot, out bool run))
            { kind = run ? 1 : 0; return true; }
            if (hopliteAppearances?.ForGlobal(binding.Global).Combat != null &&
                CombatRoute != null && CombatRoute.TryPlaybackCached(binding.UnitId, binding.Global, out slot))
            { kind = 4; return true; }
            if (hopliteAppearances?.ForGlobal(binding.Global).Attack != null &&
                hoplites.TryReadAttackCached(binding.UnitId, binding.Global, out int state, out int attackVariant,
                    out int attackCounter, out int substep) &&
                HopliteAttackSequence.TrySlot(native, state, attackVariant, attackCounter, substep, out slot))
            {
                kind = 3;
                int style = slot / (HopliteAttackSequence.Phases * HopliteAttackSequence.Facings * HopliteAttackSequence.Pitches);
                if (loggedOnce.Add("hoplite-attack-style:" + state + ":" + style))
                    log.LogInfo("Hoplite attack playback: state=" + state + ", style=" +
                        (style == 0 ? "underarm" : style == 1 ? "higher" : "overhand") + "; native clock drives intermediate poses.");
                return true;
            }
            if (hoplites.TryReadMeleeCached(binding.UnitId, binding.Global, out int variant, out int counter) &&
                HopliteMeleeSequence.TrySlot(native, variant, counter, out slot))
            { kind = 2; return true; }
            return false;
        }

        private static void RefreshRunTrack()
        {
            if (hopliteRunArt == null || hoplites == null) return;
            pendingRefresh.Clear(); staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key; Binding binding = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!binding.HasFrame || binding.File != 40) continue;
                bool eligible = TryHoplitePlayback(binding, out int slot, out int kind);
                if (eligible ? !binding.PlaybackActive || binding.RunSlot != slot || binding.PlaybackKind != kind : binding.PlaybackActive)
                    pendingRefresh.Add(new RefreshRequest(renderer, binding));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest request in pendingRefresh)
                SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image, request.Colour,
                    request.Alternate, request.ChopFeet, request.Transparency);
            pendingRefresh.Clear(); staleBindings.Clear();
        }

        private static void FailRestTrack(Exception ex)
        {
            hopliteRestArt = null;
            LogFailure("private rest track", ex);
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (!binding.PreviewingRest) continue;
                binding.PreviewingRest = false;
                if (pair.Key == null || original == null) continue;
                try { original(pair.Key, binding.File, binding.Image, binding.Colour,
                    binding.Alternate, binding.ChopFeet, binding.Transparency); }
                catch (Exception restore) { LogFailure("rest native restore", restore); }
            }
        }

        private static bool IsEditorCursor(SpriteRenderer renderer)
        {
            // #2: the troop placement preview is a pixie, not a cursor (EditorPixie).
            if (EditorPixie.Is(renderer)) return true;
            GameMap map = GameMap.instance;
            if (map == null || cursorField == null) return false;
            if (cursorField.GetValue(map) is GameObject first && first != null &&
                first.GetComponent<SpriteRenderer>() == renderer) return true;
            return secondCursorField != null && secondCursorField.GetValue(map) is GameObject second &&
                second != null && second.GetComponent<SpriteRenderer>() == renderer;
        }

        internal static void ReleaseHopliteGhost()
        {
            SpriteRenderer renderer = ghostRenderer;
            Sprite sprite = ghostNativeSprite;
            Material material = ghostNativeMaterial;
            ForgetHopliteGhost();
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

        private static void ForgetHopliteGhost()
        {
            ghostRenderer = null;
            ghostNativeSprite = null;
            ghostNativeMaterial = null;
        }

        /// <summary>The editor's two Horse Archer cursor layers must both return to stock on disarm.</summary>
        internal static void ReleaseBorderRiderGhost()
        {
            if (borderGhosts.Count == 0) return;
            var restore = new List<KeyValuePair<SpriteRenderer, GhostOriginal>>(borderGhosts);
            borderGhosts.Clear();
            foreach (KeyValuePair<SpriteRenderer, GhostOriginal> pair in restore)
            {
                if (pair.Key == null) continue;
                try
                {
                    SpriteRenderer restored = pair.Key;
                    Sprite original = pair.Value.Sprite;
                    restored.sprite = SpriteArtwork.Resolve(restored.color, original);
                    Renderer layer = pair.Key;
                    layer.sharedMaterial = pair.Value.Material;
                    StandingPreview.Apply((SpriteRenderer)layer);
                }
                catch (Exception ex) { LogFailure("Border Rider editor ghost release", ex); }
            }
        }

        private static void LogFailure(string operation, Exception ex)
        {
            if (loggedOnce.Add("failure:" + operation))
                log?.LogError("Preview " + operation + " failed; stock art is kept: " + ex);
        }

        private static void SetBodySpriteHook(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency)
        {
            original(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
            bool privateLord = LordAppearanceData.IsLordGM(file) && lords != null && lordArt != null;
            FileArt art = privateLord ? lordArt :
                (uint)file < (uint)artByFile.Length ? artByFile[file] : null;
            if (renderer != null && bindings.TryGetValue(renderer, out Binding previous))
            {
                // Record *every* native paint, even when this file is not covered by the
                // preview. Otherwise the private idle clock can replay a stale GM 40 request
                // onto a renderer that the game has already reused for another sprite file.
                previous.File = file; previous.Image = image; previous.Colour = colour;
                previous.Alternate = alternateFrame; previous.ChopFeet = chopFeet;
                previous.Transparency = transparency; previous.HasFrame = true;
                previous.PreviewingCelebrate = false;
                previous.PreviewingRest = false;
                previous.PreviewingDig = false;
                previous.PreviewingLadder = false;
                previous.PreviewingLord = false;
                previous.PreviewingBorder = false;
                if (file != 40 || art?.Unit.Name != "Hoplite")
                { previous.PreviewingAlert = false; previous.AlertStarted = false; }
            }
            if (bindings.TryGetValue(renderer, out Binding runBinding))
            { runBinding.PreviewingRun = false; runBinding.PlaybackActive = false; }
            // Native just repainted this renderer. Its previous Hoplite ghost ownership is gone,
            // even if the new request is for another sprite file.
            if (ReferenceEquals(ghostRenderer, renderer)) ForgetHopliteGhost();
            if (!ReferenceEquals(renderer, null)) borderGhosts.Remove(renderer);
            if (art == null || renderer == null) return;
            long coveredStart = FramePhases.Stamp(); // PERF-02c: this paint's share of the frame's covered-hook time
            try
            {
                bool ghost = false;
                HorseCoat chosenBorderCoat = HorseCoat.Bay;
                if (privateLord)
                {
                    if (!bindings.TryGetValue(renderer, out Binding binding)) return;
                    binding.WasLord = lords.TryReadCached(binding.UnitId,
                        out binding.LordGlobal, out binding.LordOwner);
                    if (!binding.WasLord) return;
                }
                else if (art.Unit.Name == "Hoplite")
                {
                    ghost = IsEditorCursor(renderer);
                    if (ghost)
                    {
                        // The cursor has no unit ID; the exact button-owned tool is its identity.
                        // If the game switches between its two cursor renderers, restore the old
                        // one immediately so a pooled renderer never keeps Hoplite art.
                        if (ghostRenderer != null) ReleaseHopliteGhost();
                        bindings.Remove(renderer); // a cursor cannot retain a pooled unit identity
                        if (hoplites == null || !hoplites.IsArmed) return;
                    }
                    else
                    {
                        if (!bindings.TryGetValue(renderer, out Binding binding) || hoplites == null) return;
                        int priorGlobal = binding.Global;
                        bool priorTag = binding.WasHoplite;
                        hoplites.ReadIdentityCached(binding.UnitId, out binding.Global, out binding.WasHoplite);
                        if (binding.Global != priorGlobal || binding.WasHoplite != priorTag)
                        { binding.AlertStarted = false; binding.PreviewingAlert = false;
                            binding.Travel.Reset(); binding.PlaybackActive = binding.PreviewingRun = false; }
                        if (!binding.WasHoplite)
                        {
                            // The dev-only Cheer includes ordinary Pikemen beside Hoplites. No
                            // identity or AI state is touched; their own native victory art is
                            // shown over their idle request for the same brief interval.
                            TryDrawStockPikemanCheer(renderer, binding, file, image - 1, alternateFrame);
                            return;
                        }
                    }
                }
                else if (art.Unit.Name == "BorderRider")
                {
                    ghost = IsEditorCursor(renderer);
                    if (ghost)
                    {
                        bindings.Remove(renderer);
                        if (borderRiders == null || !borderRiders.IsArmed) return;
                    }
                    else
                    {
                        if (!bindings.TryGetValue(renderer, out Binding binding) || borderRiders == null) return;
                        borderRiders.ReadIdentityCached(binding.UnitId, out binding.BorderGlobal, out binding.WasBorder);
                        if (!binding.WasBorder) return;
                    }
                    if (file == 199 && borderHorseCoats != null)
                    {
                        chosenBorderCoat = ghost ? HorseCoat.Bay : borderRiders.CoatFor(bindings[renderer].BorderGlobal);
                        art = borderHorseCoats[(int)chosenBorderCoat];
                    }
                }
                HopliteAppearanceTracks appearance = null;
                if (art.Unit.Name == "Hoplite" && hopliteAppearances != null)
                {
                    appearance = ghost ? hopliteAppearances.Default : hopliteAppearances.ForGlobal(bindings[renderer].Global);
                    art = appearance.Main;
                }
                FileArt alertTrack = appearance?.Alert ?? hopliteAlertArt;
                FileArt restTrack = appearance?.Rest ?? hopliteRestArt;
                FileArt digTrack = appearance?.Dig ?? hopliteDigArt;
                FileArt ladderTrack = appearance?.Ladder ?? hopliteLadderArt;
                FileArt runTrack = appearance?.Run ?? hopliteRunArt;
                // Every carrier file the preview covers maps image to slot image - 1
                // (SpriteMapping.getBodyImage, the image - 1 branch).
                SpriteSlotSelection slots = new SpriteSlotSelection(image);
                if (ghost)
                {
                    if (!EditorGhostFrame.TryIdleSlot(art.Unit.Name, file, out int idleSlot)) return;
                    slots = slots.WithArtSlot(idleSlot);
                }
                bool previewCelebrate = false;
                bool previewAlert = false;
                bool previewRest = false;
                bool previewDig = false;
                bool previewLadder = false;
                bool selected = false;
                if (!ghost && art.Unit.Name == "Hoplite" && celebratePreviewActive &&
                    slots.ArtSlot >= 192 && slots.ArtSlot <= 253 &&
                    bindings.TryGetValue(renderer, out Binding candidate) && candidate.WasHoplite &&
                    hoplites.TryReadIdlePreviewFacingCached(candidate.UnitId, candidate.Global, out int facing,
                        out selected) &&
                    (!candidate.HasPreviewSelection || candidate.PreviewSelection == selected))
                {
                    int update = (int)Math.Floor((Time.realtimeSinceStartup - celebratePreviewStarted) *
                                                 HopliteCelebrateSequence.UpdatesPerSecond);
                    if (HopliteCelebrateSequence.TrySlot(update, facing, out int celebrateSlot))
                    {
                        slots = slots.WithArtSlot(celebrateSlot);
                        previewCelebrate = true;
                    }
                }
                if (slots.ArtSlot < 0 || slots.ArtSlot >= art.Normal.Length) return;
                FrameArt frame = (!ghost && alternateFrame ? art.Alternate[slots.ArtSlot] : null) ??
                                 art.Normal[slots.ArtSlot];
                if (!ghost && art.Unit.Name == "Hoplite" && bindings.TryGetValue(renderer, out Binding alertBinding))
                {
                    if (previewCelebrate || !HopliteAlertSequence.IsNativeIdleSlot(slots.ArtSlot))
                    { alertBinding.PreviewingAlert = false; alertBinding.AlertStarted = false; }
                    else if (hopliteAlertArt != null && alertBinding.WasHoplite &&
                             hoplites.TryReadIdlePreviewFacingCached(alertBinding.UnitId, alertBinding.Global,
                                 out int alertFacing, out _))
                    {
                        float now = Time.realtimeSinceStartup;
                        if (!alertBinding.AlertStarted)
                        { alertBinding.AlertStarted = true; alertBinding.AlertStartedAt = now; }
                        int update = (int)Math.Floor(Math.Max(0.0, now - alertBinding.AlertStartedAt) *
                                                     HopliteAlertSequence.UpdatesPerSecond);
                        if (HopliteAlertSequence.TrySlot(update, alertFacing, out int alertSlot))
                        {
                            frame = alertTrack.Normal[alertSlot];
                            previewAlert = frame != null;
                            alertBinding.AlertSlot = alertSlot;
                        }
                    }
                    else { alertBinding.PreviewingAlert = false; alertBinding.AlertStarted = false; }
                }
                if (!ghost && art.Unit.Name == "Hoplite" && hopliteRestArt != null &&
                    bindings.TryGetValue(renderer, out Binding restBinding) &&
                    restBinding.WasHoplite &&
                    hoplites.TryReadRestPreviewFacingCached(restBinding.UnitId, restBinding.Global,
                        out int restFacing) &&
                    HopliteRestSequence.TrySlot(slots.NativeSlot, restFacing,
                        true, previewCelebrate, out int restSlot))
                {
                    FrameArt restFrame = restTrack.Normal[restSlot];
                    if (restFrame != null)
                    { frame = restFrame; previewRest = true; restBinding.RestSlot = restSlot; }
                }
                if (!ghost && file == 40 && art.Unit.Name == "Hoplite" && hopliteDigArt != null &&
                    bindings.TryGetValue(renderer, out Binding digBinding) &&
                    TryDigSlot(slots.NativeSlot, digBinding.WasHoplite,
                        alternateFrame, out int digSlot, digBinding))
                {
                    FrameArt digFrame = digTrack.Normal[digSlot];
                    if (digFrame != null) { frame = digFrame; previewDig = true; }
                }
                if (!ghost && file == 40 && art.Unit.Name == "Hoplite" &&
                    hopliteLadderArt != null && hopliteLadderRoute != null &&
                    bindings.TryGetValue(renderer, out Binding ladderBinding) &&
                    ladderBinding.WasHoplite && !alternateFrame &&
                    hopliteLadderRoute.TryPrivateSlot(ladderBinding.UnitId, ladderBinding.Global,
                        image, out int ladderSlot))
                {
                    FrameArt ladderFrame = ladderTrack.Normal[ladderSlot];
                    if (ladderFrame != null)
                    { frame = ladderFrame; previewLadder = true; }
                }
                if (!ghost && file == 40 && art.Unit.Name == "Hoplite" &&
                    bindings.TryGetValue(renderer, out Binding moving))
                {
                    moving.PlaybackActive = false; moving.PreviewingRun = false;
                    if (TryHoplitePlayback(moving, out int playbackSlot, out int kind))
                    {
                        FileArt track = kind == 4 ? appearance?.Combat : kind == 3 ? appearance?.Attack : kind == 1 ? runTrack : art;
                        FrameArt playback = track?.Normal[playbackSlot];
                        if (kind == 0 && alternateFrame && track?.Alternate[playbackSlot] != null)
                            playback = track.Alternate[playbackSlot];
                        if (playback != null)
                        { frame = playback; moving.PlaybackActive = true; moving.PlaybackKind = kind;
                            moving.PreviewingRun = kind == 1; moving.RunSlot = playbackSlot; }
                    }
                }
                if (frame == null)
                {
                    if (missingSlotLogs < MissingSlotLogLimit &&
                        loggedOnce.Add($"missing:{file}:{slots.ArtSlot}"))
                    {
                        missingSlotLogs++;
                        log.LogInfo($"{art.Unit.Name}: no preview frame for {art.File.Name} slot {slots.ArtSlot}; the stock frame is shown.");
                    }
                    return;
                }
                if (spriteLoader.instance != null)
                {
                    Sprite stock = spriteLoader.instance.GetGMSprite((GameGM)file,
                        slots.NativeSlot, alternateFrame);
                    if (!ReferenceEquals(renderer.sprite, stock))
                    {
                        if (loggedOnce.Add($"conflict:{file}"))
                            log.LogWarning($"{art.Unit.Name}: another mod already changed a {art.File.Name} sprite; that result is left alone.");
                        return;
                    }
                }
                // Deferred art (0fcff847): an undecodable page keeps the native frame.
                if (!DeferredArt.IsUsable(frame)) return;
                // PERF-02b: a unit or cursor that has not shown preview art yet keeps its native frame for the few frames its
                // page needs (background read, one upload per frame); units already drawn stay synchronous.
                bindings.TryGetValue(renderer, out Binding shownBinding);
                // PERF-02d: the editor cursor never waits; its pages are realized when the editor menu opens and otherwise
                // synchronously here as before PERF-02b.
                if (!ghost && shownBinding != null && !shownBinding.ArtShown && !DeferredArt.TryReady(frame))
                {
                    firstUseWaiting[renderer] = new FirstUsePaint(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
                    return;
                }
                if (shownBinding != null) shownBinding.ArtShown = true;
                if (ghost)
                {
                    if (art.Unit.Name == "BorderRider")
                        borderGhosts[renderer] = new GhostOriginal(renderer.sprite, renderer.sharedMaterial);
                    else
                    {
                        ghostRenderer = renderer;
                        ghostNativeSprite = renderer.sprite;
                        ghostNativeMaterial = renderer.sharedMaterial;
                    }
                }
                Sprite drawn = frame.Sprite;
                renderer.sprite = SpriteArtwork.Resolve(renderer.color, drawn);
                renderer.sharedMaterial = frame.ChopMaterials[chopFeet > 0 ? Math.Min(6, chopFeet / 4) : 0];
                StandingPreview.Apply(renderer);
                if (previewCelebrate && bindings.TryGetValue(renderer, out Binding previewBinding))
                {
                    if (!previewBinding.HasPreviewSelection)
                    {
                        previewBinding.HasPreviewSelection = true;
                        previewBinding.PreviewSelection = selected;
                    }
                    previewBinding.PreviewingCelebrate = true;
                }
                if (previewAlert && bindings.TryGetValue(renderer, out Binding alertPreviewBinding))
                    alertPreviewBinding.PreviewingAlert = true;
                if (previewRest && bindings.TryGetValue(renderer, out Binding restPreviewBinding))
                    restPreviewBinding.PreviewingRest = true;
                if (previewDig && bindings.TryGetValue(renderer, out Binding digPreviewBinding))
                    digPreviewBinding.PreviewingDig = true;
                if (previewLadder && bindings.TryGetValue(renderer, out Binding ladderPreviewBinding))
                    ladderPreviewBinding.PreviewingLadder = true;
                if (privateLord && bindings.TryGetValue(renderer, out Binding lordBinding))
                    lordBinding.PreviewingLord = true;
                if (art.Unit.Name == "BorderRider" && bindings.TryGetValue(renderer, out Binding borderBinding))
                {
                    borderBinding.PreviewingBorder = true;
                    if (file == 199) borderBinding.BorderCoat = chosenBorderCoat;
                }
                if (loggedOnce.Add($"applied:{file}"))
                    log.LogInfo($"{art.Unit.Name}: first preview frame drawn over the {art.Unit.Carrier} " +
                        $"({art.File.Name} native slot {slots.NativeSlot}, art slot {slots.ArtSlot}{(ghost ? ", editor cursor idle" : "")}).");
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add($"error:{file}:{ex.GetType().Name}"))
                    log.LogError($"{art.Unit.Name}: preview frame failed, stock frame kept: {ex}");
            }
            finally { FramePhases.AddCovered(coveredStart); }
        }

        // PERF-02b (Preview 0.1.18.4): renderers that kept their native frame while a first-use page realized; repainted from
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
                // An untracked renderer is replayed only while it is still an editor cursor (never a pooled renderer the
                // game has since given to another unit).
                else if (pair.Key == null || !IsEditorCursor(pair.Key)) continue;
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

        private sealed class Binding
        {
            // PERF-02b: this renderer has shown preview art at least once (later first-use pages realize synchronously).
            internal bool ArtShown;
            internal readonly HopliteTravelSequence Travel = new HopliteTravelSequence();
            internal bool PlaybackActive;
            internal int PlaybackKind;
            internal bool PreviewingRun;
            internal int RunSlot;
            internal int UnitId, Global, File, Image, Colour, ChopFeet, Transparency, StockCheerGlobal;
            internal Chimp Chimp;
            internal bool Alternate, WasHoplite, HasFrame, PreviewingCelebrate;
            internal uint LordGlobal;
            internal byte LordOwner;
            internal bool WasLord, PreviewingLord;
            internal int BorderGlobal;
            internal HorseCoat BorderCoat;
            internal bool WasBorder, PreviewingBorder;
            internal bool HasPreviewSelection, PreviewSelection;
            internal bool PreviewingAlert, AlertStarted, PreviewingRest, PreviewingDig, PreviewingLadder;
            internal int AlertSlot, RestSlot;
            internal float AlertStartedAt;
        }

        private sealed class GhostOriginal
        {
            internal readonly Sprite Sprite;
            internal readonly Material Material;
            internal GhostOriginal(Sprite sprite, Material material)
            { Sprite = sprite; Material = material; }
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
