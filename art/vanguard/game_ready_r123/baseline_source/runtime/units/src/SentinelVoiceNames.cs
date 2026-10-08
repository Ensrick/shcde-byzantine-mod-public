using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>Closed Archer-to-Sentinel speech mapping; unknown files keep their native clip.</summary>
    internal static class SentinelVoiceNames
    {
        internal const string NativePrefix = "Arch_";
        internal const string ClipPrefix = "Sentinel_";
        internal const string Recruit = "Sentinel_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Arch_s1.wav", "Arch_s2.wav", "Arch_s3.wav", "Arch_s4.wav", "Arch_s5.wav", "Arch_s6.wav",
            "Arch_m1.wav", "Arch_m2.wav", "Arch_m3.wav", "Arch_m4.wav", "Arch_m5.wav",
            "Arch_ATK_EQP1.wav", "Arch_ATKA1.wav", "Arch_ATKH1.wav",
            "Arch_ATKM1.wav", "Arch_ATKM2.wav", "Arch_ATKM3.wav", "Arch_ATKM4.wav", "Arch_ATKNT.wav",
            "Arch_Light_Pitch1.wav", "Arch_Disband1.wav", "Arch_Moat1.wav", "Arch_Moat2.wav", "Arch_Moat3.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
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

        internal static bool TryMapNative(string nativePath, out string clip)
        {
            clip = null;
            if (string.IsNullOrEmpty(nativePath)) return false;
            int slash = Math.Max(nativePath.LastIndexOf('\\'), nativePath.LastIndexOf('/'));
            return clips.TryGetValue(nativePath.Substring(slash + 1), out clip);
        }
    }
}
