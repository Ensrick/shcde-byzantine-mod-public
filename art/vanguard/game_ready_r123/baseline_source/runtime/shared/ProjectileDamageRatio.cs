using System;

namespace ByzantineStats
{
    internal static class ProjectileDamageRatio
    {
        // Pre contains the native hit, possibly already scaled by a global modifier.
        // A live carrier row in the denominator preserves that modifier while making
        // the requested exact-unit damage independent of edits to the carrier table.
        internal static int Scale(int incoming, int targetRow, int carrierRow)
        {
            if (incoming <= 0 || targetRow <= 0 || carrierRow <= 0) return incoming;
            return (int)Math.Max(1, Math.Min(int.MaxValue,
                ((long)incoming * targetRow + carrierRow / 2) / carrierRow));
        }
    }
}
