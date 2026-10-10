using System;

namespace ByzantineUnits
{
    /// <summary>
    /// R72: full approved melee actions at one pose per simulation
    /// update. Native combat counters, damage and random selection are untouched.
    /// Old atlases fall back to their existing art until dense banks are present.
    /// </summary>
    public static class SentinelMeleeAnimation
    {
        public const int First = 28672, PatternStride = 2048;
        public const int ChopPhases = 64, SweepPhases = 64;
        public const int SweepFirst = First + ChopPhases * 8;
        public const int JoinPhases = 16, ChopToSweepFirst = First + (ChopPhases + SweepPhases) * 8;
        public const int SweepToChopFirst = ChopToSweepFirst + JoinPhases * 8;
        public const int CycleUpdates = ChopPhases + SweepPhases + 2 * JoinPhases;
        public const int MaxSlot = First + 6 * PatternStride + CycleUpdates * 8 - 1;
        public const int UpdatesPerSecond = 40;

        public struct State
        {
            internal bool Initialized;
            internal int Global, Owner;
            internal long Started, LastTick;
        }

        public static int ArtSlot(ref State state, long tick, int global, int owner,
            int nativeSlot, int facing, int fallback, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            int digOwner = owner == 12 || owner == 124 ? 124 : owner == 13 || owner == 125 ? 125 : 0;
            if (digOwner != 0 && global > 0 && facing >= 0 && facing <= 7 &&
                nativeSlot >= 1048 && nativeSlot <= 1175)
            {
                int digBank = SentinelSlots.Pattern(global) * PatternStride;
                int digFirst = First + CycleUpdates * 8;
                if (!hasFrame(digFirst + digBank) || !hasFrame(digFirst + digBank + 511))
                { state = default; return fallback; }
                int nativePhase = (nativeSlot - 1048) / 8;
                int elapsed = (digOwner == 124 ? nativePhase : 15 - nativePhase) * 4;
                if (!state.Initialized || state.Global != global || state.Owner != digOwner || tick < state.LastTick)
                    state = new State { Initialized = true, Global = global, Owner = digOwner,
                        Started = tick - elapsed, LastTick = tick };
                state.LastTick = tick;
                int digPhase = (int)((tick - state.Started) % 64);
                if (digOwner == 125) digPhase = 63 - digPhase;
                int digChosen = digFirst + digBank + digPhase * 8 + facing;
                return hasFrame(digChosen) ? digChosen : fallback;
            }
            if (global <= 0 || (owner != 106 && owner != 107) ||
                nativeSlot < 792 || nativeSlot > 887 || facing < 0 || facing > 7)
            {
                state = default;
                return fallback;
            }
            if (!state.Initialized || state.Global != global || state.Owner != owner || tick < state.LastTick)
                state = new State { Initialized = true, Global = global, Owner = owner,
                    Started = tick, LastTick = tick };
            state.LastTick = tick;
            int bank = SentinelSlots.Pattern(global) * PatternStride;
            // Gate the whole pair; never start a dense chop with no dense sweep.
            if (!hasFrame(First + bank) || !hasFrame(First + bank + ChopPhases * 8 - 1) ||
                !hasFrame(SweepFirst + bank) || !hasFrame(SweepFirst + bank + SweepPhases * 8 - 1) ||
                !hasFrame(ChopToSweepFirst + bank) || !hasFrame(SweepToChopFirst + bank) ||
                !hasFrame(First + bank + CycleUpdates * 8 - 1)) return fallback;
            int phase = (int)((tick - state.Started) % CycleUpdates);
            int first;
            if (phase < ChopPhases) first = First;
            else if (phase < ChopPhases + JoinPhases) { first = ChopToSweepFirst; phase -= ChopPhases; }
            else if (phase < ChopPhases + JoinPhases + SweepPhases) { first = SweepFirst; phase -= ChopPhases + JoinPhases; }
            else { first = SweepToChopFirst; phase -= ChopPhases + JoinPhases + SweepPhases; }
            int chosen = first + bank + phase * 8 + facing;
            return hasFrame(chosen) ? chosen : fallback;
        }
    }
}

