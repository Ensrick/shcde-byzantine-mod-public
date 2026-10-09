using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// The Varangian's closed speech table (art/voices/VARANGIAN.md): each of the 19 native Swordsman
    /// lines the author recorded plays the Varangian_ recording with the same suffix. The native speech
    /// generator queues them in lower case as fx\speech\sword_s1.wav. Its Swordsman column also names
    /// sword_atks1-4, which have no game WAV and no recording; those, and every other file, keep the
    /// native clip. Varangian_Recruit1 is optional and no native line maps to it.
    /// </summary>
    internal static class VarangianVoiceNames
    {
        internal const string NativePrefix = "Sword_";
        internal const string ClipPrefix = "Varangian_";
        internal const string Recruit = "Varangian_Recruit1.wav";

        /// <summary>The native files, spelled as in the game's EnglishSpeech\Troops folder.</summary>
        internal static readonly string[] Native =
        {
            "Sword_s1.wav", "Sword_s2.wav", "Sword_s3.wav", "Sword_s4.wav", "Sword_s5.wav", "Sword_s6.wav",
            "Sword_m1.wav", "Sword_m2.wav", "Sword_m3.wav", "Sword_m4.wav", "Sword_m5.wav",
            "Sword_ATKW1.wav", "Sword_ATKW2.wav", "Sword_ATKW3.wav", "Sword_ATKW4.wav",
            "Sword_Disband1.wav", "Sword_Moat1.wav", "Sword_Moat2.wav", "Sword_Moat3.wav",
        };

        private static readonly Dictionary<string, string> clips = MakeClips();

        /// <summary>The 19 recordings a pack must hold, in the order of <see cref="Native"/>.</summary>
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);

        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };

        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, ClipPrefix + native.Substring(NativePrefix.Length));
            return map;
        }

        internal static bool IsExpected(string clip) => clip != null && allowed.Contains(clip);

        /// <summary>
        /// The recording for a queued native file (any folder prefix, any case), spelled as the pack
        /// stores it; false for every file outside the table.
        /// </summary>
        internal static bool TryMapNative(string nativePath, out string clip)
        {
            clip = null;
            if (string.IsNullOrEmpty(nativePath)) return false;
            int slash = Math.Max(nativePath.LastIndexOf('\\'), nativePath.LastIndexOf('/'));
            return clips.TryGetValue(nativePath.Substring(slash + 1), out clip);
        }
    }
}
