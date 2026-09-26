using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>
    /// B4's shield-clearance rest follows the Pikeman's 32 native sit frames exactly.
    /// The private atlas is phase-only because the carrier's sit block has one facing.
    /// </summary>
    internal static class HopliteRestSequence
    {
        internal const int FirstNativeSlot = 222;
        internal const int TotalSlots = 32;
        internal const int LastNativeSlot = FirstNativeSlot + TotalSlots - 1;

        internal static bool TrySlot(int nativeSlot, bool eligible, bool previewCelebrate, out int slot)
        {
            slot = -1;
            if (!eligible || previewCelebrate || nativeSlot < FirstNativeSlot || nativeSlot > LastNativeSlot)
                return false;
            slot = nativeSlot - FirstNativeSlot;
            return true;
        }

        /// <summary>Every private slot 0..31 must exist exactly once as a normal frame.</summary>
        internal static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != TotalSlots) return false;
            var seen = new bool[TotalSlots];
            foreach (FrameEntry frame in frames)
            {
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= TotalSlots || seen[frame.Slot]) return false;
                seen[frame.Slot] = true;
            }
            foreach (bool present in seen) if (!present) return false;
            return true;
        }
    }
}
