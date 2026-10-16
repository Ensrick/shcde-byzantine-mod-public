using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>
    /// Private visual track for B4's 30-pose alert glance. The native Pikeman idle has only
    /// front-facing slots, so these 240 indices address a separate preview atlas, never GM 40.
    /// </summary>
    internal static class HopliteAlertSequence
    {
        internal const int Phases = 30;
        internal const int Facings = 8;
        // The shortest observed native alert pass can end after 89 updates. Show
        // the first 29 poses for three updates each and the closing pose for two:
        // all 30 fit in 89 updates (2.225 s), with the authored right/centre/left
        // pauses intact. B4's six-update review movie is for art inspection.
        internal const int UpdatesPerPhase = 3;
        internal const int UpdatesPerSecond = 40;
        internal const int TotalSlots = Phases * Facings;
        internal const int CycleUpdates = (Phases - 1) * UpdatesPerPhase + 2;

        internal static bool IsNativeIdleSlot(int slot) => slot >= 192 && slot <= 221;

        /// <summary>Every private atlas slot 0..239 must exist exactly once as a normal frame.</summary>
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

        internal static bool TrySlot(int elapsedUpdates, int facing, out int slot)
        {
            slot = -1;
            if (elapsedUpdates < 0 || facing < 0 || facing >= Facings) return false;
            int phase = (elapsedUpdates % CycleUpdates) / UpdatesPerPhase;
            slot = phase * Facings + facing;
            return true;
        }
    }
}
