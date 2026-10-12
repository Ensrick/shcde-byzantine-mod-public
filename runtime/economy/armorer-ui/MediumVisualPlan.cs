using System;

namespace ByzantineArmorerUI
{
    internal static class MediumVisualPlan
    {
        // Native Armory AF8C6-AFA02: largest remaining pile, 16 per rack,
        // four racks. Strict comparisons preserve this native tie order.
        internal static int[] Racks(int[] native, int medium)
        {
            if (native == null || native.Length != 8 || medium < 0) throw new ArgumentException();
            int[] counts = new int[9];
            Array.Copy(native, counts, 8);
            foreach (int count in counts) if (count < 0) throw new ArgumentException();
            counts[8] = medium; // A separate pile, never relabel or combine Leather stock.
            // 161..176 are valid GM28 frames, unused by the pinned Armory allocator.
            // They identify Medium ONLY within an Armory animation. Elsewhere they are other native goods.
            int[] bases = { 32, 48, 64, 80, 96, 112, 0, 128, 160 };
            int[] frames = new int[4];
            for (int rack = 0; rack < frames.Length; rack++)
            {
                int largest = -1;
                for (int good = 0; good < counts.Length; good++)
                    if (counts[good] > 0 && (largest < 0 || counts[good] > counts[largest])) largest = good;
                if (largest < 0) break;
                int amount = Math.Min(16, counts[largest]);
                frames[rack] = bases[largest] + amount; counts[largest] -= amount;
            }
            return frames;
        }
        internal static int MediumRackIndex(int file, int image, bool armoryContext) =>
            armoryContext && file == 28 && image >= 161 && image <= 176 ? image - 161 : -1;
        // Native 19D1D7 encodes slot + sub-animation * 4000, then splits that
        // across two shorts. processTestMap reconstructs the complete object ID.
        // Armory sub-animations 1..4 correspond to its four rack fields.
        internal static int BuildingSlot(int objectId) => objectId >= 4001 && objectId < 20000 ? objectId % 4000 : 0;
        internal static int CarryIndex(int image, bool alternate)
        {
            int slot = image - 1;
            if (slot < 128 || slot > 255) return -1;
            int offset = slot - 128;
            return (offset / 8 * 2 + (alternate ? 1 : 0)) * 8 + offset % 8;
        }
    }
}
