using System;
using System.Collections.Generic;
namespace ByzantineUnits
{
    /// <summary>Closed Knight speech table; unknown paths retain the stock clip.</summary>
    internal static class CataphractVoiceNames
    {
        internal const string NativePrefix = "Knight_";
        internal const string Recruit = "Cataphract_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Knight_s1.wav",
            "Knight_s2.wav",
            "Knight_s3.wav",
            "Knight_s4.wav",
            "Knight_s5.wav",
            "Knight_s6.wav",
            "Knight_m1.wav",
            "Knight_m2.wav",
            "Knight_m3.wav",
            "Knight_m4.wav",
            "Knight_m5.wav",
            "Knight_ATKW1.wav",
            "Knight_ATKW2.wav",
            "Knight_ATKW3.wav",
            "Knight_ATKW4.wav",
            "Knight_Disband1.wav",
            "Knight_Moat1.wav",
            "Knight_Moat2.wav",
            "Knight_Moat3.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);
        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };
        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, "Cataphract_" + native.Substring("Knight_".Length));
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



