using System;

namespace ByzantinePreview
{
    /// <summary>Cosmetic RNG only: each shuffled three-kill group has two spear cues and one native cue.</summary>
    internal sealed class SpearKillMix
    {
        private readonly Random random;
        private readonly int[] order = { 0, 1, 2 };
        private int position = 3;
        internal SpearKillMix(int seed) { random = new Random(seed); }
        internal void Clear() { position = 3; }

        internal static int SpearEquivalent(int nativeSound)
        {
            switch (nativeSound)
            {
                case 240: return 118; // axedeath_01..08 -> speardth_01..08
                case 241: return 153; // axedeath_03..10 -> speardth_09..16
                case 186: case 242: return 187; // pikebasic / axehit -> spearbasic, special victim branch
                default: return nativeSound;
            }
        }

        internal int Next(int nativeSound)
        {
            int spear = SpearEquivalent(nativeSound);
            if (spear == nativeSound) return nativeSound;
            if (position == 3)
            {
                for (int i = 2; i > 0; i--)
                { int j = random.Next(i + 1), value = order[i]; order[i] = order[j]; order[j] = value; }
                position = 0;
            }
            return order[position++] < 2 ? spear : nativeSound;
        }
    }
}
