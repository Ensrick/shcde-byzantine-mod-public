using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.IO;

namespace ByzantineCombatAudio
{
    [BepInPlugin("ByzantineCombatAudio", "Byzantine combat audio", "0.2.0.1")]
    [BepInDependency("000shcdese")]
    public sealed class CombatAudioPlugin : BaseUnityPlugin
    {
        // The game destroys plugin GameObjects during startup. Keep process-lifetime
        // detours rooted independently of this component, as the preview plugin does.
        private static NativeSfxSwapRoute swaps;
        private static MeleeHurtRoute route;
        private static RangedHurtRoute ranged;
        private static ManualLogSource log;
        private static ConfigEntry<bool> bowRotation;
        private static ConfigEntry<int> swordPercent;
        private static ConfigEntry<int> hurtPercent;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            bowRotation = Config.Bind("Audio", "BowCustomRotation", true,
                "Bow releases rotate four custom and four vanilla recordings. false = vanilla only. Takes effect next game start.");
            swordPercent = Config.Bind("Audio", "SwordImpactCustomPercent", 50,
                new ConfigDescription("Share of the game's own sword-impact sounds that use one of the seven custom blade-on-shield recordings instead. " +
                    "The game still decides when an impact plays, so this never adds sounds. 0 = vanilla only, 100 = custom only. Takes effect next game start.",
                    new AcceptableValueRange<int>(0, 100)));
            hurtPercent = Config.Bind("Audio", "NonfatalMeleeHurtPercent", 100,
                new ConfigDescription("Playback chance for ordinary nonfatal melee and projectile pain vocals. 100 = vanilla (filter not attached); 10 = one in ten. " +
                    "Death reactions and weapon/siege impacts stay native. Takes effect next game start.",
                    new AcceptableValueRange<int>(0, 100)));
            if (subscribed) return;
            subscribed = true;
            CrusaderLibrary.Instance.LibraryLoaded += context => Install(context.ModuleHandle, context.Memory);
            log.LogInfo("Combat audio 0.2.0.1 waiting for Script Extender.");
        }

        private static void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            try
            {
                string folder = Path.GetDirectoryName(typeof(CombatAudioPlugin).Assembly.Location);
                swaps = new NativeSfxSwapRoute(log, bowRotation.Value ? Path.Combine(folder, "BowShots.dat") : null,
                    Path.Combine(folder, "ShieldHits.dat"), swordPercent.Value);
                swaps.Install();
            }
            catch (Exception ex)
            {
                swaps?.Dispose(); swaps = null;
                log.LogWarning("Combat audio swaps unavailable; stock bow and sword audio retained: " + ex.Message);
            }
            if (hurtPercent.Value >= 100)
            {
                log.LogInfo("Pain vocals at 100%: native melee and projectile hurt routes left unhooked.");
                return;
            }
            try
            { ranged = new RangedHurtRoute(log, hurtPercent.Value); ranged.Install(module, image); }
            catch (Exception ex)
            { ranged?.Dispose(); ranged = null; log.LogWarning("Ranged hurt filter unavailable; native ranged audio retained: " + ex.Message); }
            try
            { route = new MeleeHurtRoute(log, hurtPercent.Value); route.Install(module, image); }
            catch (Exception ex)
            { route?.Dispose(); route = null; log.LogWarning("Melee hurt filter unavailable; stock audio retained: " + ex); }
        }
    }
}
