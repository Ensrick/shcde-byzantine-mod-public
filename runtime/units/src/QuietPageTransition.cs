using System;
using System.Reflection;
using CrusaderDE;

namespace ByzantineAudioQuarantine
{
    // Exact animation half of the inspected native HUD_Main.StartScrollSwish.
    // Keep its private named state and the two stock storyboards; omit only
    // SFXManager.playUISound(103,1). No sound manager is modified or hooked.
    internal static class QuietPageTransition
    {
        internal static void Begin(HUD_Main hud)
        {
            FieldInfo position = typeof(HUD_Main).GetField("scrollPosition", BindingFlags.Instance | BindingFlags.NonPublic);
            if (position == null || position.FieldType != typeof(int))
                throw new InvalidOperationException("HUD scrollPosition contract differs; quiet native animation cannot run.");
            bool second = (int)position.GetValue(hud) == 0;
            position.SetValue(hud, second ? 1 : 0);
            ((Noesis.Storyboard)hud.Resources[second ? "Swish2" : "Swish1"]).Begin(hud);
        }
    }
}
