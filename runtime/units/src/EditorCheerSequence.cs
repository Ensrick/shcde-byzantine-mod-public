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

        internal static bool HasVictoryArt(int gm) => gm == 18 || gm == 42 || gm == 44;

        internal static bool TrySlot(int gm, int nativeSlot, int update, int facing, out int artSlot)
        {
            artSlot = -1;
            if (update < 0 || update >= TotalUpdates || facing < 0 || facing > 7) return false;
            // Five 40-Hz updates per pose, as in the native victory tables.
            int step = update / 5;
            switch (gm)
            {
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
                case 44 when nativeSlot >= 384 && nativeSlot <= 479:
                    artSlot = 480 + (step % 12) * 8 + facing;
                    return true;
                case 44 when nativeSlot >= 1104 && nativeSlot <= 1199:
                    artSlot = 1200 + (step % 12) * 8 + facing;
                    return true;
                default: return false;
            }
        }
    }

}
