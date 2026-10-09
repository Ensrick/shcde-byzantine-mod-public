using System;

namespace ByzantineUnits
{
    /// <summary>Visual gait for the exact Vanguard route. Speed is native delay: lower is faster.</summary>
    public static class VanguardMovement
    {
        public static int ArtSlot(int nativeSlot, int mappedSlot, int facing,
            int liveDelay, int crossbowmanDelay, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (nativeSlot < 0 || nativeSlot > 511 || mappedSlot < 0 || mappedSlot > 511 ||
                facing < 0 || facing > 7) return mappedSlot;
            // The Skirmisher runs for ordinary move orders regardless of pace.
            // Select the approved walk at normal/slower pace; faster editor
            // settings use the approved sprint. No stats or native tables change.
            bool sprint = liveDelay >= 0 && liveDelay <= 6 &&
                crossbowmanDelay >= 0 && crossbowmanDelay <= 6 && liveDelay < crossbowmanDelay;
            int kit = (nativeSlot / 128) % 2;
            int phase = (nativeSlot % 128) / 8;
            int chosen = (sprint ? 256 : 0) + kit * 128 + phase * 8 + facing;
            return hasFrame(chosen) ? chosen : mappedSlot;
        }
    }
}
