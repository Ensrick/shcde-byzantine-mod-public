using System;

namespace ByzantinePreview
{
    /// <summary>Saved global identity determines two independent, stable appearance choices.</summary>
    internal static class HopliteAppearance
    {
        internal static readonly string[] Patterns = { "plain", "chi_rho", "flower_border",
            "crescent_star", "tetragrammatic_cross", "four_discs_cross", "scalloped_star" };
        internal const int Count = 14;
        // Retain the two plain asset indices for package compatibility, but never select them.
        internal const int FirstSpawnablePattern = 1;
        internal const int DefaultIndex = FirstSpawnablePattern * 2;

        private static uint Mix(uint value)
        {
            unchecked
            {
                value ^= value >> 16; value *= 0x7feb352d;
                value ^= value >> 15; value *= 0x846ca68b;
                return value ^ (value >> 16);
            }
        }

        internal static int ForGlobal(int global)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            uint id = (uint)global;
            int pattern = FirstSpawnablePattern + (int)(Mix(id ^ 0x53484945u) %
                (uint)(Patterns.Length - FirstSpawnablePattern));
            int beard = (int)(Mix(id ^ 0x42454152u) & 1u);
            return pattern * 2 + beard;
        }

        internal static string DirectoryName(int index)
        {
            if (index < 0 || index >= Count) throw new ArgumentOutOfRangeException(nameof(index));
            return Patterns[index / 2] + "_" + (index % 2 == 0 ? "clean" : "black");
        }
    }
}
