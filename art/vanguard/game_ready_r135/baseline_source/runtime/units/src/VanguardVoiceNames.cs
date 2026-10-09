using System;
using System.Collections.Generic;
namespace ByzantineUnits
{
    /// <summary>Closed Bedouin speech table; unknown paths retain the stock clip.</summary>
    internal static class VanguardVoiceNames
    {
        internal const string NativePrefix = "Bedouin_";
        internal const string Recruit = "Vanguard_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Bedouin_S1.wav", "Bedouin_S2.wav", "Bedouin_S3.wav", "Bedouin_S4.wav", "Bedouin_S5.wav", "Bedouin_S6.wav",
            "Bedouin_M1.wav", "Bedouin_M2.wav", "Bedouin_M3.wav", "Bedouin_M4.wav", "Bedouin_M5.wav",
            "Bedouin_ATKS1.wav", "Bedouin_ATKS2.wav", "Bedouin_ATKS3.wav", "Bedouin_ATKS4.wav",
            "Bedouin_ATKW1.wav", "Bedouin_ATKW2.wav", "Bedouin_ATKW3.wav", "Bedouin_ATKW4.wav",
            "Bedouin_Disband1.wav", "Bedouin_Moat1.wav", "Bedouin_Moat2.wav", "Bedouin_Moat3.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);
        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };
        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, "Vanguard_" + native.Substring("Bedouin_".Length));
            return map;
        }
        internal static bool IsExpected(string clip) => clip != null && allowed.Contains(clip);
        internal static bool TryMapNative(string nativePath, out string clip)
        {
            clip = null;
            if (string.IsNullOrEmpty(nativePath)) return false;
            int slash = Math.Max(nativePath.LastIndexOf('\\'), nativePath.LastIndexOf('/'));
            return clips.TryGetValue(nativePath.Substring(slash + 1), out clip);
        }
    }
}

