using System;
using System.Collections.Generic;
namespace ByzantineUnits
{
    /// <summary>Closed Agrenadier speech table; unknown paths retain the stock clip.</summary>
    internal static class FireSiphonerVoiceNames
    {
        internal const string NativePrefix = "Agrenadier_";
        internal const string Recruit = "FireSiphoner_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Agrenadier_S1.wav", "Agrenadier_S2.wav", "Agrenadier_S3.wav", "Agrenadier_S4.wav", "Agrenadier_S5.wav", "Agrenadier_S6.wav",
            "Agrenadier_M1.wav", "Agrenadier_M2.wav", "Agrenadier_M3.wav", "Agrenadier_M4.wav", "Agrenadier_M5.wav",
            "Agrenadier_ATKH1.wav", "Agrenadier_ATKM1.wav", "Agrenadier_ATKM2.wav",
            "Agrenadier_ATKM3.wav", "Agrenadier_ATKM4.wav",
            "Agrenadier_Disband1.wav", "Agrenadier_Moat1.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);
        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };
        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, "FireSiphoner_" + native.Substring("Agrenadier_".Length));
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



