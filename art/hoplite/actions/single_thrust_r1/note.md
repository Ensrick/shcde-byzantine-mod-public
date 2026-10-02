
### Hoplite single deliberate thrust candidate — 2026-10-02

Author: "the double stab action for attacking is way too fast and looks spastic
in-game even on slower speeds"; selected "One deliberate thrust". Existing
melee approval is superseded for this correction. Build one underarm thrust
with a slower wind-up and full recovery, preserving the current look, three
attack heights, fingers, rest skeleton, scales and unrelated animation work.

R1 candidate: 1.65 seconds at normal speed, wind-up to 0.40 s, extension at
0.75 s, release at 0.85 s, recovered at 1.45 s, then guard pause. The previous
overhead/regrip and second jab are omitted. Uses installed B3 phases 1–3 and
B4 phase 4, with new continuous timing and planted legs. Those inputs are
preservation anchors; the generic human-authored reference clips beneath
them are Quaternius CC0 Punch_Cross / OverhandThrow, not a spear capture.

Fresh-reopen audit preserves 21 meshes/materials, 65 rest bones, 40 fingers,
original scales and nine existing actions. 399 half-tick pose samples and 201
triangle-contact samples: no tested spear/body, spear/shield or shield/body
cuts. Original grip/strap contacts are reported separately. Wrist/ground/loop
and timing metrics are in `actions/single_thrust_r1/audit.json`; these are
sampled contact/proxy checks, not continuous collision/anatomical certification.

R1 PENDING AUTHOR REVIEW. Cycles multi-angle clips for level/up/down:
`art/hoplite/review/single_thrust_r1_2026-10-02/`. Proposed playback only;
not native/in-game playback. Sources: `art/hoplite/actions/single_thrust_r1/`.
No sprite export, game installation, audio or runtime changes this round.
The separate exact-Hoplite timing/sound route and state 107 building attacks
remain implementation work after approval; native damage cadence is protected.
