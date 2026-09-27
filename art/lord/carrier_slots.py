"""Exact native Lord slot-to-action contract for the rough Byzantine Lord.

The primary atlas has 1,680 slots. The native walk and armed walk also have
256 x alternate sprites sampled halfway between primary walk phases.
All phases are one-based in the saved Blender actions.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    action: str
    frame: int
    facing: int
    held_sword: bool
    dropped_sword: bool = False


WALK = "Lord_Rough_Calm_Walk"
ARMED = "Lord_Rough_Armed_Walk"
GREET = "Lord_Rough_Greet"
MELEE = "Lord_Rough_Melee"
DEATH = "Lord_Rough_Defeat"
INSPECT = "Lord_Rough_Inspect"


def native_slot(slot: int, alternate: bool = False) -> Sample:
    if not 0 <= slot <= 1679:
        raise ValueError(f"Lord slot outside native atlas: {slot}")
    if alternate and slot >= 256:
        raise ValueError(f"Lord x alternate exists only for walk slots: {slot}")
    facing = slot % 8
    if slot < 256:
        armed = slot >= 128
        phase = ((slot % 128) // 8)
        return Sample(ARMED if armed else WALK, 2 * phase + (2 if alternate else 1),
                      facing, armed)
    if slot < 640:
        return Sample(GREET, (slot - 256) // 8 + 1, facing, False)
    if slot < 1200:
        return Sample(MELEE, (slot - 640) // 8 + 1, facing, True)
    if slot < 1216:
        # The native tables never request these two phases. Fill both with guard.
        return Sample(MELEE, 70, facing, True)
    if slot < 1440:
        phase = (slot - 1216) // 8 + 1
        return Sample(DEATH, phase, facing, phase < 21, phase >= 21)
    return Sample(INSPECT, (slot - 1440) // 8 + 1, facing, False)


def validate_contract() -> dict:
    primary = [native_slot(i) for i in range(1680)]
    alternates = [native_slot(i, True) for i in range(256)]
    expected = {WALK: 32, ARMED: 32, GREET: 48, MELEE: 70,
                DEATH: 28, INSPECT: 30}
    for sample in primary + alternates:
        assert 1 <= sample.frame <= expected[sample.action], sample
        assert 0 <= sample.facing <= 7, sample
        assert not (sample.held_sword and sample.dropped_sword), sample
    assert len(primary) + len(alternates) == 1936
    assert len({(s.action, s.frame) for s in primary + alternates}) == sum(expected.values())
    return {"primary": len(primary), "alternates": len(alternates),
            "total": len(primary) + len(alternates), "action_frames": expected}


if __name__ == "__main__":
    print(validate_contract())
