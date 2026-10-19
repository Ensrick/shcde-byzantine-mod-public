namespace ByzantineUnits
{
    // Stock lookups use the game's native slot coordinates. The private-art selector
    // remains unchanged: both routes keep its deliberate 28-pose, 3.5-second audition,
    // rather than reproducing the full native victory tables or simulation timing.
    internal static class NativeStockCheerSequence
    {
        internal static bool IsSupportedRotation(int rotation) =>
            rotation == 1 || rotation == 3 || rotation == 5 || rotation == 7;

        internal static bool MatchesCarrier(int gm, int chimp) =>
            (gm == 18 && chimp == 22) || (gm == 39 && chimp == 24) ||
            (gm == 42 && chimp == 27) || (gm == 43 && chimp == 26) ||
            (gm == 44 && chimp == 28) || (gm == 195 && chimp == 75);

        internal static bool TrySlot(int gm, int nativeSlot, int update, int facing, out int slot)
        {
            slot = -1;
            // These are actual additional idle frames. Normalize only the selector's
            // local eligibility input; retain the original native request for restoration
            // and the renderer's stock-sprite reference guard.
            int eligibilitySlot = gm == 18 && nativeSlot >= 704 && nativeSlot <= 714 ? 688 :
                gm == 44 && nativeSlot >= 1200 && nativeSlot <= 1207 ? 1104 : nativeSlot;
            if (!EditorCheerSequence.TrySlot(gm, eligibilitySlot, update, facing, out int auditionSlot)) return false;
            // Active native image formulas minus one: Archer 639+4*p+f/2;
            // Knight 377+8*p+f (odd kit 1097+8*p+f). The authored replacements
            // intentionally use other coordinates and must keep their existing remaps.
            slot = auditionSlot + (gm == 18 ? 3 : gm == 44 ? 1 : 0);
            return true;
        }
    }
}
