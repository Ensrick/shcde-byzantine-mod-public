using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Read-only visual routing from the native clock; never advances counters or damage.</summary>
    internal static class HopliteAttackSequence
    {
        internal const int Phases = 32, Facings = 8, Pitches = 3, Variants = 3;
        internal const int TotalSlots = Phases * Facings * Pitches * Variants;

        internal static bool TrySlot(int nativeSlot, int state, int variant, int counter, int substep,
            out int slot)
        {
            slot = -1;
            if (nativeSlot < 290 || nativeSlot > 481 || counter < 0 || substep < 0) return false;
            int duration, delay, kind, contact;
            if (state == 106)
            {
                if (variant < 0 || variant > 3) return false;
                duration = variant == 0 || variant == 2 ? 21 : 45;
                delay = 3; contact = 9;
                kind = variant == 3 ? 2 : variant == 1 ? 1 : 0;
            }
            else if (state == 107)
            {
                if (nativeSlot < 354 || nativeSlot > 417) return false;
                duration = 28; delay = 4; contact = 12; kind = 0;
            }
            else return false;
            if (substep >= delay || counter >= duration / delay) return false;
            int elapsed = counter * delay + substep;
            int phase = elapsed <= contact
                ? (elapsed * 9 + contact / 2) / contact
                : 9 + ((elapsed - contact) * 22 + (duration - 1 - contact) / 2) / (duration - 1 - contact);
            int pitch = (nativeSlot - 290) / 64, facing = (nativeSlot - 290) % Facings;
            slot = ((kind * Pitches + pitch) * Phases + phase) * Facings + facing;
            return true;
        }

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
