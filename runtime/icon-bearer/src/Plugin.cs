using BepInEx;
using BepInEx.Logging;
using ByzantineTeamHeraldry;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using System;
using System.IO;
using UnityEngine;

namespace ByzantineIconBearer
{
    [BepInPlugin("ByzantineIconBearerController", "Byzantine Icon Bearer controller", "0.1.11")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineUnits")]
    public sealed class Plugin : BaseUnityPlugin
    {
        private static ManualLogSource log;
        private static IdentityAdapter identity;
        private static IconBearerController controller;
        private static AttackArt attacks;
        private static AttackArt victory;
        private static VictorySequence victorySequence;
        private static SpriteScale scaledSprites;
        private static int retries;
        private static bool warned;
        private static IntPtr module;
        private static byte[] image;
        private static Diagnostics diagnostics;
        private static bool driverCreated;
        private static int updates;
        private void Awake()
        {
            log = Logger;
            ByzantineTroopDds.ArtScopeGuard.BootstrapOwner(this, false);
            string folder = Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            bool tracing = Config.Bind("Diagnostics", "TraceMovement", true, "Bounded exact-unit startup/movement/final-camera observations; no game input. Restart to change.").Value;
            diagnostics = new Diagnostics(log, tracing, Path.Combine(folder, "diagnostics"));
            diagnostics.Event("awake", "version=0.1.7 movementTracing=" + tracing);
            if (!Config.Bind("General", "Enabled", true, "Exact Icon Bearer fighter behavior and approved sword animations; restart to change.").Value)
            { diagnostics.Event("disabled", "reason=config"); return; }
            diagnostics.Event("library-subscribed");
            CrusaderLibrary.Instance.LibraryLoaded += c =>
            {
                if (driverCreated) return;
                try
                {
                    module = c.ModuleHandle; image = c.Memory.Slice(0, IconBearerController.ImageLength).ToArray();
                    diagnostics.Event("library-captured", "bytes=" + image.Length);
                    var host = new GameObject("Byzantine.IconBearer.Controller") { hideFlags = HideFlags.HideAndDontSave };
                    DontDestroyOnLoad(host); host.AddComponent<Driver>(); driverCreated = true;
                    Camera.onPreCull += ObserveCamera;
                    diagnostics.Event("driver-created", "persistent=true");
                }
                catch (Exception ex) { Fail("library", ex); }
            };
        }
        private static void ObserveCamera(Camera camera) { diagnostics?.ObserveFinal(); }
        private static void Fail(string stage, Exception ex)
        {
            warned = true; diagnostics.Event("inactive", "reason=" + stage + " exception=" + ex.GetType().Name);
            log.LogError("Icon Bearer controller inactive; inspect IBDIAG startup stages: " + ex);
        }
        private static void TryAttach()
        {
            identity = new IdentityAdapter();
            if (!identity.Initialize()) { diagnostics.Waiting(identity.WaitReason, retries / 30); identity = null; return; }
            diagnostics.Event("owner-ready", "identity=exact-managed-state");
            string folder = Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            // Require both attack banks before changing behavior; no invisible or stock attacks.
            diagnostics.Event("attack-art-loading", "loader=production manifest=portable-json");
            attacks = new AttackArt(Path.Combine(folder, "attacks"));
            diagnostics.Event("attack-art-ready", "frames=1024");
            try
            {
                controller = new IconBearerController(log, identity);
                controller.Install(module, image); image = null;
                scaledSprites = new SpriteScale();
                diagnostics.Event("presentation", "scale=0.95 cutRate=0.8 cutSource=R17/R19 cutUpdates=61 cutPhases=64 thrustRate=1.35 thrustUpdates=64 audio=unresolved");
                diagnostics.Event("controller-ready", "nativeHook=true");
                // Optional presentation cannot disable previously working combat.
                // A bad/missing bank emits an explicit capability failure instead.
                try
                {
                    if (!identity.SupportsVictory) throw new MissingMemberException("Owner developer Cheer clock ABI missing.");
                    victory = new AttackArt(Path.Combine(folder, "victory"), "IconBearerVictory", VictorySequence.Frames * 8);
                    victorySequence = new VictorySequence();
                    diagnostics.Event("victory-art-ready", "frames=1088 fps=30 facings=8 source=R11 exactId=true healerStateWritten=false");
                }
                catch (Exception ex)
                {
                    victory?.Dispose(); victory = null; victorySequence = null;
                    diagnostics.Event("victory-inactive", "reason=" + ex.GetType().Name);
                    log.LogWarning("Icon Bearer Cheer unavailable; combat unchanged: " + ex.Message);
                }
            }
            catch { controller?.Dispose(); controller = null; attacks.Dispose(); attacks = null; throw; }
        }
        private static void Paint()
        {
            if (controller == null) return;
            if (identity == null || !identity.Ready) { diagnostics.Route("identity-not-ready"); return; }
            if (GameNetworkAPI.IsMultiplayerGame()) { diagnostics.Route("multiplayer-disabled"); return; }
            int crossbow = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
            int carrier = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_BEDOUIN_HEALER);
            int bindings = 0, snapshots = 0, painted = 0;
            float now = Time.realtimeSinceStartup;
            if (victorySequence != null && identity.ReadCheer(out bool cheerActive, out float cheerStarted))
                victorySequence.Update(cheerActive, cheerStarted, now);
            foreach (var p in identity.Paints())
            {
                bindings++;
                if (p.Cheer || !controller.Snapshot(p.Unit, p.Global, out var motion))
                {
                    // Native cheer, deaths and other unmapped actions retain their
                    // selected art/materials; apply the same exact-unit size only.
                    // Heraldry (b2764241 Graft.cs): team-colour artwork, then the standing frame/mask.
                    SpriteRenderer native = p.Renderer;
                    Sprite sized = scaledSprites.Frame(SpriteArtwork.Normal(p.Renderer.sprite));
                    sized = SpriteArtwork.Resolve(native.color, sized);
                    native.sprite = sized;
                    StandingPreview.Apply(native);
                    continue;
                }
                snapshots++;
                Sprite s = null; Material[] material = null;
                int selected = -1; string bank = "unmapped";
                if (victorySequence != null && victorySequence.TrySlot(motion.State, motion.Facing, now, out int victorySlot))
                {
                    victory.FrameAt(victorySlot, out s, out material);
                    bank = "victory"; selected = victorySlot;
                }
                else if (IconBearerRule.Fighting(motion.State))
                {
                    int phase = IconBearerRule.CombatPhase(unchecked(motion.LastBeat - motion.Started), motion.State, motion.Variant);
                    attacks.Frame(phase, motion.Facing, motion.State == 106 && motion.Variant != 0, out s, out material);
                    bank = motion.State == 106 && motion.Variant != 0 ? "thrust" : "cut";
                    selected = (bank == "cut" ? 512 : 0) + phase * 8 + motion.Facing;
                }
                else if (IconBearerRule.Moves(motion.State))
                {
                    selected = IconBearerRule.TravelSlot(p.Slot, motion.Speed, crossbow, motion.Facing);
                    bank = IconBearerRule.Runs(motion.Speed, crossbow) ? "run" : "walk";
                    identity.ExistingFrame(selected, p.Alternate, out s, out material);
                }
                else if (motion.State == 0 || motion.State == 1 || motion.State == 2 || motion.State == 3)
                {
                    int phase = (int)(unchecked(motion.LastBeat - motion.Started) % 160) / 5;
                    selected = 640 + phase * 8 + motion.Facing; bank = "idle";
                    identity.ExistingFrame(selected, false, out s, out material);
                }
                if (s == null || material == null || material.Length == 0)
                {
                    SpriteRenderer fallback = p.Renderer;
                    Sprite sized = scaledSprites.Frame(SpriteArtwork.Normal(p.Renderer.sprite));
                    sized = SpriteArtwork.Resolve(fallback.color, sized);
                    fallback.sprite = sized;
                    StandingPreview.Apply(fallback);
                    diagnostics.Route("frame-unavailable-bank-" + bank + "-slot-" + selected); continue;
                }
                // Keep native renderer position, player tint, sorting, fading and property block.
                SpriteRenderer target = p.Renderer;
                Sprite frame = scaledSprites.Frame(SpriteArtwork.Normal(s));
                frame = SpriteArtwork.Resolve(target.color, frame);
                target.sprite = frame;
                StandingPreview.Apply(target);
                p.Renderer.sharedMaterial = material[Math.Min(material.Length - 1, p.Chop > 0 ? Math.Min(6, p.Chop / 4) : 0)];
                StandingPreview.Apply(p.Renderer);
                painted++;
                diagnostics.Paint(p.Unit, p.Global, motion.State, motion.LastBeat, motion.Speed, carrier, crossbow,
                    motion.Facing, p.Slot, selected, bank, p.Renderer, motion.Variant, motion.Counter, motion.Target, motion.Delay, motion.Started);
            }
            diagnostics.Route(bindings == 0 ? "no-exact-bindings" : snapshots == 0 ? "no-native-snapshot" : painted > 0 ? "painting" : "no-mapped-frame");
        }
        public sealed class Driver : MonoBehaviour
        {
            private void Update()
            {
                if (++updates == 1) diagnostics.Event("driver-update", "callback=alive");
                if (updates == 1800 && controller == null && !warned)
                    diagnostics.Event("startup-stalled", "reason=controller-not-ready retries=" + retries / 30 + "; retrying");
                if (controller != null || warned || ++retries % 30 != 0) return;
                try { TryAttach(); }
                catch (Exception ex) { Fail("attach", ex); }
            }
            private void LateUpdate()
            {
                try { Paint(); }
                catch (Exception ex) { if (!warned) { Fail("paint", ex); } }
            }
        }
    }
}
