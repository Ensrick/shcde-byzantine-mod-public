using System;

namespace ByzantineUnits
{
    /// <summary>Approved Sentinel R66 art banks; exact tagged identity only at the hook.</summary>
    public static class SentinelSlots
    {
        public const int BankStride = 2048, PatternCount = 7;
        public const int RelaxedFirst = 1752, DrawUpFirst = 1768, DrawDownFirst = 1832;
        public const int LastLocal = 1895, MaxSlot = SentinelRangedAnimation.MaxSlot;

        /// <summary>Stable per saved global ID; no random state or spawning side effects.</summary>
        public static int Pattern(int global)
        {
            uint value = unchecked((uint)global);
            value ^= value >> 16; value *= 0x7feb352dU;
            value ^= value >> 15; value *= 0x846ca68bU;
            value ^= value >> 16;
            return (int)(value % PatternCount);
        }

        public static int ArtSlot(int nativeSlot, int remappedSlot, int aiState, int aimBand,
            int global, bool ghost, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            int local = remappedSlot;
            // 688-703 is shared by alert (8) and relaxed (11). Cheer state 7
            // retains SlotRemap's phase-12 collision correction.
            if (!ghost && aiState == 11 && nativeSlot >= 688 && nativeSlot <= 703)
            {
                int relaxed = RelaxedFirst + nativeSlot - 688;
                if (hasFrame(relaxed)) local = relaxed;
            }
            // The carrier shares draw slots across heights. R31 prepares directly
            // toward the live target; never insert a level draw before its aim.
            if (!ghost && nativeSlot >= 256 && nativeSlot <= 319 && aimBand != 0)
            {
                int angled = (aimBand > 0 ? DrawUpFirst : DrawDownFirst) + nativeSlot - 256;
                if (hasFrame(angled)) local = angled;
            }
            int banked = local + (ghost ? 0 : Pattern(global)) * BankStride;
            return hasFrame(banked) ? banked : local;
        }
    }
}
