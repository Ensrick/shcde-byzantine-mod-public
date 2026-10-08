namespace ByzantinePreview
{
    /// <summary>Only visual pose selection changes; native counters, damage and contact events are preserved.</summary>
    internal static class HopliteMeleeSequence
    {
        private static readonly int[] Jab = { 2, 2, 3, 4, 3, 2, 1 };
        private static readonly int[] LongJab = { 1, 2, 3, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1 };
        private static readonly int[] Overhead = { 5, 6, 6, 7, 7, 8, 8, 3, 2, 1, 1, 1, 1, 1, 1 };

        internal static bool TrySlot(int nativeSlot, int variant, int counter, out int slot)
        {
            slot = -1;
            if (nativeSlot < 290 || nativeSlot > 481 || variant < 0 || variant > 3 || counter < 0) return false;
            int[] poses = variant == 3 ? Overhead : variant == 1 ? LongJab : Jab;
            if (counter >= poses.Length) return false;
            int pitch = (nativeSlot - 290) / 64, facing = (nativeSlot - 290) % 8;
            slot = 290 + pitch * 64 + (poses[counter] - 1) * 8 + facing;
            return true;
        }
    }
}
