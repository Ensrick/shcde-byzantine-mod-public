using BepInEx.Bootstrap;
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace ByzantineIconBearer
{
    // Read-only bridge to the installed owner's exact IDs and existing loaded sprites.
    // Do not enumerate untagged carriers, change the owner's save payload, or patch its DLL.
    internal sealed class IdentityAdapter
    {
        private const BindingFlags Hidden = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
        private FieldInfo placementField, bindingsField, artField;
        private object placement;
        private MethodInfo read;
        private PropertyInfo ready, key;
        private PropertyInfo normal, alternate, sprite, materials;
        private FieldInfo unitId, file, image, chop, alt, cheer;
        private FieldInfo cheerActive, cheerStarted;
        internal string WaitReason { get; private set; } = "not-initialized";
        private bool Wait(string reason) { WaitReason = reason; return false; }
        internal bool Initialize()
        {
            if (!Chainloader.PluginInfos.TryGetValue("ByzantineUnits", out var plugin)) return Wait("owner-not-registered");
            // Unity's overloaded == null also means the native object was destroyed.
            // The owner deliberately keeps its placement and art in static managed fields
            // after that startup destruction. Check the managed shell, not Unity liveness.
            object owner = plugin.Instance;
            if (ReferenceEquals(owner, null)) return Wait("owner-managed-instance-missing");
            Type type = owner.GetType();
            placementField = type.GetField("placement", Hidden);
            if (placementField == null) throw new MissingMemberException("ByzantineUnits placement ABI changed.");
            placement = placementField?.GetValue(null);
            if (placement == null) return Wait("placement-not-created");
            Type pt = placement.GetType();
            read = pt.GetMethod("TryReadTag", Hidden);
            ready = pt.GetProperty("IsReady", Hidden);
            if (read == null || read.GetParameters().Length != 5 || ready == null)
                throw new MissingMemberException("ByzantineUnits exact identity ABI changed.");
            Type variant = read.GetParameters()[2].ParameterType.GetElementType();
            key = variant?.GetProperty("Key", Hidden);
            Type sprites = type.Assembly.GetType("ByzantineUnits.UnitSprites", true);
            bindingsField = sprites.GetField("bindings", Hidden);
            artField = sprites.GetField("artByVariant", Hidden);
            cheerActive = sprites.GetField("cheerActive", Hidden);
            cheerStarted = sprites.GetField("cheerStarted", Hidden);
            Type art = type.Assembly.GetType("ByzantineUnits.VariantArt", true);
            normal = art.GetProperty("Normal", Hidden); alternate = art.GetProperty("Alternate", Hidden);
            Type frame = type.Assembly.GetType("ByzantineUnits.FrameArt", true);
            sprite = frame.GetProperty("Sprite", Hidden); materials = frame.GetProperty("ChopMaterials", Hidden);
            Type binding = sprites.GetNestedType("Binding", BindingFlags.NonPublic);
            if (binding == null) throw new MissingMemberException("ByzantineUnits Binding ABI changed.");
            unitId = binding.GetField("UnitId", Hidden); file = binding.GetField("File", Hidden);
            image = binding.GetField("Image", Hidden); chop = binding.GetField("ChopFeet", Hidden);
            alt = binding.GetField("Alternate", Hidden); cheer = binding.GetField("CheerDrawn", Hidden);
            if (key == null || bindingsField == null || artField == null || normal == null || alternate == null ||
                sprite == null || materials == null || unitId == null || file == null || image == null ||
                chop == null || alt == null || cheer == null)
                throw new MissingMemberException("ByzantineUnits sprite ABI changed.");
            // Identity can become ready before its render owner has populated the atlas.
            // Never change behavior while idle/walk/sprint art is unavailable.
            if (!Ready) return Wait("identity-save-handler-not-ready");
            if (!ExistingFrame(640, false, out _, out _)) return Wait("idle-art-not-ready");
            if (!ExistingFrame(0, false, out _, out _)) return Wait("walk-art-not-ready");
            if (!ExistingFrame(1472, false, out _, out _)) return Wait("sprint-art-not-ready");
            WaitReason = "ready"; return true;
        }
        internal bool Ready => placement != null && ready != null && ReferenceEquals(placementField.GetValue(null), placement) && (bool)ready.GetValue(placement);
        internal bool SupportsVictory => cheerActive?.FieldType == typeof(bool) && cheerStarted?.FieldType == typeof(float);
        internal bool ReadCheer(out bool active, out float started)
        {
            active = false; started = 0;
            if (!Ready || !SupportsVictory) return false;
            active = (bool)cheerActive.GetValue(null); started = (float)cheerStarted.GetValue(null); return true;
        }
        internal bool Exact(int id, out int global)
        {
            global = 0;
            if (!Ready || id <= 0) return false;
            object[] args = { id, 0, null, 0, 0 };
            if (!(bool)read.Invoke(placement, args) || args[2] == null || (string)key.GetValue(args[2]) != "byzantine:icon_bearer") return false;
            global = (int)args[1]; return global > 0;
        }
        internal IEnumerable<Paint> Paints()
        {
            var bindings = (IDictionary)bindingsField.GetValue(null);
            if (bindings == null) yield break;
            // Unity thread: the dictionary's owning hook is not called while this iterator runs.
            foreach (DictionaryEntry e in bindings)
            {
                var renderer = e.Key as SpriteRenderer; object b = e.Value;
                if (renderer == null || (int)file.GetValue(b) != IconBearerRule.Gm) continue;
                int id = (int)unitId.GetValue(b);
                if (!Exact(id, out int global)) continue;
                yield return new Paint(renderer, id, global, (int)image.GetValue(b) - 1, (int)chop.GetValue(b), (bool)alt.GetValue(b), (bool)cheer.GetValue(b));
            }
        }
        internal bool ExistingFrame(int slot, bool isAlternate, out Sprite s, out Material[] m)
        {
            s = null; m = null;
            Array arts = (Array)artField.GetValue(null);
            if (arts == null) return false;
            object art = null;
            foreach (object candidate in arts)
            {
                if (candidate == null) continue;
                object v = candidate.GetType().GetProperty("Variant", Hidden).GetValue(candidate);
                if (v != null && (string)key.GetValue(v) == "byzantine:icon_bearer") { art = candidate; break; }
            }
            if (art == null) return false;
            Array frames = (Array)normal.GetValue(art);
            if (frames == null || slot < 0 || slot >= frames.Length) return false;
            Array alternateFrames = (Array)alternate.GetValue(art);
            object f = isAlternate && alternateFrames != null && slot < alternateFrames.Length ? alternateFrames.GetValue(slot) : null;
            f = f ?? frames.GetValue(slot);
            if (f == null) return false;
            s = (Sprite)sprite.GetValue(f); m = (Material[])materials.GetValue(f); return s != null && m != null && m.Length > 0;
        }
        internal readonly struct Paint
        {
            internal readonly SpriteRenderer Renderer;
            internal readonly int Unit, Global, Slot, Chop;
            internal readonly bool Alternate, Cheer;
            internal Paint(SpriteRenderer r, int u, int g, int s, int c, bool a, bool cheer)
            { Renderer = r; Unit = u; Global = g; Slot = s; Chop = c; Alternate = a; Cheer = cheer; }
        }
    }
}
