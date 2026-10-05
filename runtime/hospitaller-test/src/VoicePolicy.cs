using System;
using System.Collections.Generic;

namespace HospitallerTest
{
    internal static class VoicePolicy
    {
        internal const string TokenPrefix = "HospTest|";
        internal const string PathPrefix = "byzantinevoice://";
        internal const string Recruit = "Knight_Recruit1.wav";
        internal static readonly string[] Required =
        {
            Recruit, "Knight_s1.wav", "Knight_s2.wav", "Knight_s3.wav", "Knight_s4.wav", "Knight_s5.wav", "Knight_s6.wav",
            "Knight_Foot_m1.wav", "Knight_Foot_m2.wav", "Knight_Foot_m3.wav", "Knight_Foot_m4.wav", "Knight_Foot_m5.wav",
            "Knight_Foot_ATKW2.wav", "Knight_Foot_ATKW3.wav", "Knight_Foot_ATKW4.wav", "Knight_Moat1.wav", "Knight_Disband1.wav"
        };
        private static readonly HashSet<string> allowed = new HashSet<string>(Required, StringComparer.Ordinal);
        private static readonly Dictionary<string, string> routes = MakeRoutes();

        private static Dictionary<string, string> MakeRoutes()
        {
            var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            for (int i = 1; i <= 6; i++) result.Add("Sword_s" + i + ".wav", "Knight_s" + i + ".wav");
            for (int i = 1; i <= 5; i++) result.Add("Sword_m" + i + ".wav", "Knight_Foot_m" + i + ".wav");
            // Foot ATKW1 was not recorded; reuse a foot take, never a mounted line or invented audio.
            for (int i = 1; i <= 4; i++) result.Add("Sword_ATKW" + i + ".wav", "Knight_Foot_ATKW" + Math.Max(2, i) + ".wav");
            for (int i = 1; i <= 3; i++) result.Add("Sword_Moat" + i + ".wav", "Knight_Moat1.wav");
            result.Add("Sword_Disband1.wav", "Knight_Disband1.wav");
            return result;
        }
        internal static bool IsExpected(string name) => name != null && allowed.Contains(name);
        internal static bool TryMap(string path, out string name)
        {
            name = null;
            if (string.IsNullOrEmpty(path)) return false;
            int slash = Math.Max(path.LastIndexOf('/'), path.LastIndexOf('\\'));
            return routes.TryGetValue(path.Substring(slash + 1), out name);
        }
        internal static string FromToken(string token)
        {
            if (token == null || token.Length > 48 || !token.StartsWith(TokenPrefix, StringComparison.Ordinal)) return null;
            string name = token.Substring(TokenPrefix.Length);
            return IsExpected(name) ? name : null;
        }
        internal static bool IsSpeaker(bool multiplayer, bool tagged, uint global, int carrier, int alive, int owner, int local) =>
            !multiplayer && tagged && global != 0 && carrier == 27 && alive == 2 && local > 0 && owner == local;
    }
}
