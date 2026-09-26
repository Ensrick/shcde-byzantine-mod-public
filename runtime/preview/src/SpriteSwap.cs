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
using UnityEngine;
using GameGM = Enums.GM;

namespace ByzantinePreview
{
    /// <summary>
    /// After the game's own SpriteMapping.SetBodySprite, draw the preview frame for the same slot.
    /// Hoplites additionally require a renderer bound to an exact, editor-tagged Pikeman global ID.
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
        private static readonly List<SpriteRenderer> staleBindings = new List<SpriteRenderer>();
        private static readonly List<RefreshRequest> pendingRefresh = new List<RefreshRequest>();
        private static readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private static readonly FieldInfo cursorField = typeof(GameMap).GetField("mouseCursorGO", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo secondCursorField = typeof(GameMap).GetField("mouseCursorGO2", BindingFlags.Instance | BindingFlags.NonPublic);
        private static ManualLogSource log;
        private static HoplitePlacement hoplites;
        private static Hook hook;
        private static SetBodySpriteDelegate original;
        private static int missingSlotLogs, lastRefreshRevision = -1;
        private static SpriteRenderer ghostRenderer;
        private static Sprite ghostNativeSprite;
        private static Material ghostNativeMaterial;
        private static bool celebratePreviewActive;
        private static float celebratePreviewStarted;

        /// <summary>True when preview art for one of the unit's files is installed in the hook.</summary>
        internal static bool Covers(PreviewUnit unit)
        {
            foreach (CarrierFile file in unit.Files)
                if (file.Gm >= 0 && file.Gm < artByFile.Length && artByFile[file.Gm]?.Unit == unit) return true;
            return false;
        }

        internal static void Install(ManualLogSource logSource, IEnumerable<FileArt> files, HoplitePlacement placement)
        {
            if (hook != null) throw new InvalidOperationException("The preview hook is already installed.");
            try
            {
            log = logSource;
            hoplites = placement;
            foreach (FileArt art in files)
            {
                if (art.File.Gm < 0 || art.File.Gm >= artByFile.Length)
                    throw new ArgumentOutOfRangeException(nameof(files), $"GM {art.File.Gm} is outside the hook's table.");
                artByFile[art.File.Gm] = art;
            }
            MethodInfo method = typeof(SpriteMapping).GetMethod(nameof(SpriteMapping.SetBodySprite),
                BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(SpriteRenderer), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(int), typeof(int) }, null)
                ?? throw new MissingMethodException(nameof(SpriteMapping), nameof(SpriteMapping.SetBodySprite));
            hook = new Hook(method, (SetBodySpriteDelegate)SetBodySpriteHook);
            original = hook.GenerateTrampoline<SetBodySpriteDelegate>();
            if (hoplites != null)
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
                        if (chimp == null || chimp.objectID <= 0 || chimp.sprRenderer == null) return;
                        if (!bindings.TryGetValue(chimp.sprRenderer, out Binding binding) || binding.UnitId != chimp.objectID)
                            bindings[chimp.sprRenderer] = binding = new Binding { UnitId = chimp.objectID };
                        if (chimp.file1 != 40) return;
                        hoplites.ReadIdentity(binding.UnitId, out int global, out bool tagged);
                        if (binding.Global != global || binding.WasHoplite != tagged || !binding.HasFrame)
                            SpriteMapping.SetBodySprite(chimp.sprRenderer, chimp.file1, chimp.image1, chimp.colour1,
                                chimp.altFrame1Set, chimp.chopFeet, chimp.transparency);
                    }
                    catch (Exception ex) { LogFailure("visual interpolation", ex); }
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(args =>
                {
                    SpriteRenderer renderer = args?.Chimp?.sprRenderer;
                    if (ReferenceEquals(renderer, null)) return;
                    if (bindings.TryGetValue(renderer, out Binding binding) && binding.PreviewingCelebrate)
                    {
                        celebratePreviewActive = false;
                        // The renderer may be pooled for an ordinary Pikeman. Restore its native
                        // frame before its old exact Hoplite binding is discarded.
                        if (renderer != null && original != null)
                        {
                            try { original(renderer, binding.File, binding.Image, binding.Colour,
                                binding.Alternate, binding.ChopFeet, binding.Transparency); }
                            catch (Exception ex) { LogFailure("victory preview visual removal", ex); }
                        }
                    }
                    bindings.Remove(renderer);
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
                celebratePreviewActive = false;
                Array.Clear(artByFile, 0, artByFile.Length);
                bindings.Clear();
                throw;
            }
        }

        /// <summary>
        /// Start a short, visual-only action on idle exact-tagged Hoplites. It never changes the
        /// native unit state, orders, animation counters or save data.
        /// </summary>
        internal static void PreviewHopliteCelebrate()
        {
            if (hoplites == null || artByFile[40] == null) return;
            foreach (Binding binding in bindings.Values) binding.HasPreviewSelection = false;
            celebratePreviewStarted = Time.realtimeSinceStartup;
            celebratePreviewActive = true;
            log?.LogInfo("Hoplite victory visual preview started for idle tagged Hoplites.");
        }

        /// <summary>Stop the preview and repaint any held renderers from their native frames.</summary>
        internal static void CancelHopliteCelebratePreview()
        {
            celebratePreviewActive = false;
            try { RefreshCelebratePreview(); }
            catch (Exception ex) { FailCelebratePreview(ex); }
        }

        /// <summary>Repaint held poses when saved identities or the temporary victory phase change.</summary>
        internal static void Refresh()
        {
            if (hoplites == null) return;
            try { RefreshCelebratePreview(); }
            catch (Exception ex) { FailCelebratePreview(ex); }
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
                    hoplites.ReadIdentity(binding.UnitId, out int global, out bool tagged);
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
                bool idle = binding.Image - 1 >= 192 && binding.Image - 1 <= 253;
                bool selected = false;
                bool eligible = celebratePreviewActive && idle && binding.WasHoplite &&
                    hoplites.TryReadIdlePreviewFacing(binding.UnitId, binding.Global, out _, out selected);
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

        private static bool IsEditorCursor(SpriteRenderer renderer)
        {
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
                try { renderer.sprite = sprite; renderer.sharedMaterial = material; }
                catch (Exception ex) { LogFailure("editor ghost release", ex); }
            }
        }

        private static void ForgetHopliteGhost()
        {
            ghostRenderer = null;
            ghostNativeSprite = null;
            ghostNativeMaterial = null;
        }

        private static void LogFailure(string operation, Exception ex)
        {
            if (loggedOnce.Add("failure:" + operation))
                log?.LogError("Hoplite " + operation + " failed; stock art is kept: " + ex);
        }

        private static void SetBodySpriteHook(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency)
        {
            original(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
            if (renderer != null && bindings.TryGetValue(renderer, out Binding previous))
                previous.PreviewingCelebrate = false;
            // Native just repainted this renderer. Its previous Hoplite ghost ownership is gone,
            // even if the new request is for another sprite file.
            if (ReferenceEquals(ghostRenderer, renderer)) ForgetHopliteGhost();
            if ((uint)file >= (uint)artByFile.Length) return;
            FileArt art = artByFile[file];
            if (art == null || renderer == null) return;
            try
            {
                bool ghost = false;
                if (art.Unit.Name == "Hoplite")
                {
                    ghost = IsEditorCursor(renderer);
                    if (ghost)
                    {
                        // The cursor has no unit ID; the exact button-owned tool is its identity.
                        // If the game switches between its two cursor renderers, restore the old
                        // one immediately so a pooled renderer never keeps Hoplite art.
                        if (ghostRenderer != null) ReleaseHopliteGhost();
                        if (hoplites == null || !hoplites.IsArmed) return;
                        bindings.Remove(renderer); // pooled cursor must not inherit a unit binding
                    }
                    else
                    {
                        if (!bindings.TryGetValue(renderer, out Binding binding) || hoplites == null) return;
                        binding.File = file; binding.Image = image; binding.Colour = colour;
                        binding.Alternate = alternateFrame; binding.ChopFeet = chopFeet;
                        binding.Transparency = transparency; binding.HasFrame = true;
                        hoplites.ReadIdentity(binding.UnitId, out binding.Global, out binding.WasHoplite);
                        if (!binding.WasHoplite) return;
                    }
                }
                // Every carrier file the preview covers maps image to slot image - 1
                // (SpriteMapping.getBodyImage, the image - 1 branch).
                int slot = image - 1;
                bool previewCelebrate = false;
                bool selected = false;
                if (!ghost && art.Unit.Name == "Hoplite" && celebratePreviewActive &&
                    slot >= 192 && slot <= 253 &&
                    bindings.TryGetValue(renderer, out Binding candidate) && candidate.WasHoplite &&
                    hoplites.TryReadIdlePreviewFacing(candidate.UnitId, candidate.Global, out int facing,
                        out selected) &&
                    (!candidate.HasPreviewSelection || candidate.PreviewSelection == selected))
                {
                    int update = (int)Math.Floor((Time.realtimeSinceStartup - celebratePreviewStarted) *
                                                 HopliteCelebrateSequence.UpdatesPerSecond);
                    if (HopliteCelebrateSequence.TrySlot(update, facing, out int celebrateSlot))
                    {
                        slot = celebrateSlot;
                        previewCelebrate = true;
                    }
                }
                if (slot < 0 || slot >= art.Normal.Length) return;
                FrameArt frame = (alternateFrame ? art.Alternate[slot] : null) ?? art.Normal[slot];
                if (frame == null)
                {
                    if (missingSlotLogs < MissingSlotLogLimit && loggedOnce.Add($"missing:{file}:{slot}"))
                    {
                        missingSlotLogs++;
                        log.LogInfo($"{art.Unit.Name}: no preview frame for {art.File.Name} slot {slot}; the stock frame is shown.");
                    }
                    return;
                }
                if (spriteLoader.instance != null)
                {
                    Sprite stock = spriteLoader.instance.GetGMSprite((GameGM)file, slot, alternateFrame);
                    if (!ReferenceEquals(renderer.sprite, stock))
                    {
                        if (loggedOnce.Add($"conflict:{file}"))
                            log.LogWarning($"{art.Unit.Name}: another mod already changed a {art.File.Name} sprite; that result is left alone.");
                        return;
                    }
                }
                if (ghost)
                {
                    ghostRenderer = renderer;
                    ghostNativeSprite = renderer.sprite;
                    ghostNativeMaterial = renderer.sharedMaterial;
                }
                renderer.sprite = frame.Sprite;
                renderer.sharedMaterial = frame.ChopMaterials[chopFeet > 0 ? Math.Min(6, chopFeet / 4) : 0];
                if (previewCelebrate && bindings.TryGetValue(renderer, out Binding previewBinding))
                {
                    if (!previewBinding.HasPreviewSelection)
                    {
                        previewBinding.HasPreviewSelection = true;
                        previewBinding.PreviewSelection = selected;
                    }
                    previewBinding.PreviewingCelebrate = true;
                }
                if (loggedOnce.Add($"applied:{file}"))
                    log.LogInfo($"{art.Unit.Name}: first preview frame drawn over the {art.Unit.Carrier} ({art.File.Name} slot {slot}).");
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add($"error:{file}:{ex.GetType().Name}"))
                    log.LogError($"{art.Unit.Name}: preview frame failed, stock frame kept: {ex}");
            }
        }

        private sealed class Binding
        {
            internal int UnitId, Global, File, Image, Colour, ChopFeet, Transparency;
            internal bool Alternate, WasHoplite, HasFrame, PreviewingCelebrate;
            internal bool HasPreviewSelection, PreviewSelection;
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
