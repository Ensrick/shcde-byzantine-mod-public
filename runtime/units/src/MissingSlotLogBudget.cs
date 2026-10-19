using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    internal enum MissingSlotLogDecision { Duplicate, Detail, DetailAndCap, Capped }

    internal readonly struct MissingSlotLogResult
    {
        internal readonly MissingSlotLogDecision Decision;
        internal readonly int DetailCount;
        internal readonly long ObservedCount;

        internal MissingSlotLogResult(MissingSlotLogDecision decision, int details, long observed)
        { Decision = decision; DetailCount = details; ObservedCount = observed; }

        internal bool EmitDetail => Decision == MissingSlotLogDecision.Detail ||
            Decision == MissingSlotLogDecision.DetailAndCap;
        internal bool EmitCap => Decision == MissingSlotLogDecision.DetailAndCap;
    }

    /// <summary>
    /// Unity-thread-only, process-lifetime missing-frame budgets, isolated by catalog variant.
    /// Count every observation until the final distinct detail. Afterwards the stream is frozen:
    /// counts describe the pre-cap interval, not an unknown number of later suppressed misses.
    /// </summary>
    internal sealed class MissingSlotLogBudget
    {
        private sealed class Stream
        {
            internal readonly HashSet<int> Slots = new HashSet<int>();
            internal long Observed;
        }

        private readonly Stream[] streams;
        private readonly int detailLimit;

        internal MissingSlotLogBudget(int variantCount, int detailLimit)
        {
            if (variantCount <= 0) throw new ArgumentOutOfRangeException(nameof(variantCount));
            if (detailLimit <= 0) throw new ArgumentOutOfRangeException(nameof(detailLimit));
            streams = new Stream[variantCount];
            this.detailLimit = detailLimit;
        }

        internal MissingSlotLogResult Observe(int variantIndex, int slot)
        {
            if ((uint)variantIndex >= (uint)streams.Length)
                throw new ArgumentOutOfRangeException(nameof(variantIndex));
            if (slot < 0) throw new ArgumentOutOfRangeException(nameof(slot));
            Stream stream = streams[variantIndex];
            if (stream != null && stream.Slots.Count >= detailLimit)
                return new MissingSlotLogResult(MissingSlotLogDecision.Capped,
                    stream.Slots.Count, stream.Observed);
            if (stream == null) streams[variantIndex] = stream = new Stream();
            if (stream.Observed < long.MaxValue) stream.Observed++;
            bool distinct = stream.Slots.Add(slot);
            MissingSlotLogDecision decision = !distinct ? MissingSlotLogDecision.Duplicate :
                stream.Slots.Count == detailLimit ? MissingSlotLogDecision.DetailAndCap :
                MissingSlotLogDecision.Detail;
            return new MissingSlotLogResult(decision, stream.Slots.Count, stream.Observed);
        }
    }
}
