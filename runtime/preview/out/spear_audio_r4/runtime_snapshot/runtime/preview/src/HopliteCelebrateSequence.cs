namespace ByzantinePreview
{
    /// <summary>
    /// One visual-only QA pass through both native Pikeman victory tables. This is deliberately
    /// independent of Unity and of the unit's AI state so the editor button cannot affect combat.
    /// </summary>
    internal static class HopliteCelebrateSequence
    {
        internal const int UpdatesPerSecond = 40;
        internal const int TotalUpdates = 140;

        // The carrier holds every table entry for five simulation updates. First play the
        // 1-4 spear/shield rise, then the 5-8 cheer. See art/hoplite/CARRIER_PIKEMAN.md.
        private static readonly int[] Raise = { 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2 };
        private static readonly int[] Cheer = { 5, 5, 6, 6, 7, 7, 8, 8,
                                                 5, 5, 6, 6, 7, 7, 8, 8 };

        internal static bool TrySlot(int update, int facing, out int slot)
        {
            slot = 0;
            if (update < 0 || update >= TotalUpdates || facing < 0 || facing > 7) return false;
            int entry = update / 5;
            int phase = entry < Raise.Length ? Raise[entry] : Cheer[entry - Raise.Length];
            slot = 120 + 8 * phase + facing;
            return true;
        }
    }
}
