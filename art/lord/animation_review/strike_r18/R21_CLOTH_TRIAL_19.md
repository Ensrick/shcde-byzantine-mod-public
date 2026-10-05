# Lord R21 cape cloth, trials 10-19 (Claude, 2026-10-05)

State: **PROPOSED** (trial 19). Author review pending. No sprites, no export, no install.
Continues [the Codex hand-off](../CLAUDE_HANDOFF_2026-10-05.md) from trial 9. The R21 motion
is unchanged; only the cape simulation's collider setup and cloth settings changed.
Issue: ISSUES.md L-01 (Lord animation polish).

## What was wrong in trial 9 (measured)

1. **Sleeve colliders lost the arm's motion.** They were a per-frame Geometry Nodes convex hull.
   Its vertex count changed between frames (12 and 18 distinct counts for the left and right
   sleeve). Blender's Collision modifier re-initialises when the count changes, so it has no
   velocity for the arm and the rising arm passed through the cape (review frames 184-220).
2. **The visible jacket was not a collider.** `Male_Peasant_Body` is the gilded jacket seen
   over the shoulders and upper chest, not a hidden body: a flat-green diagnostic render shows
   it outside the armour there. The cape crossed it at every frame (74-465 triangle pairs).
   Around 22-41 cape vertices sat 15-32 mm inside it at the collar and shoulders. Ray tests
   confirm the jacket's faces point outward.
3. **Belt, waist cushion and head were not colliders.** Trial 9 crossed each of them briefly.

## Trials

All trials start from `Lord_R21_Waist_Attack_PRE_CLOTH.blend` (SHA-256 `990005ba...`). They use
the trial 9 sheet, pins, 60-frame settle and gravity-only solver. Script: `cloth_r21_t10.py`,
mode `trialNN`. Folders: `D:/CodexArtBackups/lord-attack-r21/cloth_trial_NN/`. Sampled crossings
are every 10 frames against each trial's own collider list. Loop gap is the cape's distance
between motion frame 0 and motion frame 160.

| Trial | Change from previous | Sampled crossings | Loop gap mean / p95 | Result |
|---|---|---|---|---|
| 10 | actual closed sleeve meshes as colliders; belt, waist, head colliders; collision quality 8 | helmet, belt, sleeve | 31.9 / 71.6 cm | rejected: arms carry the whole cape up over the helmet |
| 11 | collider friction 8 -> 2 | belt, waist | 12.1 / 33.7 cm | rejected: hem tucks through the open belt band; cape twists into a band |
| 12 | friction 5; belt and waist as closed convex envelopes | none | 10.8 / 32.0 cm | rejected visually: flap flutters out at the end, crumpled back |
| 13 | friction 2, bending 0.4 -> 4 | sleeve, arm | 4.6 / 9.0 cm | not used |
| 14 | friction 5, bending 4 | arm at 172-184 | 3.6 / 8.6 cm | good drape; arm crossing remains |
| 15 | trial 14 + quality 24 / collision 12 | none | 3.6 / 11.3 cm | superseded by 19 (jacket still not a collider) |
| 16 | trial 14 with bending 2 | sleeve, arm | 5.0 / 12.0 cm | not used |
| 17 | trial 14 with 15 mm sleeve thickness | sleeve, arm, head | 5.8 / 11.7 cm | not used |
| 18 | trial 15 + jacket collider and jacket fit | sleeve, arm, bracer, jacket | 3.3 / 7.3 cm | not used: the higher quality did worse here |
| **19** | **trial 14 + jacket collider; initial sheet and sewn collar goals fitted 8 mm outside the jacket (67 vertices moved, max 37 mm)** | **none** | **2.3 / 4.7 cm** | **proposed** |

Trial 19 settings: Blender 4.4 Cloth, quality 18, collision quality 8, mass 0.02, air damping 3,
tension and compression 40, shear 25, bending 4, collider friction 5. Collision distance 8 mm,
self-collision 3 mm, gravity only, wind and other effectors zero. 37 sewn collar and clasp pins.
Colliders:
- arms, legs, jacket, head, both bracers and helmet parts;
- both sleeves (actual closed meshes, 8 mm outer thickness);
- articulated skirt;
- closed constant-topology envelopes for the lamellar torso, belt and waist cushion.

