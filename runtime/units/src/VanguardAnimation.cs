using System;

namespace ByzantineUnits
{
    /// <summary>Approved R49/R53/R69 melee and R119 victory, exact-tagged visual routing only.</summary>
    public static class VanguardAnimation
    {
        public const int PassingFirst = 3200, CheerFirst = 3328, CheerPhases = 28;
        public const int MaxSlot = CheerFirst + CheerPhases * 8 - 1;

        public static bool CanCheer(int nativeSlot, int owner) =>
            (owner == 8 || owner == 11) && nativeSlot >= 984 && nativeSlot <= 1495;

        public static int ArtSlot(int nativeSlot, int mappedSlot, int owner, int facing,
            int meleeVariant, int cheerUpdate, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (facing < 0 || facing > 7) return mappedSlot;
            int chosen = mappedSlot;
            if (cheerUpdate >= 0 && cheerUpdate < EditorCheerSequence.TotalUpdates && CanCheer(nativeSlot, owner))
                chosen = CheerFirst + (cheerUpdate / 5) * 8 + facing;
            else if (owner == 7 && nativeSlot >= 984 && nativeSlot <= 1495)
            {
                // Native celebration owns idle-loop-A images; ordinary idles stay untouched.
                int phase = ((nativeSlot - 984) % 256) / 8;
                chosen = CheerFirst + Math.Min(CheerPhases - 1, phase * (CheerPhases - 1) / 15) * 8 + facing;
            }
            else if (owner == 106 && nativeSlot >= 640 && nativeSlot <= 767 && meleeVariant == 2)
                chosen = PassingFirst + ((nativeSlot - 640) / 8) * 8 + facing;
            return hasFrame(chosen) ? chosen : mappedSlot;
        }
    }
}
