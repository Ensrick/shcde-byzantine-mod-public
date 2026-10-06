# Lord R23 strike: straight raise, straight hit (Claude, 2026-10-05)

State: **PROPOSED**. Author review pending. No sprites, no export, no install. Issue: ISSUES.md L-01.
Builds on [R22](R22_ELBOWS_FOLLOW_THROUGH.md) (0ac83f96).

Author direction 2026-10-05 on R22: "When raised for the overhead, the position of the mace and
hands isn't right, it should be straighter, it's tilted off to the side too much. We want a clean
strike."

## What R22 measured (claude_measure_r22.py, mace_side_deg)

- **Hands.** Centred within 3 cm.
- **Mace lean, raise.** 15-20 deg toward his right at the top of the raise.
- **Mace lean, finish.** The follow-through ended pointing 65 deg to his right.

## What limits a straight strike (walk diagnostics in strike_r23.py, nothing saved)

- **Straight raise: no limit.** Upright (80-88 deg), under 1 deg of lean, hands centred.
- **Straight hit: works, but bottoms out.** With a hard no-lean rule the mace stops at about
  40-44 deg up.
  - The binding constraint is the sleeve-to-cuirass clearance: the upper arms meet the convex
    shell around the lamellar torso. The hands and forearms keep 17-39 cm to spare. The left
    wrist also sits at the approved limits.
  - More wrist range (a +-70/+-40 diagnostic) still bottoms at about 35 deg.
  - Relaxing the sleeve margin (diagnostic) reaches 11 deg, but the guard then reports the left
    upper arm cutting into the actual cuirass: visible clipping.
  - Moving the strike plane 8-16 cm to his left changes nothing.
  - Conclusion: a dead-straight, deep finish drives this Lord's arms into his armour.

## Author decision

Asked, the author chose **"Straight hit, curve after"**:
- an upright, centred raise;
- dead straight through the hit;
- only the follow-through eases toward his right hip.

## Method (strike_r23.py, from strike_r22.py)

- **Path start.** The designed path takes over from the start of the raise (p 6-34), not from the
  top.
- **Raise.** The haft's heading turns from the R13 guard's diagonal to straight ahead. The raise
  goes to a near-vertical, centred top in front of the forehead (path key p=38: hands 82 cm
  above the pelvis, 40 cm forward, centred, mace at 85 deg).
  - A first version raised it directly above the head (85 cm up, 30 cm forward).
  - That pinched the cape's right shoulder flap between his arm and head at the top: eight
    cloth settings all touched there.
- **No-lean rule.** A no-lean rule (W_SIDE) holds the haft in the body's centre plane from the
  raise through the hit. It is released over p 60-80, so the follow-through can ease right.
- **Soft elbows.** The 22 deg floor now applies through the raise as well. An earlier R23 build
  locked the right elbow at the top.
- **Recovery timing.** Re-timed so the mace lifts over 15 frames, slower than the hit. An earlier
  build lifted it 39 deg in 5 frames. Knots:
  - frames 80-98: p 103-72
  - frames 98-114: p 72-55
  - frames 114-130: p 55-38
  - frames 130-148: p 38-0
  - frames 148-160: hold
- **Kept from R22.** Elbow-in pull, approved wrists, per-frame solves with 10 deg/frame step
  limits, and the return to the exact starting guard.
- **Between-frame repair.** `repair_between_r23.py` re-fitted six between-frame grip slips (53.5,
  130.25, 138.25, 138.5, 138.75, 142.5).

## Result (claude_measure_r22.py)

| Phase (frames) | Mace pitch | Sideways lean | Hands centre |
|---|---|---|---|
| Guard (0-15), R13 unchanged | 15 deg | 53 deg to his right (R13 diagonal) | 3 cm |
| Top of the raise (35-45) | 86-88 deg | under 1 deg | 1-3 cm |
| Through the hit (50-60) | 68 to 44 deg | -1 to +2 deg | 1-3 cm |
| Follow-through end (75-85) | 25 deg | 36-38 deg to his right (R22: 65) | under 1 cm |

Elbow spacing: 28-30 cm through the raise and hit (R22: 29-31), 36 cm at the follow-through end.
The recovery lifts the mace back to upright over frames 115-130, then lowers it into the guard
over frames 135-148.

## Checks (actual coverage)

| Check | Coverage | Result |
|---|---|---|
| R16 guard with the approved wrists (`audit_r23.py motion`) | 641 quarter-frame samples, frames 0-160 | 0 failures; min elbow flex 15.9 deg, max grip error 3.91 mm, max wrist bend 52.2 deg (bound 53) |
| Same, on the cloth review scene (`audit_r23.py cloth_trial_2`) | 641 quarter-frame samples | 0 failures, same numbers |
| Asset preservation against R20 (`preserve_r23.py cloth_trial_2`) | meshes, UVs, weights, images, materials, rig rest data, hierarchy, all source actions | pass |
| Display bake equals raw solver output | every review frame 60-220 | max error 3e-8 m |
| Cape against all 31 rendered meshes | every review frame 60-220 | see Cloth |

## Cloth

Proposed: **trial 2**, `D:/CodexArtBackups/lord-attack-r23/cloth_trial_2`, mode `r23t2`. Settings:
- quality 24, collision quality 12;
- friction 6, bending 4;
- jacket collider, closed belt and waist envelopes.

At every review frame it is clear of all 31 rendered meshes except:
- **Chest clasp.** The gold clasp (97-193) and its emblem (110-185), as in every earlier trial.
- **Right armpit (review 99-112, motion 39-52).** At the top of the raise the cape's edge passes
  the right jacket shoulder, sleeve and arm, up to 172 triangle pairs.
  - It is free cloth; no sewn pins are involved.
  - Close-ups with the jacket tinted green (`cloth_trial_2/claude_raise_visibility.png`) show no
    visible poke-through: the crossing sits under the raised arm at the armpit.
  - Not fixed by eight cloth settings on the first raise or three on the forward raise.

The cape ends 4.9 cm (mean) from its start, 12.9 cm at the 95th percentile.

Trials 1 and 8 on the final motion each touch the arm in two windows. Earlier trials, against the
superseded raise above the head, are kept as `v4_cloth_trial_N`.

## Files

- Scripts in this folder: `strike_r23.py`, `repair_between_r23.py`, `audit_r23.py`,
  `preserve_r23.py`; `claude_measure_r22.py` now also reports the mace's sideways lean.
- Scenes: `D:/CodexArtBackups/lord-attack-r23/`. Earlier R23 builds are kept with `v1_` to
  `v4_` and `_before_repair` names.
- Review package: `cloth_trial_2/review/`:
  - four-view, front, quarter, side and rear GIFs at 15 fps, 81 frames, 5.34 s;
  - contact sheets;
  - `manifest.json`.
