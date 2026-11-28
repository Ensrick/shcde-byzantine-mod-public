using System;

namespace ByzantinePreview
{
    /// <summary>Cosmetic RNG only: each shuffled three-kill group has two spear cues and one native cue.</summary>
    internal sealed class SpearKillMix
    {
        private readonly Random random;
        private readonly int[] order = { 0, 1, 2 };
        private int position = 3;
        internal SpearKillMix(int seed) { random = new Random(seed); }
        internal void Clear() { position = 3; }

        internal static int SpearEquivalent(int nativeSound)
        {
            switch (nativeSound)
            {
                case 240: return 118; // axedeath_01..08 -> speardth_01..08
                case 241: return 153; // axedeath_03..10 -> speardth_09..16
                case 186: case 242: return 187; // pikebasic / axehit -> spearbasic, special victim branch
                default: return nativeSound;
            }
        }

        // PRV-05. In the native melee routine 0x199110 the fatal special-victim switch (0x1992E2) plays
        // its cue at the ATTACKER's tile through the 0x2960 wrapper (CALL 0x199314) and skips the
        // victim-tile cue; for attacker types 25 and 78 (Pikeman carrier, so every Hoplite) that cue is
        // 186, for types 3, 55 and 84 it is 242. Every other eligible kill cue (240, 241, the victim-cry
        // 186) arrives at the victim's tile (kill switch 0x199652, CALL 0x199952). 0.1.18.7 accepted
        // only 242 at the attacker's tile, so a Hoplite's special-victim kill always kept the stock cue.
        // CrusaderDE.dll FBCB9319..., read-only disassembly: shcde-framework-plan/handoffs/PRV_KILL_SOUND_2026-10-14.md.
        internal static bool AcceptsCueTile(int soundId, int tileX, int tileY,
            int victimX, int victimY, int attackerX, int attackerY) =>
            (tileX == victimX && tileY == victimY) ||
            ((soundId == 186 || soundId == 242) && tileX == attackerX && tileY == attackerY);

        internal int Next(int nativeSound)
        {
            int spear = SpearEquivalent(nativeSound);
            if (spear == nativeSound) return nativeSound;
            if (position == 3)
            {
                for (int i = 2; i > 0; i--)
                { int j = random.Next(i + 1), value = order[i]; order[i] = order[j]; order[j] = value; }
                position = 0;
            }
            return order[position++] < 2 ? spear : nativeSound;
        }
    }
}
