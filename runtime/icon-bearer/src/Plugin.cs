using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using System;
using System.IO;
using UnityEngine;

namespace ByzantineIconBearer
{
    [BepInPlugin("ByzantineIconBearerController", "Byzantine Icon Bearer controller", "0.1.0")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineUnits")]
    public sealed class Plugin : BaseUnityPlugin
    {
        private static ManualLogSource log;
        private static IdentityAdapter identity;
        private static IconBearerController controller;
        private static AttackArt attacks;
        private static int retries;
        private static bool warned;
        private static IntPtr module;
        private static byte[] image;
        private void Awake()
        {
            log = Logger;
            if (!Config.Bind("General", "Enabled", true, "Exact Icon Bearer fighter behavior and approved sword animations; restart to change.").Value) return;
            CrusaderLibrary.Instance.LibraryLoaded += c =>
            {
                module = c.ModuleHandle; image = c.Memory.Slice(0, IconBearerController.HealerUpdate + 0xE8B).ToArray();
                var host = new GameObject("Byzantine.IconBearer.Controller") { hideFlags = HideFlags.HideAndDontSave };
                DontDestroyOnLoad(host); host.AddComponent<Driver>();
            };
        }
        private static void TryAttach()
        {
            identity = new IdentityAdapter();
            if (!identity.Initialize()) { identity = null; return; }
            string folder = Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            // Require both attack banks before changing behavior; no invisible or stock attacks.
            attacks = new AttackArt(Path.Combine(folder, "attacks"));
            controller = new IconBearerController(log, identity);
            try { controller.Install(module, image); image = null; }
            catch { controller.Dispose(); controller = null; attacks.Dispose(); attacks = null; throw; }
        }
        private static void Paint()
        {
            if (controller == null || identity == null || !identity.Ready || GameNetworkAPI.IsMultiplayerGame()) return;
            int crossbow = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
            foreach (var p in identity.Paints())
            {
                if (!controller.Snapshot(p.Unit, p.Global, out var motion)) continue;
                Sprite s = null; Material[] material = null;
                if (IconBearerRule.Fighting(motion.State))
                {
                    int phase = IconBearerRule.CombatPhase(unchecked(motion.LastBeat - motion.Started), motion.State, motion.Variant);
                    attacks.Frame(phase, motion.Facing, motion.State == 106 && motion.Variant != 0, out s, out material);
                }
                else if (IconBearerRule.Moves(motion.State))
                {
                    int slot = IconBearerRule.TravelSlot(p.Slot, motion.Speed, crossbow, motion.Facing);
                    identity.ExistingFrame(slot, p.Alternate, out s, out material);
                }
                else if (motion.State == 0 || motion.State == 1 || motion.State == 2 || motion.State == 3)
                {
                    int phase = (int)(unchecked(motion.LastBeat - motion.Started) % 160) / 5;
                    identity.ExistingFrame(640 + phase * 8 + motion.Facing, false, out s, out material);
                }
                if (s == null || material == null) continue;
                // Keep native renderer position, player tint, sorting, fading and property block.
                p.Renderer.sprite = s;
                p.Renderer.sharedMaterial = material[p.Chop > 0 ? Math.Min(6, p.Chop / 4) : 0];
            }
        }
        public sealed class Driver : MonoBehaviour
        {
            private void Update()
            {
                if (controller != null || warned || ++retries % 30 != 0) return;
                try { TryAttach(); }
                catch (Exception ex) { warned = true; log.LogError("Icon Bearer controller inactive; native behavior retained: " + ex); }
            }
            private void LateUpdate()
            {
                try { Paint(); }
                catch (Exception ex) { if (!warned) { warned = true; log.LogError("Icon Bearer visual route: " + ex); } }
            }
        }
    }
}
