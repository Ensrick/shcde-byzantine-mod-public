# One deliberate thrust — candidate R1

The author reports the installed double attack as too fast and spastic, even at
slower game speeds, and selected **one deliberate thrust**. This candidate has
a slower wind-up, one extension, and a full recovery. Its proposed duration is
1.65 seconds at normal speed: wind-up to 0.40 s, extension at 0.75 s, release at
0.85 s, recovered at 1.45 s, then a short guard pause. All three attack heights
use this timing. Both feet remain in the fighting stance.

The source scene is the immutable approved buckle/helmet look, fingerprinted in
`edit_contract.json`. The installed underarm anchors are B3 phases 1–3 and B4
phase 4 (see `game_ready_r1/motion_preservation.json`). They are preservation
inputs, not evidence of animation quality. Their human-authored whole-body
references are Quaternius CC0 UAL1 `Punch_Cross` and UAL2 `OverhandThrow`; these
are generic attack references, not an exact spear-thrust capture. This is a
limited adaptation with newly authored timing, not a fresh donor retarget.
The overhead strike and rapid regrip are omitted from this new cycle.

## Reproduce

Run Blender 4.4 headlessly with two threads, `--factory-startup`, and
`--python-exit-code 1`, using these scripts in order:

1. `build.py`: three 67-sample JSON actions and `out/hoplite_single_thrust.blend`.
2. `audit.py`: fresh-reopen protection and sampled motion/contact checks.
3. `render.py -- --still`: inspect extension from game/side views first.
4. `render.py --`: Cycles review at the proposed timing, every other tick.
5. `compose.py` with standard Python/Pillow/NumPy: red team tint and GIFs.

The render uses the production Hoplite lighting/material path, with 16 Cycles
samples for review, metallic helmet/buckle and the accepted sleeve color. It
fits fixed cameras across every pitch/sample, including the full spear. Team
tint uses the same beauty/mask RGB multiplication as the sprite atlas.

## Evidence and limits

`audit.json` compares all 21 source meshes and 21 materials, 65 rest bones,
40 original finger rotations, original scales and nine existing actions.
The source remains unchanged. Analytic leg matrix assignment introduced tiny
scale decomposition drift during building; the builder now restores original
scale channels after every solve and before saving.

399 half-tick pose samples and 201 integer-tick triangle-contact samples cover
the three heights. The tested spear/body, spear/shield and shield/body contact
counts are zero. Right wrist swing peaks at 7.49 degrees, and the shaft remains
aligned to the knuckle row. Sole clearance is at least 0.79 mm above the review
floor; ankle drift is below 3.92 mm (less than 0.23 game pixels). Own grip and
shield-strap contacts are recorded separately. The left wrist metric measures
bind-relative rotation, not anatomical bend. These checks are sampled, not
swept collision detection or whole-body anatomical certification.

## Review and future game work

**Pending author review. No sprite export, runtime/audio change or installation.**
Clips are in `review/single_thrust_r1_2026-10-02/`. Each GIF plays one 1.65-second
cycle, with both game and side views. They show proposed motion and timing,
not actual in-game playback. Approval of existing animations does not approve
this new candidate.

Native state 106 currently alternates 0.525-second and 1.125-second variants;
merely interpolating those tables would retain the frantic short attacks.
A future exact-Hoplite visual route could pair each short/long variant into
one 1.65-second cycle. The long variant's counter-3 sound event aligns with
the proposed 0.75-second extension; the earlier short event needs coordinated
handling. Native damage cadence must be preserved. Tagged identity, sub-update
clock, interruption/fallback, sound synchronization and state 107 building
attacks remain separate implementation/verification work after art review.
