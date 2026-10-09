using System;

namespace ByzantineUnits
{
    /// <summary>Exact Sentinel-only rules. Native counters, hit timing and damage remain native.</summary>
    public static class SentinelGameplayRule
    {
        public static bool TravelState(int state) => state == 2 || state == 101 || state == 105 ||
            state == 122 || state == 123 || state == 124 || state == 125;

        public static int SweepSlot(int variant, int counter, int facing) =>
            variant == 1 && counter >= 0 && counter < 6 && facing >= 0 && facing < 8
                ? 840 + counter * 8 + facing : -1;

        public static int AxeKill(int cue) => cue == 118 ? 240 : cue == 153 ? 241 : cue == 187 ? 242 : cue;

        // A record emitted by native positional SFX: retain coordinates, volume,
        // pan, mode and every non-weapon cue. Called only after a confirmed kill.
        public static bool RouteKillRecord(byte[] record, int victimX, int victimY, int attackerX, int attackerY)
        {
            if (record == null || record.Length != 42 || Word(record, 0) != 16 ||
                (short)Word(record, 0x16) != -1 || (short)Word(record, 0x18) != -1 || Word(record, 0x1A) != 1) return false;
            int cue = Word(record, 6), routed = AxeKill(cue);
            int x = (short)Word(record, 2), y = (short)Word(record, 4);
            if (routed == cue || !((x == victimX && y == victimY) ||
                (cue == 187 && x == attackerX && y == attackerY))) return false;
            record[6] = (byte)routed; record[7] = (byte)(routed >> 8);
            return true;
        }
        private static ushort Word(byte[] r, int at) => (ushort)(r[at] | r[at + 1] << 8);
    }
}