The cloth result is sensitive to settings (trial 18 differs from 19 only in solver quality and is
worse), so trial 19 is one solve that passes, not a proven-robust setup.

## Trial 19 checks (actual coverage)

| Check | Coverage | Result |
|---|---|---|
| Display bake equals raw solver output | every integer review frame 60-220, Solidify off | max error 3e-8 m |
| Cape against every rendered mesh (31 objects) | every integer frame 60-220 | clear except the gold chest clasp (frames 98-173, up to 46 pairs) and its emblem (109-167, up to 19 pairs) |
| Native R13 guard, equipped grips, boots, jacket topology (`audit_r21.py cloth_trial_19`) | 641 quarter-frame samples, motion 0-160 | 0 failures; min elbow 27.0006 deg, max grip error 2.83 mm, topology 2619/3460. Identical to the pre-cloth motion audit, so the motion is unchanged |
| Asset preservation against R20 (`preserve_r21.py cloth_trial_19`) | meshes, UVs, weights, images, materials, rig, hierarchy, all 33 source actions | pass; additions are the solver, the bake and the collider copies only |

Not covered: fractional frames for the cape (the bake interpolates linearly between solver
frames), and any game-camera or native-scale view.

## Remaining, stated plainly

- **Chest clasp.** During the bend, the cape's front gathers into the gold clasp disc. Four to six
  of the crossing vertices are sewn pins at the clasp, and the free cloth beside them passes into
  the disc. In close-ups it reads as fastened at the clasp, but it is a crossing, not cloth lying
  behind the disc. The clasp is not a collider; making it one would fight the pins.
- **Sleeve tops inside the jacket (pre-existing, not the cape).** The red sleeves cross the
  jacket at every frame (about 280-420 pairs per side), so small red specks show on the jacket
  shoulders in close-ups. This comes from the model and motion, before cloth.
- **Loop join.** The cape differs by 2.3 cm on average (4.7 cm at the 95th percentile, 10.3 cm
  at most) between the first and last frame. In game, Melee A hands over to B, then C and B, so
  the cape at the end of A should become the starting state of B's simulation.

## Review package

`D:/CodexArtBackups/lord-attack-r21/cloth_trial_19/review/`, built by
`claude_package_r21.py 19`:
- four-view, front, quarter, side and rear GIFs at 15 fps, 81 frames, 5.34 s, with labels;
- contact sheets every 10 motion frames;
- `manifest.json` with SHA-256 for every input frame and output.

Frames are Eevee renders, 300x400, from `render_r21.py fast:quarter,side,rear,front`.

Close-ups: `claude_closeups_clasp/`, plus the trial 9 to 14 diagnostic close-ups in their own
folders.

Hashes: review scene `fc8af55a...b0e633`, native setup `2a22c036...c8f596`, raw capture
`4d8f9978...2afc2ed` (full values in `cloth_report.json`).

## Tools added

- `claude_probe_r21.py`: read-only probes.
  - `timeline`: every-frame crossings against all rendered meshes, plus collider vertex counts.
  - `locate`: which body region each crossing is in.
  - `depth`: cape depth under the jacket, plus a normal-orientation ray test.
  - `bakecheck`: bake against raw output.
  - `closeup[:frames[:shoulder|waist|collar|clasp]]`: the collar region paints the jacket
    flat green in memory.
  - `sleeve_jacket`: sleeve against jacket crossings.
- `claude_compare_trials.py`: sampled crossings and loop gap per trial (system Python).
- `claude_package_r21.py`: GIFs, sheets and manifest.
- `audit_r21.py`: now takes `cloth_trial_NN` and reads that trial's own report (the hand-off's
  noted defect).

## Lessons (local measurements, not general rules)

- A Blender collider must keep a constant vertex count. A live convex hull silently drops
  continuous collision. Check `len(evaluated.vertices)` across frames.
- Before excluding a mesh as "under the armour", check it with a flat diagnostic colour. The
  Lord's `Male_Peasant_Body` is a visible outer garment at the shoulders.
- Open thin bands (the belt) let cloth tunnel through. A closed constant-topology envelope held
  the hem.
- Collider friction 8 carried the mantle up with the arms, and friction 2 let it slide and twist.
  Friction 5 with bending 4 kept the mantle spread.
