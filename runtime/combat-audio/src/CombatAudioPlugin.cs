using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;

namespace ByzantineCombatAudio
{
    [BepInPlugin("ByzantineCombatAudio", "Byzantine combat audio", "0.1.0")]
    [BepInDependency("000shcdese")]
    public sealed class CombatAudioPlugin : BaseUnityPlugin
    {
        // The game destroys plugin GameObjects during startup. Keep process-lifetime
        // detours rooted independently of this component, as the preview plugin does.
        private static MeleeHurtRoute route;
        private static ManualLogSource log;
        private static ConfigEntry<int> chance;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            chance = Config.Bind("Audio", "NonfatalMeleeHurtPercent", 25,
                new ConfigDescription("Playback chance for ordinary melee hurt vocals across units. 25 = one quarter; 100 = stock frequency; 0 = mute those vocals. Death reactions and weapon/siege impacts stay native. Takes effect next game start.",
                    new AcceptableValueRange<int>(0, 100)));
            if (subscribed) return;
            subscribed = true;
            CrusaderLibrary.Instance.LibraryLoaded += context => Install(context.ModuleHandle, context.Memory);
            log.LogInfo("Combat audio waiting for Script Extender; ordinary melee hurt chance " + chance.Value + "%.");
        }

        private static void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (chance.Value == 100)
            {
                log.LogInfo("Combat audio at 100%: native audio entry left unhooked.");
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
