using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Visual run only: sixteen phases over the accepted 900 ms at 40 game ticks/s.</summary>
    internal static class HopliteRunSequence
    {
        internal const int Phases = 16, Facings = 8, TotalSlots = Phases * Facings;
        internal const uint CycleTicks = 36;

        internal static bool TrySlot(int nativeSlot, int facing, bool eligible, uint tick, out int slot, int global = 0)
        {
            slot = -1;
            if (!eligible || nativeSlot < 0 || nativeSlot > 127 || facing < 0 || facing > 7) return false;
            uint offset = 0;
            if (global > 0)
            {
                uint seed = unchecked((uint)global * 0x9E3779B9u);
                offset = (seed ^ (seed >> 16)) % CycleTicks;
            }
            slot = (int)(((tick % CycleTicks + offset) % CycleTicks) * Phases / CycleTicks) * Facings + facing;
            return true;
        }

        internal static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != TotalSlots) return false;
            var seen = new bool[TotalSlots];
            foreach (FrameEntry frame in frames)
            {
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= TotalSlots || seen[frame.Slot]) return false;
                seen[frame.Slot] = true;
            }
            return true;
        }
    }
}
