"""The Pikeman carrier's sprite slots and animation tables, as measured in ../CARRIER_PIKEMAN.md.

Pure Python (no bpy, no PIL), shared by the Blender renderer and the finish, pack and review scripts.
Every number here is copied from CARRIER_PIKEMAN.md; nothing is guessed.

Slot formulas (slot = native image number - 1):
  8-facing blocks:   slot = base + 8 x phase + facing
  1-facing blocks:   slot = base + phase                (front only, facing 3)
The walk's `x` alternates (0x-127x) use the walk formula with the halfway pose between phase p and p + 1.
"""

FACINGS = range(8)
FRONT = 3
FACING_NAMES = ("right-back", "right", "right-front", "front", "left-front", "left", "left-back", "back")
UPDATES_PER_SECOND = 40          # CARRIER_PIKEMAN.md "How a slot is chosen", item 5 (AC Director.cs:85)
PRIMARY_SLOTS = 1142             # 0-253 and 290-1177
ALT_SLOTS = 128                  # 0x-127x
TOTAL_SLOTS = PRIMARY_SLOTS + ALT_SLOTS

# name: (first slot, last slot, base, phases, facings, alt)
BLOCKS = {
    "walk":             dict(first=0, last=127, base=0, phases=range(0, 16), facings=FACINGS, alt=False),
    "walk_x":           dict(first=0, last=127, base=0, phases=range(0, 16), facings=FACINGS, alt=True),
    "celebrate":        dict(first=128, last=191, base=120, phases=range(1, 9), facings=FACINGS, alt=False),
    "idle":             dict(first=192, last=221, base=191, phases=range(1, 31), facings=(FRONT,), alt=False),
    "sit":              dict(first=222, last=253, base=221, phases=range(1, 33), facings=(FRONT,), alt=False),
    "melee_up":         dict(first=290, last=353, base=282, phases=range(1, 9), facings=FACINGS, alt=False),
    "melee_level":      dict(first=354, last=417, base=346, phases=range(1, 9), facings=FACINGS, alt=False),
    "melee_down":       dict(first=418, last=481, base=410, phases=range(1, 9), facings=FACINGS, alt=False),
    "dig":              dict(first=482, last=601, base=474, phases=range(1, 16), facings=FACINGS, alt=False),
    "death_back":       dict(first=602, last=793, base=594, phases=range(1, 25), facings=FACINGS, alt=False),
    "death_back_arrow": dict(first=794, last=985, base=786, phases=range(1, 25), facings=FACINGS, alt=False),
    "death_forward":    dict(first=986, last=1177, base=978, phases=range(1, 25), facings=FACINGS, alt=False),
}


def slot(block, phase, facing):
    b = BLOCKS[block]
    if tuple(b["facings"]) == (FRONT,):
        assert facing == FRONT, (block, facing)
        return b["base"] + phase
    return b["base"] + 8 * phase + facing


def slot_name(block, phase, facing):
    """The carrier sprite this frame replaces: body_pikeman-N, or body_pikeman-Nx for a walk alternate."""
    return f"body_pikeman-{slot(block, phase, facing)}{'x' if BLOCKS[block]['alt'] else ''}"


def all_slot_names():
    """The 1,270 names the native file holds: 0-253 and 290-1177, plus 0x-127x."""
    names = [f"body_pikeman-{n}" for n in range(0, 254)] + [f"body_pikeman-{n}" for n in range(290, 1178)]
    names += [f"body_pikeman-{n}x" for n in range(0, 128)]
    assert len(names) == TOTAL_SLOTS
    return names


def block_frames(block):
    """(phase, facing, slot name) for every frame of a block."""
    b = BLOCKS[block]
    return [(p, f, slot_name(block, p, f)) for p in b["phases"] for f in b["facings"]]


def _self_check():
    seen = {}
    for block in BLOCKS:
        for p, f, name in block_frames(block):
            assert name not in seen, (name, block, seen.get(name))
            seen[name] = block
        b = BLOCKS[block]
        slots = [slot(block, p, f) for p, f, _n in block_frames(block)]
        assert min(slots) == b["first"] and max(slots) == b["last"], (block, min(slots), max(slots))
    assert sorted(seen) == sorted(all_slot_names()), "blocks do not tile the carrier's 1,270 slots exactly"


