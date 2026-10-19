namespace ByzantineUnits
{
    /// <summary>
    /// Short visual audition of the documented victory blocks. It never writes AI state or
    /// player victory timers. Carriers without authored cheer frames are intentionally ineligible.
    /// </summary>
    internal static class EditorCheerSequence
    {
        internal const int UpdatesPerSecond = 40;
        internal const int TotalUpdates = 140;

        // The Spearman's native state 6 uses the 28-entry even-index victory table. The
        // Maceman's state 3 has 31 entries; this 28-entry audition rises to phase 14 and
        // returns to phase 1 without cutting away from an unfinished pose.
        private static readonly int[] SpearmanPhases =
        {
            1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 6, 7, 8,
            7, 6, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
        };

        // GM 195 state 3 uses table RVA 0x330500: three identical 32-pose motifs.
        // For this fixed 28-pose audition, shorten only the initial phase-1 hold
        // from five poses to one; retain every phase change and the terminal pose.
        // Native image = phase + 0x130, so zero-based slot = phase + 303; no facing term.
        private static readonly int[] ArabianSwordsmanPhases =
        {
            1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 11, 10,
            9, 8, 7, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
        };

        internal static bool HasVictoryArt(int gm) =>
            gm == 18 || gm == 39 || gm == 42 || gm == 43 || gm == 44 || gm == 195;

        internal static bool TrySlot(int gm, int nativeSlot, int update, int facing, out int artSlot)
        {
            artSlot = -1;
            if (update < 0 || update >= TotalUpdates || facing < 0 || facing > 7) return false;
            // Five 40-Hz updates per pose, as in the native victory tables.
            int step = update / 5;
            switch (gm)
            {
                case 39 when nativeSlot >= 544 && nativeSlot <= 559 ||
                             nativeSlot >= 1688 && nativeSlot <= 1719:
                    artSlot = 476 + SpearmanPhases[step] * 4 + facing / 2;
                    return true;
                case 18 when nativeSlot >= 688 && nativeSlot <= 703:
                {
                    int cycle = step % 22;
                    int phase = cycle < 12 ? cycle : 22 - cycle;
                    artSlot = 640 + phase * 4 + facing / 2;
                    return true;
                }
                case 42 when nativeSlot >= 128 && nativeSlot <= 223:
                    artSlot = 448 + (step % 16) * 4 + facing / 2;
                    return true;
                case 43 when nativeSlot >= 416 && nativeSlot <= 447:
                    int macemanPhase = step < 14 ? step + 1 : 28 - step;
                    artSlot = 348 + macemanPhase * 4 + facing / 2;
                    return true;
                case 44 when nativeSlot >= 384 && nativeSlot <= 479:
                    artSlot = 480 + (step % 12) * 8 + facing;
                    return true;
                case 44 when nativeSlot >= 1104 && nativeSlot <= 1199:
                    artSlot = 1200 + (step % 12) * 8 + facing;
                    return true;
                case 195 when nativeSlot >= 320 && nativeSlot <= 335:
                    artSlot = 303 + ArabianSwordsmanPhases[step];
                    return true;
                default: return false;
            }
        }
    }

}
