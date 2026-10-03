namespace ByzantineUnits
{
    /// <summary>
    /// A single, real idle frame for the editor's unplaced unit cursor. The cursor's native
    /// image is often a walk frame; it remains the conflict-guard source, never the art slot.
    /// These offsets come from UnitCatalog's carrier idle blocks.
    /// </summary>
    internal static class EditorGhostFrame
    {
        internal static int IdleSlot(UnitVariant variant, System.Func<int, bool> hasFrame = null)
        {
            if (variant == null) return -1;
            switch (variant.File.Gm)
            {
                case 212: return 984;  // Bedouin Skirmisher: Vanguard
                case 18: return 688;   // Archer: Sentinel
                case 196: return hasFrame == null || hasFrame(FireSiphonerAnimation.RestFirst + 3)
                    ? FireSiphonerAnimation.RestFirst + 3 : 640; // old atlas fallback
                case 44: return 384;   // Knight's mace-family idle: Cataphract
                case 209: return 640;  // Bedouin Healer: Icon Bearer
                case 42: return 128;   // Swordsman: all Varangian loadouts
                default: return -1;
            }
        }
    }
}
