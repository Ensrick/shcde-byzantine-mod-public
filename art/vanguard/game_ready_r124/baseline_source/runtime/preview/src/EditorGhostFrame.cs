namespace ByzantinePreview
{
    /// <summary>
    /// One static private idle pose for an armed editor cursor. The cursor's native request is
    /// still used to verify that no other sprite mod owns its renderer.
    /// </summary>
    internal static class EditorGhostFrame
    {
        internal static bool TryIdleSlot(string unit, int gm, out int slot)
        {
            slot = -1;
            if (unit == "Hoplite" && gm == 40) slot = 192;
            else if (unit == "BorderRider" && (gm == 199 || gm == 194)) slot = 1200;
            return slot >= 0;
        }
    }
}
