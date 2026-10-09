using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Exact sparse Horse Archer slots needed by the Border Rider's two private layers.</summary>
    internal static class BorderRiderSlots
    {
        internal const int MaxSlot = 1455;
        internal const int HorseFrames = 1552;
        internal const int RiderFrames = 1296;

        internal static bool IsCompleteHorseAtlas(IReadOnlyList<FrameEntry> entries) =>
            IsComplete(entries, horse: true);

        internal static bool IsCompleteRiderAtlas(IReadOnlyList<FrameEntry> entries) =>
            IsComplete(entries, horse: false);

        private static bool IsComplete(IReadOnlyList<FrameEntry> entries, bool horse)
        {
            if (entries == null || entries.Count != (horse ? HorseFrames : RiderFrames)) return false;
            var seen = new HashSet<int>();
            foreach (FrameEntry entry in entries)
            {
                int slot = entry.Slot;
                bool allowed = entry.Alternate
                    ? (slot >= 0 && slot <= 127) || (horse && slot >= 272 && slot <= 399)
                    : horse
                        ? (slot >= 0 && slot <= 399) || (slot >= 560 && slot <= MaxSlot)
                        : (slot >= 0 && slot <= 527) || (slot >= 560 && slot <= 943) ||
                          (slot >= 1200 && slot <= MaxSlot);
                if (!allowed || !seen.Add(slot * 2 + (entry.Alternate ? 1 : 0))) return false;
            }
            return true;
        }
    }
}