_self_check()


# --------------------------------------------------------------------------- timing (review movies)
# Each table entry shows for delay + 1 updates. Tables list phases in play order.

def _r(a, b):
    step = 1 if b >= a else -1
    return list(range(a, b + step, step))


IDLE_TABLES = {   # delay 0; bit 0 of +0x380 picks the table
    "bit0_clear": _r(1, 15) + _r(15, 1) + _r(1, 30) + _r(30, 15) + _r(16, 30) + _r(29, 1),
    "bit0_set": _r(1, 30) + _r(30, 1) + [1] * 36,
}
assert len(IDLE_TABLES["bit0_clear"]) == 120 and len(IDLE_TABLES["bit0_set"]) == 96

CELEBRATE_TABLES = {   # delay 4
    "bit0_clear": [5, 5, 6, 6, 7, 7, 8, 8] * 2,
    "bit0_set": [1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2],
}

SIT_TABLES = {   # delay 2; sub-state order sit down, rest A, rest B, (rest A, rest B ...), stand up
    "sit_down": _r(1, 15) + [14, 13, 12],
    "rest_a": _r(12, 17) + [17, 17] + _r(18, 27) + [27, 27, 27] + _r(28, 32) + [32] * 34,
    "rest_b": (_r(12, 22) + [22] * 6 + _r(23, 26) + _r(28, 32) + _r(12, 17) + [17] * 5 + _r(18, 26) + _r(28, 32)
               + [32] + [12, 12, 12] + _r(13, 27) + [27] * 3 + _r(28, 32)),
    "stand_up": _r(12, 1),
}
assert [len(SIT_TABLES[k]) for k in ("sit_down", "rest_a", "rest_b", "stand_up")] == [18, 60, 78, 12]

MELEE_VARIANTS = [   # delay 2; variants 0, 1, 2, 3 in turn
    [2, 3, 4, 4, 3, 2, 1],
    [1, 2, 3, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1],
    [2, 3, 4, 4, 3, 2, 1],
    [5, 6, 6, 7, 7, 8, 8, 8, 8, 8, 8, 3, 2, 1, 1],
]
assert sum(len(v) for v in MELEE_VARIANTS) == 44

DIG_TABLE = _r(1, 15)                      # delay 3; fill plays _r(15, 1)
DEATH_TABLE = _r(1, 23) + [24] * 60        # delay 2; 83 entries: 1-23 once, the corpse (24) for 60 entries
assert len(DEATH_TABLE) == 83


def timeline(block):
    """[(phase, updates), ...] for one pass of a block's review movie at carrier timing."""
    if block == "idle":
        return [(p, 1) for p in IDLE_TABLES["bit0_clear"]]
    if block == "celebrate":
        return [(p, 5) for p in CELEBRATE_TABLES["bit0_set"] + CELEBRATE_TABLES["bit0_clear"]]
    if block == "sit":
        seq = SIT_TABLES["sit_down"] + SIT_TABLES["rest_a"] + SIT_TABLES["rest_b"] + SIT_TABLES["stand_up"]
        return [(p, 3) for p in seq]
    if block.startswith("melee_"):
        return [(p, 3) for v in MELEE_VARIANTS for p in v]
    if block == "dig":
        return [(p, 4) for p in DIG_TABLE]
    if block.startswith("death_"):
        return [(p, 3) for p in DEATH_TABLE]
    if block == "walk":
        # One phase per movement step, about 3 updates at the Pikeman's default speed (CARRIER_PIKEMAN.md,
        # "Walk"). The primary/x split on screen is not resolved offline: shown as 2 updates on the primary
        # and 1 on the x halfway frame (see timeline_walk_with_x).
        return [(p, 3) for p in range(16)]
    raise KeyError(block)


def timeline_walk_with_x():
    """[(block, phase, updates)]: each walk phase for 2 updates, then its x alternate for 1."""
    out = []
    for p in range(16):
        out += [("walk", p, 2), ("walk_x", p, 1)]
    return out
