using System;
using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>R3 double pokes plus R6 overhead, using the simulation clock and an eight-update native tail.</summary>
    internal static class HopliteCombatSequence
    {
        internal const int Phases = 32, Facings = 8, Pitches = 3, Variants = 3;
        internal const int TotalSlots = Phases * Facings * Pitches * Variants;
        internal const int TailUpdates = 8, PairUpdates = 74, CycleUpdates = 148;

        internal static bool TryTail(uint start, uint current, out int tail)
        {
            uint elapsed = unchecked(current - start);
            tail = (int)elapsed;
            return elapsed < TailUpdates;
        }

        internal static bool TrySlot(int nativeSlot, int state, int variant, int counter, int substep,
            int tail, out int slot)
        {
            slot = -1;
            if (state != 106 || nativeSlot < 290 || nativeSlot > 481 || variant < 0 || variant > 3 ||
                counter < 0 || substep < 0 || substep > 2) return false;
            bool longer = (variant & 1) != 0;
            int tick;
            if (tail >= 0)
            {
                if (!longer || counter < 15 || counter > 16 || tail >= TailUpdates) return false;
                tick = 66 + tail;
            }
            else
            {
                if (counter >= (longer ? 15 : 7)) return false;
                tick = counter * 3 + substep + (longer ? 21 : 0);
            }
            int kind, phase;
            if (tick < 45)
            {
                kind = variant < 2 ? 0 : 1;
                phase = tick <= 9 ? Round(tick * 6, 9)
                    : tick <= 30 ? 6 + Round((tick - 9) * 15, 21)
                    : 21 + Round((tick - 30) * 10, 15);
            }
            else
            {
                kind = 2;
                int overhead = tick - 45;
                phase = overhead <= 13 ? overhead : 13 + Round((overhead - 13) * 18, 16);
            }
            phase = Math.Min(31, phase);
            int pitch = (nativeSlot - 290) / 64, facing = (nativeSlot - 290) % Facings;
            slot = ((kind * Pitches + pitch) * Phases + phase) * Facings + facing;
            return true;
        }

        private static int Round(int numerator, int denominator) => (numerator + denominator / 2) / denominator;
        internal static bool IsCompleteAtlas(IList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != TotalSlots) return false;
            var seen = new HashSet<int>();
            foreach (FrameEntry frame in frames)
                if (frame.Alternate || frame.Slot < 0 || frame.Slot >= TotalSlots || !seen.Add(frame.Slot)) return false;
            return true;
        }
    }
}
