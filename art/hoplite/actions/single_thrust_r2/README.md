# Three deliberate stabs, deeper pullback — R2 candidate

Author: "Have him pull back a bit more before the strike and give me a second
variant of this stab too", followed by **"3 attack animations total"**.
R1 is an immutable comparison checkpoint awaiting this correction, not an
approved quality reference. R2 has three single-strike variants, each with
level/up/down aim data:

| Variant | Visible difference | Proposed normal-speed cycle |
| --- | --- | --- |
| 1, low | Spear hand draws back another 14 cm before the original underarm strike | 1.65 s |
| 2, high | Higher chamber and thrust, with a slightly shorter reach | 1.65 s |
| 3, overhand | Deliberate raise, pullback behind shoulder, one overhand stab, controlled return | 2.15 s |

Low/high chamber at tick 16, extend at 30, release at 34, recover by 58 and
loop at 66 (40 Hz). Overhand raises to 16, chambers at 26, extends at 42,
releases at 46, returns to guard by 82 and loops at 86. Its recovery follows
the solved preparation/strike path in reverse. No double attack is retained.
These are proposed visual durations, not installed playback.

## Inputs and protected work

`edit_contract.json` fingerprints the original approved buckle/helmet scene
and B3/B4/R1 pose inputs. The installed underarm preservation anchors are
B3 phases 1–3 and B4 phase 4; overhand uses B3's body/arm preparation anchors.
Human-authored coordination references beneath those data are Quaternius
CC0 UAL1 `Punch_Cross` and UAL2 `OverhandThrow`. They are generic body-motion
references, not an exact spear capture. This is a bounded adaptation, not a
fresh donor retarget. Existing AI-modified inputs are not quality certificates.

Original geometry, UVs, weights, material nodes/textures, rest skeleton,
scales, original fingers and nine original actions remain protected. All
installed sprites, audio, runtime, deaths and shadow-free climbing are untouched.
No changes to shared animation helpers or to other units.

## What the probes caught

- A fixed palm orientation at a deeper chamber caused 15–49-degree wrist
  swings. `fit_probe_fixed_roll.json` retains that failed internal probe.
  The new solve permits rotation around the shaft and bounded inclination,
  with hard wrist/reach/bend gates and complete-arm branch preferences.
- Reusing the old phase-6 arm with the current cuirass buried the forearm
  inside it. The raise now uses an outward bend guide and a slightly wider
  hand target. `probe_raise.py` checks the actual selected forearm/hand mesh
  against the cuirass; its 1,409 selected vertices are nonempty.
- Independent local bone interpolation swept the overhand spear through the
  shield even though angular continuity passed. `collision_probe_initial.json`
  retains the earlier skirt/forearm failures. The final overhand targets the
  world palm/shaft line through preparation and the strike, carries the previous
  upper arm, forearm and hand as continuity guides, then returns along the
  solved path. A straight endpoint or an angular bound alone did not establish
  a usable weapon path.
- The deeper downward underarm chamber initially put the spear tip 5 mm below
  the floor. Raising that chamber target 3 cm preserves its pullback and gives
  at least 25 mm sampled clearance. The anchor solve now rejects ground contact
  using actual spear vertices; the saved-file audit checks them every half tick.

These are local findings and implemented controls for this asset; they do not
establish a general anatomical solver. Original fingers and the measured palm
mount remain unchanged. New action rows normalize/sign-align quaternions
without the old compatibility helper's accumulated norm drift.

## Reproduce and inspect

With Blender 4.4 headlessly, `--factory-startup -t 2 --python-exit-code 1`:

1. `build.py -- --probe` checks all nine anchor sets before baking.
2. `build.py` builds `out/hoplite_three_thrusts.blend` and nine JSON actions.
3. `audit.py` freshly reopens the scene and records preservation/contact data.
4. `render.py -- --still` renders chamber/extension from front, side,
   three-quarter/game angles and a labeled shield-hidden diagnostic.
5. `render.py -- --still --before` renders the old R1 chamber with matched
   cameras/scene/lighting for the pullback comparison.
6. `render.py -- --pitch level`, then `up` and `down` produce the clips. The
   three independent pitch jobs may run together, two CPU threads each.
7. Run `compose.py` with standard Python/Pillow/NumPy to team-tint and verify GIFs.

`build.py -- --overhand-only` is a scoped rebuild of the three overhand actions
in an existing R2 scene; it preserves low/high actions. A full rebuild remains
the primary recipe. `--low-down-only` rebuilds just that action;
`render.py -- --pitch down --variant low` uses the existing fixed clip cameras.
Still proofs use a separate folder so they cannot overwrite clip frames.
Review renders use the production Cycles node/material,
lighting and metallic-helmet path at 16 beauty/4 mask samples. CPU rendering
avoids repeated GPU kernel initialization for these small review frames. The
final sprite export has not happened.

## Saved-file evidence and limits

`audit.json`: 21 source meshes/materials, 65 rest bones, 40 original fingers,
source scales and nine original actions preserved. 1,317 half-tick pose samples
and 663 integer-tick contact samples cover every variant/aim combination.
Tested spear/body, spear/shield, shield/body and right forearm/hand-to-cuirass
triangle intersections are zero. Right wrist swing stays under 7.50 degrees;
ankle drift is under 3.92 mm (under 0.23 game pixels), soles at least 0.79 mm
above the review floor. Both local and actual armature-space arm rotation
steps are recorded. Original grip contacts are reported separately.

These are sampled surface/landmark/continuity checks, not swept collision,
physical balance, cloth simulation or complete anatomical certification. Left
wrist measurement is bind-relative rotation, not anatomical bend. Numerical
passes do not constitute human animation approval.

**R2 pending author review.** Clips and matched proofs live in
`art/hoplite/review/single_thrust_r2_2026-10-02/`. Every GIF has an actual
decoded duration and source fingerprint in `preview.json`. The private game
route, selection among three variants, interrupted actions, hit-sound timing
and state 107 building attacks remain implementation/verification work after
approval. Native damage cadence must be preserved.
