using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>
    /// B4's shield-clearance rest follows the Pikeman's 32 native sit phases.
    /// The carrier has front-only art, so the private atlas supplies eight facings
    /// for each phase without changing any native slot or animation counter.
    /// </summary>
    internal static class HopliteRestSequence
    {
        internal const int FirstNativeSlot = 222;
        internal const int Phases = 32;
        internal const int Facings = 8;
        internal const int TotalSlots = Phases * Facings;
        internal const int LastNativeSlot = FirstNativeSlot + Phases - 1;

        internal static bool TrySlot(int nativeSlot, int facing, bool eligible, bool previewCelebrate, out int slot)
        {
            slot = -1;
            if (!eligible || previewCelebrate || facing < 0 || facing >= Facings ||
                nativeSlot < FirstNativeSlot || nativeSlot > LastNativeSlot)
                return false;
            slot = (nativeSlot - FirstNativeSlot) * Facings + facing;
            return true;
        }

        /// <summary>Every private slot 0..255 must exist exactly once as a normal frame.</summary>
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
