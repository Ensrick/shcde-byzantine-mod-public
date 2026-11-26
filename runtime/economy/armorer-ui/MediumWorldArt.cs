using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using UnityEngine;

namespace ByzantineArmorerUI
{
    internal sealed unsafe class MediumWorldArt
    {
        private delegate void Paint(SpriteRenderer renderer, int file, int image, int colour, bool alternate, int chopFeet, int transparency);
        private delegate void BuildingPaint(GameMap map, int objectId, int x, int y, int tileX, int tileY,
            int layer, int file, int image, int colour, int transparency, int delay, bool subSpecial, int halfX, int halfY);
        [ThreadStatic] private static bool armoryContext;
        private sealed class Binding { internal int Slot; internal bool Medium; }
        private readonly Dictionary<SpriteRenderer, Binding> bindings = new Dictionary<SpriteRenderer, Binding>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly Sprite[] carry = new Sprite[256], racks = new Sprite[16];
        private readonly Material[] carryMaterials = new Material[7];
        private readonly Texture2D mask;
        private readonly MediumEconomy economy;
        private readonly ManualLogSource log;
        private readonly Hook hook;
        private readonly Paint original;
        private readonly Hook buildingHook;
        private readonly BuildingPaint originalBuilding;
        private bool warned, loggedCarry, loggedRack;
        internal MediumWorldArt(MediumEconomy economy, string assets, ManualLogSource log)
        {
            this.economy = economy; this.log = log;
            Texture2D atlas = Load(Path.Combine(assets, "carry.png"));
            mask = Load(Path.Combine(assets, "carry_m.png"));
            if (atlas.width != 1760 || atlas.height != 2336 || mask.width != atlas.width || mask.height != atlas.height)
                throw new InvalidDataException("Medium carry atlas dimensions changed.");
            for (int i = 0; i < carry.Length; i++)
                carry[i] = Keep(Sprite.Create(atlas, new Rect(i % 16 * 110, atlas.height - (i / 16 + 1) * 146, 110, 146),
                    new Vector2(46f / 110, 34f / 146), 64, 0, SpriteMeshType.FullRect));
            for (int i = 0; i < racks.Length; i++)
            {
                Texture2D tex = Load(Path.Combine(assets, $"rack_{i + 1:00}.png"));
                if (tex.width != 152 || tex.height != 124) throw new InvalidDataException("Medium rack canvas changed.");
                racks[i] = Keep(Sprite.Create(tex, new Rect(0, 0, 152, 124), new Vector2(71.5f / 152, 11.942872f / 124), 64, 0, SpriteMeshType.FullRect));
            }
            MethodInfo method = typeof(SpriteMapping).GetMethod(nameof(SpriteMapping.SetBodySprite), BindingFlags.Public | BindingFlags.Static);
            try
            {
                buildingHook = new Hook(typeof(GameMap).GetMethod(nameof(GameMap.addUpdateBuildingAnim)), (BuildingPaint)RenderBuilding);
                originalBuilding = buildingHook.GenerateTrampoline<BuildingPaint>();
                hook = new Hook(method, (Paint)Render); original = hook.GenerateTrampoline<Paint>();
            }
            catch { hook?.Dispose(); buildingHook?.Dispose(); throw; }
            subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualSpawn.Observable.Subscribe(e => {
                if (e != null && e.UnitId > 0 && e.SpriteRenderer != null) bindings[e.SpriteRenderer] = new Binding { Slot = e.UnitId };
            }));
            subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualInterpolate.Observable.Subscribe(e => {
                try
                {
                    var c = e?.Chimp;
                    if (c == null || c.sprRenderer == null || c.objectID <= 0) return;
                    if (!bindings.TryGetValue(c.sprRenderer, out var b) || b.Slot != c.objectID)
                        bindings[c.sprRenderer] = b = new Binding { Slot = c.objectID };
                    bool medium = c.file1 == 102 && IsCarrying(b.Slot);
                    // Refresh stationary carriers and a reused renderer even if its frame is unchanged.
                    if (medium != b.Medium)
                        SpriteMapping.SetBodySprite(c.sprRenderer, c.file1, c.image1, c.colour1, c.altFrame1Set, c.chopFeet, c.transparency);
                }
                catch (Exception ex) { Warn(ex); }
            }));
            subscriptions.Add(UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(e => {
                var renderer = e?.Chimp?.sprRenderer;
                if (!ReferenceEquals(renderer, null)) bindings.Remove(renderer);
            }));
            economy.WorldArtReady = true;
            log.LogInfo("Medium world art ready: 256 carry frames/masks; 16 distinct Medium rack stages. Native Leather and other goods artwork preserved.");
        }
        private void RenderBuilding(GameMap map, int objectId, int x, int y, int tileX, int tileY,
            int layer, int file, int image, int colour, int transparency, int delay, bool subSpecial, int halfX, int halfY)
        {
            bool previous = armoryContext;
            armoryContext = false;
            try
            {
                if (MediumVisualPlan.MediumRackIndex(file, image, true) >= 0 && economy.Ready && economy.SharedReady && MediumEconomy.SinglePlayer)
                {
                    try
                    {
                        lock (economy.Gate)
                            armoryContext = economy.Rack(MediumVisualPlan.BuildingSlot(objectId), out _);
                    }
                    catch (Exception ex) { Warn(ex); }
                }
                // Keep the native object creation, cached image identity, position and sorting.
                // Separate frame banks force a repaint when equal-sized Leather/Medium piles swap.
                originalBuilding(map, objectId, x, y, tileX, tileY, layer, file, image, colour, transparency, delay, subSpecial, halfX, halfY);
            }
            finally { armoryContext = previous; }
        }
        private bool IsCarrying(int slot)
        {
            if (!economy.Ready || !economy.SharedReady || !MediumEconomy.SinglePlayer) return false;
            lock (economy.Gate)
            {
                return GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* u) && u != null && u->r_GlobalId != 0 &&
                    economy.IsCarrying(slot, u->r_GlobalId, (byte)u->r_ControllableForPlayerId);
            }
        }
        private void Render(SpriteRenderer renderer, int file, int image, int colour, bool alternate, int chopFeet, int transparency)
        {
            original(renderer, file, image, colour, alternate, chopFeet, transparency);
            if (renderer == null) return;
            try
            {
                bool medium = false;
                if (bindings.TryGetValue(renderer, out var b)) b.Medium = medium = file == 102 && IsCarrying(b.Slot);
                int frame = MediumVisualPlan.CarryIndex(image, alternate);
                if (medium && frame >= 0)
                {
                    if (carryMaterials[0] == null)
                        for (int i = 0; i < carryMaterials.Length; i++)
                        {
                            var material = Keep(new Material(renderer.sharedMaterial.shader) { name = $"MediumCarry.chop{i}" });
                            material.SetTexture("_TeamMask", mask);
                            material.SetFloat("_SpriteCutoff", i == 0 ? 0 : (i + 4f) / 20f); carryMaterials[i] = material;
                        }
                    renderer.sprite = carry[frame];
                    renderer.sharedMaterial = carryMaterials[Math.Max(0, Math.Min(6, chopFeet / 4))];
                    if (!loggedCarry) { loggedCarry = true; log.LogInfo($"Medium carry rendered: worker={b.Slot}, native image={image}, atlas={frame}."); }
                }
                else if (MediumVisualPlan.MediumRackIndex(file, image, armoryContext) >= 0)
                {
                    // Other goods use 161..176 elsewhere: this override is restricted to an actual
                    // Armory animation. The frame describes its captured draw-list state;
                    // do not recheck current stock and flash unrelated goods after a sale. Leather stays native.
                    renderer.sprite = racks[MediumVisualPlan.MediumRackIndex(file, image, armoryContext)];
                    if (!loggedRack) { loggedRack = true; log.LogInfo($"Medium rack artwork rendered: native image={image}."); }
                }
            }
            catch (Exception ex) { Warn(ex); }
        }
        private void Warn(Exception ex) { if (!warned) { warned = true; log.LogError("Medium world art: " + ex); } }
        private static Texture2D Load(string path)
        {
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, false) { name = Path.GetFileName(path), filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            if (!t.LoadImage(File.ReadAllBytes(path), true)) { UnityEngine.Object.Destroy(t); throw new InvalidDataException(path); }
            return Keep(t);
        }
        private static T Keep<T>(T item) where T : UnityEngine.Object
        { item.hideFlags = HideFlags.HideAndDontSave; UnityEngine.Object.DontDestroyOnLoad(item); return item; }
    }
}
