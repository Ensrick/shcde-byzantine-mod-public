using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>
    /// The Pikeman's dig and fill commands share native slots 482–601. Fill requests
    /// those slots in reverse, so no private clock or second atlas is needed.
    /// </summary>
    internal static class HopliteDigSequence
    {
        internal const int FirstNativeSlot = 482;
        internal const int Phases = 15;
        internal const int Facings = 8;
        internal const int TotalSlots = Phases * Facings;
        internal const int LastNativeSlot = FirstNativeSlot + TotalSlots - 1;

        internal static bool TrySlot(int nativeSlot, bool exactHoplite, bool alternate,
            out int privateSlot)
        {
            privateSlot = -1;
            if (!exactHoplite || alternate || nativeSlot < FirstNativeSlot || nativeSlot > LastNativeSlot)
                return false;
            privateSlot = nativeSlot - FirstNativeSlot;
            return true;
        }

        /// <summary>Every private slot 0..119 must exist exactly once as a normal frame.</summary>
        internal static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != TotalSlots) return false;
            var seen = new bool[TotalSlots];
            foreach (FrameEntry frame in frames)
            {
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= TotalSlots || seen[frame.Slot])
                    return false;
                seen[frame.Slot] = true;
            }
            foreach (bool present in seen) if (!present) return false;
            return true;
        }
    }
}
