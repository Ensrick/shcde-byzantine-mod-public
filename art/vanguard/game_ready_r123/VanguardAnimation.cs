using System;

namespace ByzantineUnits
{
    /// <summary>Exact-tagged approved Vanguard graphics, without native gameplay changes.</summary>
    public static class VanguardAnimation
    {
        public const int PassingFirst = 3200, CheerFirst = 3328, CheerPhases = 28;
        public const int IdleFirst = 3552, IdlePhases = 32, IdleUpdates = 260;
        public const int MaxSlot = IdleFirst + 4 * IdlePhases * 8 - 1;

        public static bool IsCurrentIdle(int slot) => slot >= IdleFirst && slot <= MaxSlot;
        public static bool CanCheer(int nativeSlot, int owner) =>
            (owner == 8 || owner == 11) && nativeSlot >= 984 && nativeSlot <= 1495;

        public static int ArtSlot(int nativeSlot, int mappedSlot, int owner, int facing,
            int meleeVariant, int cheerUpdate, Func<int, bool> hasFrame, long simulationUpdate = 0)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (facing < 0 || facing > 7) return mappedSlot;
            int chosen = mappedSlot;
            if (cheerUpdate >= 0 && cheerUpdate < EditorCheerSequence.TotalUpdates && CanCheer(nativeSlot, owner))
                chosen = CheerFirst + (cheerUpdate / 5) * 8 + facing;
            else if (owner == 7 && nativeSlot >= 984 && nativeSlot <= 1495)
            {
                int phase = ((nativeSlot - 984) % 256) / 8;
                chosen = CheerFirst + Math.Min(CheerPhases - 1, phase * (CheerPhases - 1) / 15) * 8 + facing;
            }
            else if (CanCheer(nativeSlot, owner))
            {
                // The approved quiet idle is 6.5 seconds, rather than the carrier's two seconds.
                // RefreshVanguardAnimations paints changing visual phases independently of native images.
                int kitAndState = (nativeSlot >= 1240 ? 2 : 0) + (owner == 11 ? 1 : 0);
                long update = ((simulationUpdate % IdleUpdates) + IdleUpdates) % IdleUpdates;
                int phase = (int)(update * IdlePhases / IdleUpdates);
                chosen = IdleFirst + kitAndState * IdlePhases * 8 + phase * 8 + facing;
            }
            else if (owner == 106 && nativeSlot >= 640 && nativeSlot <= 767 && meleeVariant == 2)
                chosen = PassingFirst + ((nativeSlot - 640) / 8) * 8 + facing;
            return hasFrame(chosen) ? chosen : mappedSlot;
        }
    }
}
