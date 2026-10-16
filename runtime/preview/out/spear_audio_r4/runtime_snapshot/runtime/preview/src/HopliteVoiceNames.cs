using System;
using System.Collections.Generic;
using System.IO;

namespace ByzantinePreview
{
    /// <summary>Closed, one-to-one native speech slots; M5 stays the long-distance response.</summary>
    internal static class HopliteVoiceNames
    {
        internal static readonly string[] Required = MakeRequired();
        private static readonly HashSet<string> Allowed =
            new HashSet<string>(Required, StringComparer.OrdinalIgnoreCase);

        private static string[] MakeRequired()
        {
            var names = new List<string>();
            Add(names, "S", 6);
            Add(names, "M", 5);
            Add(names, "ATKS", 4);
            Add(names, "ATKW", 4);
            Add(names, "Disband", 1);
            Add(names, "Ladder", 3);
            Add(names, "Moat", 3);
            names.Add("Hoplite_Recruit1.wav");
            return names.ToArray();
        }

        private static void Add(List<string> names, string family, int count)
        {
            for (int i = 1; i <= count; i++) names.Add("Hoplite_" + family + i + ".wav");
        }

        internal static bool IsExpected(string name) => Allowed.Contains(name);
        internal static bool AllPresent(Func<string, bool> contains)
        {
            foreach (string name in Required) if (!contains(name)) return false;
            return true;
        }

        internal static bool TryMapNative(string nativePath, out string hopliteName)
        {
            hopliteName = null;
            if (string.IsNullOrEmpty(nativePath)) return false;
            string basename = Path.GetFileName(nativePath.Replace('\\', '/'));
            string suffix;
            if (basename.StartsWith("Pike_", StringComparison.OrdinalIgnoreCase))
                suffix = basename.Substring(5);
            else if (basename.StartsWith("Spear_Ladder", StringComparison.OrdinalIgnoreCase))
                suffix = basename.Substring(6); // Native Pikeman table uses the Spearman ladder clips.
            else return false;
            string name = "Hoplite_" + suffix;
            if (!Allowed.Contains(name) || string.Equals(name, "Hoplite_Recruit1.wav", StringComparison.OrdinalIgnoreCase))
                return false;
            hopliteName = name;
            return true;
        }
    }
}
