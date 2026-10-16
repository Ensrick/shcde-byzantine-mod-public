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

        /// <summary>Every private slot 0..479 must exist exactly once as a normal frame.</summary>
        internal static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != 480) return false;
            var seen = new bool[480];
            foreach (FrameEntry frame in frames)
            {
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= 480 || seen[frame.Slot])
                    return false;
                seen[frame.Slot] = true;
            }
            // R50: 480 distinct in-range slots cover every slot; no second pass.
            return true;
        }

        // Hoplite R50 (9fd6e0f7): four poses per native dig image, dense 480-frame atlas.
        public static bool DenseSlot(int nativeSlot, int state, int substep,
            bool exact, bool alternate, out int slot)
        {
            slot = -1;
            if (!exact || alternate || (state != 124 && state != 125) ||
                nativeSlot < 482 || nativeSlot > 601 || substep < 0 || substep > 3)
                return false;
            int local = nativeSlot - 482;
            int pose = local / 8 * 4 + (state == 125 ? 3 - substep : substep);
            slot = pose * 8 + local % 8;
            return true;
        }
    }
}
