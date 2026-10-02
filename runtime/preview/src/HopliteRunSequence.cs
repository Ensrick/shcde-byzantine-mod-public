using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Atlas validation only. Live phases are selected by HopliteTravelSequence from actual travel.</summary>
    internal static class HopliteRunSequence
    {
        internal const int Phases = 16, Facings = 8, TotalSlots = Phases * Facings;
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
