namespace ByzantineStats
{
    // Native 0x19B260 recalculates active speed after each attempt. Never shorten
    // the same attempt twice. Each pair gets one unchanged and one shorter wait.
    internal sealed class HopliteStepSchedule
    {
        private bool started, shortenNext, edited;
        private uint lastMarker;
        private int appliedActive;

        internal int Apply(uint marker, int active, bool eligible, bool ordinaryWalk)
        {
            if (!eligible)
            {
                // Only restore an unused edit while still in the walking FSM.
                // Ladder, melee, dig/fill and all other states own their own fields.
                int restored = ordinaryWalk && edited && marker == lastMarker && active == appliedActive
                    ? active + 1 : active;
                Reset();
                return restored;
            }
            if (!started)
            {
                started = true; lastMarker = marker;
                return active; // Wait for an observed native recalculation, including after load.
            }
            if (marker == lastMarker) return active;
            uint elapsed = unchecked(marker - lastMarker);
            lastMarker = marker;
            edited = false;
            if (elapsed == 0 || elapsed > 64 || active <= 0)
            { shortenNext = false; return active; }
            int result = shortenNext ? active - 1 : active;
            shortenNext = !shortenNext;
            edited = result != active;
            appliedActive = result;
            return result;
        }

        private void Reset() { started = shortenNext = edited = false; }
    }
}
