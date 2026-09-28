using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>
    /// The shared native ladder update requests slots 888–983 (12 phases × eight
    /// facings). Those same numbers are Pikeman arrow-death sprites, so the private
    /// atlas is selected only with a live exact Hoplite in state 104.
    /// </summary>
    internal static class HopliteLadderSequence
    {
        internal const int FirstNativeSlot = 888;
        internal const int Phases = 12;
        internal const int Facings = 8;
        internal const int TotalSlots = Phases * Facings;
        internal const int LastNativeSlot = FirstNativeSlot + TotalSlots - 1;

        internal static bool TrySlot(int nativeSlot, bool exactClimbingHoplite, bool alternate,
            out int privateSlot)
        {
            privateSlot = -1;
            if (!exactClimbingHoplite || alternate || nativeSlot < FirstNativeSlot ||
                nativeSlot > LastNativeSlot) return false;
            privateSlot = nativeSlot - FirstNativeSlot;
            return true;
        }

        internal static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != TotalSlots) return false;
            var seen = new bool[TotalSlots];
            foreach (FrameEntry frame in frames)
            {
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= TotalSlots ||
                    seen[frame.Slot]) return false;
                seen[frame.Slot] = true;
            }
            foreach (bool present in seen) if (!present) return false;
            return true;
        }
    }
}
