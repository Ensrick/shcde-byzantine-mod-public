namespace ByzantineUnits
{
    /// <summary>
    /// A single, real idle frame for the editor's unplaced unit cursor. The cursor's native
    /// image is often a walk frame; it remains the conflict-guard source, never the art slot.
    /// These offsets come from UnitCatalog's carrier idle blocks.
    /// </summary>
    internal static class EditorGhostFrame
    {
        internal static int IdleSlot(UnitVariant variant)
        {
            if (variant == null) return -1;
            switch (variant.File.Gm)
            {
                case 212: return 984;  // Bedouin Skirmisher: Vanguard
                case 18: return 688;   // Archer: Sentinel
                case 196: return 640;  // Arabian Grenadier: Fire Siphoner
                case 44: return 384;   // Knight's mace-family idle: Cataphract
                case 209: return 640;  // Bedouin Healer: Icon Bearer
                case 42: return 128;   // Swordsman: all Varangian loadouts
                default: return -1;
            }
        }
    }
}
