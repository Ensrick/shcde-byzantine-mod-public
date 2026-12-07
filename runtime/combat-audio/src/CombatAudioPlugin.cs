using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using System;
using System.IO;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace ByzantineCombatAudio
{
    [BepInPlugin("ByzantineCombatAudio", "Byzantine combat audio", "0.2.0.3")]
    [BepInDependency("000shcdese")]
    [BepInDependency(SharedHurtPlayback.ProviderGuid, BepInDependency.DependencyFlags.SoftDependency)]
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
        private static bool subscribed, sharedProviderKnown;
        private static Assembly sharedProvider;
        private static object sharedHurtRegistration;
        private static SharedHurtMode hurtMode;
        private static int installStarted, startupHurtPercent;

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
            // The soft dependency orders the provider's Awake before this one.
            // Retain its actual loaded assembly through Unity startup cleanup.
            if (Chainloader.PluginInfos.TryGetValue(SharedHurtPlayback.ProviderGuid, out var provider))
            {
                sharedProviderKnown = true;
                sharedProvider = provider.Instance?.GetType().Assembly;
            }
            int percent = startupHurtPercent = hurtPercent.Value;
            if (percent < 100 && !Application.isBatchMode)
            {
                hurtMode = SharedHurtPlayback.Prepare(sharedProviderKnown, sharedProvider, percent,
                    ProjectilePlaybackAllowed, SharedHurtPlayback.BindReadiness, (active, reason) => {
                        if (active) log.LogInfo("Shared APIShared pain playback active: " + percent + "% of ordinary melee and projectile vocals.");
                        else log.LogWarning("Shared pain playback unavailable; no pain filter armed: " + reason);
                    }, out sharedHurtRegistration, out string refusal);
                if (hurtMode == SharedHurtMode.Unavailable)
                    log.LogWarning("Shared pain playback selection failed; no pain filter armed: " + refusal);
            }
            CrusaderLibrary.Instance.LibraryLoaded += context => Install(context.ModuleHandle, context.Memory);
            log.LogInfo("Combat audio 0.2.0.3 waiting for Script Extender.");
        }

        private static void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (Interlocked.Exchange(ref installStarted, 1) != 0) return;
            if (Application.isBatchMode)
            {
                log.LogInfo("Combat audio swaps bypassed in batch mode.");
                return;
            }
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
            int percent = startupHurtPercent;
            if (percent >= 100)
            {
                log.LogInfo("Pain vocals at 100%: native melee and projectile hurt routes left unhooked.");
                return;
            }
            if (hurtMode != SharedHurtMode.Legacy) return;
            try
            { ranged = new RangedHurtRoute(log, percent); ranged.Install(module, image); }
            catch (Exception ex)
            { ranged?.Dispose(); ranged = null; log.LogWarning("Ranged hurt filter unavailable; native ranged audio retained: " + ex.Message); }
            try
            { route = new MeleeHurtRoute(log, percent); route.Install(module, image); }
            catch (Exception ex)
            { route?.Dispose(); route = null; log.LogWarning("Melee hurt filter unavailable; stock audio retained: " + ex); }
        }

        private static bool ProjectilePlaybackAllowed() => !GameNetworkAPI.IsMultiplayerGame();
    }
}
