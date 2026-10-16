using System;
using System.Collections.Generic;
using System.Linq;
using ByzantinePreview;

internal static class HopliteAttackChecks
{
    internal static void Check(Action<bool, string> report)
    {
        bool valid = true;
        for (int variant = 0; variant < 4; variant++)
        for (int pitch = 0; pitch < 3; pitch++)
        for (int facing = 0; facing < 8; facing++)
        {
            int duration = variant == 0 || variant == 2 ? 21 : 45;
            int kind = variant == 3 ? 2 : variant == 1 ? 1 : 0, previous = -1;
            for (int tick = 0; tick < duration; tick++)
            {
                valid &= HopliteAttackSequence.TrySlot(290 + pitch * 64 + facing, 106, variant,
                    tick / 3, tick % 3, out int slot);
                int phase = (slot / 8) % 32;
                valid &= slot % 8 == facing && slot / 256 == kind * 3 + pitch && phase >= previous;
                if (tick == 0) valid &= phase == 0;
                if (tick == 9) valid &= phase == 9;
                if (tick == duration - 1) valid &= phase == 31;
                previous = phase;
            }
            valid &= !HopliteAttackSequence.TrySlot(290 + pitch * 64 + facing, 106, variant, duration / 3, 0, out _);
        }
        report(valid, "Three attack styles fit all four native windows, eight facings and three pitches; full extension on native counter 3, complete recovery by the last update.");
        valid = true;
        for (int facing = 0; facing < 8; facing++)
        for (int tick = 0; tick < 28; tick++)
        {
            valid &= HopliteAttackSequence.TrySlot(354 + facing, 107, 99, tick / 4, tick % 4, out int slot);
            valid &= slot / 256 == 1 && slot % 8 == facing;
            if (tick == 12) valid &= slot / 8 % 32 == 9;
            if (tick == 27) valid &= slot / 8 % 32 == 31;
        }
        report(valid && !HopliteAttackSequence.TrySlot(290, 107, 0, 0, 0, out _) &&
            !HopliteAttackSequence.TrySlot(354, 104, 0, 0, 0, out _) &&
            !HopliteAttackSequence.TrySlot(354, 106, 4, 0, 0, out _) &&
            !HopliteAttackSequence.TrySlot(354, 106, 0, 0, 3, out _),
            "Building attacks stay within the native 28-update pass; unrelated states and invalid clock samples are rejected.");
        var frames = Enumerable.Range(0, HopliteAttackSequence.TotalSlots).Select(s => new FrameEntry(s, false, 0, 0, 0, 1, 1, .5f, .5f, 64)).ToList();
        valid = HopliteAttackSequence.IsCompleteAtlas(frames);
        frames[1] = frames[0]; valid &= !HopliteAttackSequence.IsCompleteAtlas(frames);
        report(valid && !HopliteAttackSequence.IsCompleteAtlas(null), "Private attack art requires all 2,304 unique normal slots; partial or duplicated art is rejected.");
    }
}
