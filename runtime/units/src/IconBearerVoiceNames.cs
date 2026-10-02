using System;
using System.Collections.Generic;
namespace ByzantineUnits
{
    /// <summary>Closed Healer speech table; unknown paths retain the stock clip.</summary>
    internal static class IconBearerVoiceNames
    {
        internal const string NativePrefix = "Healer_";
        internal const string Recruit = "IconBearer_Recruit1.wav";
        internal static readonly string[] Native =
        {
            "Healer_S1.wav", "Healer_S2.wav", "Healer_S3.wav", "Healer_S4.wav", "Healer_S5.wav", "Healer_S6.wav",
            "Healer_M1.wav", "Healer_M2.wav", "Healer_M3.wav", "Healer_M4.wav", "Healer_M5.wav",
            "Healer_ATKS1.wav", "Healer_ATKS2.wav", "Healer_ATKS3.wav", "Healer_ATKS4.wav",
            "Healer_Heal1.wav", "Healer_Heal2.wav", "Healer_Heal3.wav", "Healer_Heal4.wav",
            "Healer_Disband1.wav", "Healer_Moat1.wav", "Healer_Moat2.wav", "Healer_Moat3.wav",
        };
        private static readonly Dictionary<string, string> clips = MakeClips();
        internal static readonly string[] Required = Array.ConvertAll(Native, native => clips[native]);
        private static readonly HashSet<string> allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase) { Recruit };
        private static Dictionary<string, string> MakeClips()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string native in Native) map.Add(native, "IconBearer_" + native.Substring("Healer_".Length));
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



