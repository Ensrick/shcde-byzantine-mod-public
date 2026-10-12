using System;

namespace ByzantineArmorerUI
{
    // UI identity only. NEVER send Medium to GameAction or use it as a native array index.
    internal static class MediumTradeNavigation
    {
        internal const int Medium = -100;
        // CrusaderDE.dll 0x312070: native market order (pitch 8 is exposed as 7).
        internal static readonly int[] Order = { 12, 11, 13, 3, 14, 9, 16, 10, 2, 4, 6, 7, 17, 19, 21, 18, 20, 22, 23, Medium, 24 };
        internal static int Quantity(bool shift) => shift ? 25 : 5;
        internal static int Next(int current, bool forward, Func<int, bool> available, bool mediumAvailable)
        {
            int at = Array.IndexOf(Order, current == 8 ? 7 : current);
            if (at < 0) return current;
            for (int n = 1; n <= Order.Length; n++)
            {
                int next = Order[(at + (forward ? n : -n) + Order.Length) % Order.Length];
                if (next == Medium ? mediumAvailable : available(next)) return next;
            }
            return current;
        }
    }

    // A virtual selection is bound to the actual native panel, building identity and owner.
    // Entry through the Armory can take a native snapshot to select its market.
    internal sealed class MediumTradeSession
    {
        internal bool Selected { get; private set; }
        internal bool Ready { get; private set; }
        private int owner, slot, anchor, pendingFrames;
        private uint global;
        internal void Begin(int player, int nativeAnchor)
        { Selected = true; Ready = false; owner = player; anchor = nativeAnchor; pendingFrames = 120; slot = 0; global = 0; }
        internal bool Observe(bool inGame, bool inTrade, int player, int building, uint identity, int nativeGood)
        {
            if (!Selected) return false;
            if (!inGame || player != owner) { Clear(); return false; }
            if (!Ready)
            {
                if (inTrade && building > 0 && identity != 0 && nativeGood == anchor)
                { slot = building; global = identity; Ready = true; return true; }
                if (--pendingFrames <= 0) Clear();
                return false;
            }
            if (!inTrade || building != slot || identity != global || nativeGood != anchor) { Clear(); return false; }
            return true;
        }
        internal void Clear() { Selected = Ready = false; slot = 0; global = 0; }
    }
}
