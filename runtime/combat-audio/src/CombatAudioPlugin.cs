using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.IO;

namespace ByzantineCombatAudio
{
    [BepInPlugin("ByzantineCombatAudio", "Byzantine combat audio", "0.1.6")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineUnits", BepInDependency.DependencyFlags.SoftDependency)]
    [BepInDependency("ByzantinePreview", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class CombatAudioPlugin : BaseUnityPlugin
    {
        // The game destroys plugin GameObjects during startup. Keep process-lifetime
        // detours rooted independently of this component, as the preview plugin does.
        private static MeleeHurtRoute route;
        private static BowShotAudioRuntime bows;
        private static FinalAudioAudit audit;
        private static CombatDiagnostics diagnostics;
        private static RangedHurtRoute ranged;
        private static SwordShieldAudioRuntime shields;
        private static ManualLogSource log;
        private static ConfigEntry<int> chance;
        private static ConfigEntry<int> shieldChance;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            chance = Config.Bind("Audio", "NonfatalMeleeHurtPercent", 25,
                new ConfigDescription("Playback chance for ordinary nonfatal melee AND projectile hurt vocals across units. 25 = one quarter; 100 = stock frequency; 0 = mute those vocals. Death reactions and weapon/siege impacts stay native. Takes effect next game start.",
                    new AcceptableValueRange<int>(0, 100)));
            shieldChance = Config.Bind("Audio", "SwordShieldHitPercent", 50,
                new ConfigDescription("Chance of an additional short shield contact on confirmed nonfatal sword or axe damage against a shield. Native blade cues stay in the mix; 0 disables. No kill hits or mace/spear attackers.",
                    new AcceptableValueRange<int>(0, 100)));
            if (subscribed) return;
            subscribed = true;
            CrusaderLibrary.Instance.LibraryLoaded += context => Install(context.ModuleHandle, context.Memory);
            log.LogInfo("Combat audio waiting for Script Extender; ordinary melee/projectile hurt chance " + chance.Value + "%.");
        }

        private static void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            try { diagnostics = new CombatDiagnostics(log, chance.Value, shieldChance.Value); diagnostics.Install(); }
            catch (Exception ex) { log.LogWarning("Full combat diagnostic setup incomplete: " + ex); }
            CombatAudioDriver.Run(() => { shields?.Tick(); diagnostics?.Tick(); }, () => diagnostics?.Dispose());
            audit = new FinalAudioAudit(log, diagnostics);
            try { audit.Install(); }
            catch (Exception ex) { log.LogWarning("Final audio dispatch audit unavailable: " + ex.Message); }
            try
            {
                string folder = Path.GetDirectoryName(typeof(CombatAudioPlugin).Assembly.Location);
                bows = new BowShotAudioRuntime(log, Path.Combine(folder,"BowShots.dat"), false, audit);
                bows.Install();
            }
            catch (Exception ex)
            {
                bows?.Dispose(); bows = null;
                log.LogWarning("Optional bow releases unavailable; stock bow audio retained: " + ex.Message);
            }
            try
            {
                string folder = Path.GetDirectoryName(typeof(CombatAudioPlugin).Assembly.Location);
                shields = new SwordShieldAudioRuntime(log, Path.Combine(folder, "ShieldHits.dat"), shieldChance.Value, audit, diagnostics);
                shields.Install();
            }
            catch (Exception ex)
            { shields?.Dispose(); shields = null; log.LogWarning("Optional shield contacts unavailable; native blade audio retained: " + ex.Message); }
            try
            { ranged = new RangedHurtRoute(log, chance.Value); ranged.Install(module, image); }
            catch (Exception ex)
            { ranged?.Dispose(); ranged = null; log.LogWarning("Ranged hurt filter unavailable; native ranged audio retained: " + ex.Message); }
            if (chance.Value == 100)
            {
                log.LogInfo("Melee hurt at 100%: native contact entry left unhooked.");
                return;
            }
            try
            {
                route = new MeleeHurtRoute(log, chance.Value);
                route.Install(module, image);
            }
            catch (Exception ex)
            {
                route?.Dispose();
                route = null;
                log.LogWarning("Melee hurt filter unavailable; stock audio retained: " + ex);
            }
        }
    }
}
