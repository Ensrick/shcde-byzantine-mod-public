using System;

namespace ByzantineUnits
{
    /// <summary>Only a native positional Swordsman walk cue may be silenced for an exact Varangian order.</summary>
    internal static class ArmorOrderRecord
    {
        internal const int Size = 42, One = 173, Two = 174, Many = 175;
        internal enum CueSearchResult { Match, InvalidBatch, NoCue, WrongCount, Ambiguous }

        internal static int GroupCount(int cue) => cue == One ? 1 : cue == Two ? 2 : cue == Many ? 3 : 0;
        internal static int ClipIndex(int count, int singleVariation) => count <= 1 ? singleVariation % 3 : count == 2 ? 3 : 4;
        internal static float Volume(int count) => count <= 1 ? 0.32f : count == 2 ? 0.48f : 0.60f;

        /// <summary>Return the original cue ID when the complete record matches; leave everything else byte-for-byte.</summary>
        internal static int TrySilence(byte[] record, int tileX, int tileY)
        {
            if (record == null || record.Length != Size || Word(record, 0) != 16 ||
                (short)Word(record, 2) != tileX || (short)Word(record, 4) != tileY ||
                (short)Word(record, 0x16) != -1 || (short)Word(record, 0x18) != -1 || Word(record, 0x1A) != 1)
                return 0;
            int cue = Word(record, 6);
            if (GroupCount(cue) == 0) return 0;
            record[6] = record[7] = 0; // Native SFX ID 0 is FX_NULL; other command fields remain intact.
            return cue;
        }

        /// <summary>Find exactly one cue for this group in the records appended by one native order.</summary>
        internal static CueSearchResult FindSingle(byte[] appended, int tileX, int tileY, int selectedCount,
            out int recordIndex, out int cue)
        {
            recordIndex = cue = 0;
            if (appended == null || appended.Length == 0 || appended.Length % Size != 0 || selectedCount < 1)
                return CueSearchResult.InvalidBatch;
            int found = -1;
            for (int index = 0; index < appended.Length / Size; index++)
            {
                var record = new byte[Size];
                Buffer.BlockCopy(appended, index * Size, record, 0, Size);
                int candidate = TrySilence(record, tileX, tileY);
                if (candidate == 0) continue;
                if (GroupCount(candidate) != Math.Min(selectedCount, 3)) return CueSearchResult.WrongCount;
                if (found >= 0) return CueSearchResult.Ambiguous;
                found = index;
                cue = candidate;
            }
            if (found < 0) return CueSearchResult.NoCue;
            recordIndex = found;
            return CueSearchResult.Match;
        }

        private static ushort Word(byte[] record, int offset) =>
            (ushort)(record[offset] | record[offset + 1] << 8);
    }
}
