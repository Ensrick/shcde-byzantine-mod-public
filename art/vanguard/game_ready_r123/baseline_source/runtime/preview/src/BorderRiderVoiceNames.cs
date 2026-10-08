using System;
using System.Collections.Generic;
namespace ByzantinePreview
{
    /// <summary>Closed Horse Archer speech table; unknown paths retain the stock clip.</summary>
    internal static class BorderRiderVoiceNames
    {
        internal const string TokenPrefix = "BorderRider_|";
        internal const string Recruit = "BorderRider_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Ahorse_S1.wav", "Ahorse_S2.wav", "Ahorse_S3.wav", "Ahorse_S4.wav", "Ahorse_S5.wav", "Ahorse_S6.wav",
            "Ahorse_M1.wav", "Ahorse_M2.wav", "Ahorse_M3.wav", "Ahorse_M4.wav", "Ahorse_M5.wav",
            "Ahorse_ATKA1.wav", "Ahorse_ATKH1.wav", "Ahorse_ATKM1.wav", "Ahorse_ATKM2.wav",
            "Ahorse_ATKM3.wav", "Ahorse_ATKM4.wav", "Ahorse_Disband1.wav", "Ahorse_Moat1.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);
        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };
        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, "BorderRider_" + native.Substring("Ahorse_".Length));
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

