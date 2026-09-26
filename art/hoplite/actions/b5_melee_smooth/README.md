# Hoplite B5 melee smoothing data candidate

This is an **offline pose and table plan**, not rendered or installed art. It
uses the B4 longer-reach candidate as its anchor poses and leaves approved B3,
the game, `SpriteSwap.cs`, sound and damage untouched. All three spear pitches,
all eight body phases, the static power-grip digits and the native four-variant
play order are retained. The B4 phase-4 reach remains the only pose change from
B3; B5 adds samples between those poses.

Run from the repository root with standard Python:

```powershell
py -3 art/hoplite/actions/b5_melee_smooth/generate.py
py -3 art/hoplite/actions/b5_melee_smooth/verify.py
```

`candidate.json` contains 25 bone quaternions and root/pelvis locations for
each native phase and each needed transition. `generate.py` interpolates every
bone on the shortest quaternion arc and each location linearly. It uses the
saved B4 poses directly, checks the B3 reference, and records both source
hashes so `verify.py` rejects a stale plan. No Blender or third-party library
is required for these data checks.

## Table mapping

State 106's delay 2 gives three updates per entry. At sub-update 0, show the
exact table pose. At sub-updates 1 and 2, show the one-third and two-thirds
samples toward the **next entry in the same variant**. A repeated phase holds
the same pose. The final entry of each variant also holds: the native terminal
update and first entry of the next variant need a live trace before a safe
cross-variant transition can be selected. There are 44 entries per pitch, and
10 directed, changing transitions per pitch. Variant 3's last held phase 8
before phase 3 explicitly uses `8_to_3_t1_of_3` and `8_to_3_t2_of_3`.

State 107 attacks buildings with level-pitch frames and **four** updates per
entry. Its separate route uses quarter, half and three-quarter samples across
the seven-entry table. Its terminal phase 1 holds until native building damage
and sound occur at the end of the pass. State 107 is a separate visual QA item.

The state 106 native hit sound stays on counter 3: phase 4 in variants 0–2,
phase 7 in variant 3. Each of those counters starts on the exact B4 key pose.
The native melee damage call remains independent and runs at its existing
cadence. The plan makes no attempt to delay, suppress or reschedule it.

## What the data check proves

For every changing table edge, `verify.py` checks all 25 bone rotations and
root/pelvis locations across the three or four displayed update steps. It
checks shortest-path angular continuity, equal-sized location steps, exact
anchor starts, table coverage, held entries, the 8→3 regrip, hit-sound anchor
phases and B3/B4 provenance. The largest state 106 bone turn is the regrip's
right forearm: 138.33° between key poses, distributed to at most 46.11° per
update. The pelvis location change across that edge is 106.1 mm, distributed
to at most 35.4 mm per update. These are local rig measurements, not a claim
about rendered screen-space pixels or perceived speed.

## Remaining work before any runtime route

The plan has not been rendered. Shortest-arc bone interpolation can still move
the spear through the hand or body, unlock a planted foot, or put the shield
into the face between key poses. B4's static-pose clearance checks do not
cover these new samples. Render and check every pitch, facing and intermediate
pose, especially 8→3, before considering a private atlas. A future renderer
route also needs a verified way to read the native sub-update clock, variant,
table counter, pitch and facing for exact-tagged Hoplites, plus correct fallback
on identity loss, renderer reuse, save reload and preview failure. The existing
`SpriteSwap.cs` has not been changed to do this.

This divides the same native three-update (75 ms at 40 updates/s) movement
into smaller visual steps; it does **not** make an attack slower. The native
short and long thrust variants remain about 0.53 and 1.13 seconds. Slowing
them requires separate tagged-only timing, damage-cadence and sound work and
an in-game review. Review the B4 reach by itself first; then review this B5
visual interpolation as the next single animation change. The carrier timing
and damage evidence is in [`CARRIER_PIKEMAN.md`](../../CARRIER_PIKEMAN.md).
