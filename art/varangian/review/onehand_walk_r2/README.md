# Varangian one-handed walk R2 (sword and shield; one-handed axe and shield)

State: **PROPOSED** (2026-10-06, Claude Code, Opus 5.5). Author review pending. No sprites, atlas or install.

R2 corrects the legs and boots of [R1](../onehand_walk_r1/README.md) (commit 58ee5d6c) after the author's note
"The feet/toes of the boots and knee placement is a little strange" (relayed by the lead, 2026-10-06, with "We'll need
to go over all the movements again"). Upper body, weapon carry, timing, donor and cloak method are unchanged from R1.

## What the author saw, measured on the approved rest these walks start from

`verify_sword_rest_baseline.json` (fresh reopen of `helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend`):

| | Left leg | Right leg |
|---|---|---|
| Boot turn (heel-to-toe on the mesh; + is the left toe out, - the right toe out) | -0.8 degrees (turned the wrong way) | -21.5 degrees |
| Knee off the hip-ankle-boot plane | 6 mm | 65 mm (bowed outward) |
| Toe joint past its bind angle (24.3 degrees) | +6.4 degrees (curled) | +6.4 degrees (curled) |

R1 inherited the curled toes (it kept the rest toe joints) and took its knee direction from the donor.

## Changes in R2

- **Toes**: the toe joint sits at its bind angle in flat stance (0 to 4.4 degrees past bind at the edge of heel-off),
  and bends only at push-off while the heel rises and the ball stays on the floor (up to 33 degrees), easing back
  over about four frames after toe-off.
- **Boots**: flat stance uses the bind boot orientation (sole flat with its natural toe spring), each boot turned out
  7 degrees measured on the mesh: left +7.0 to +7.1, right -7.0 to -7.0 in every flat-stance sample.
- **Knees**: the leg solve keeps the knee in the plane of hip, ankle and boot direction (knee over the toes):
  at most 0.1 mm off that plane in all 121 samples, both legs.
- **Stance knee bend**: the pelvis height follows a natural stance target (about 9 degrees at heel strike,
  16 at loading, 7 by mid-stance), limited by a 5 degree reach on both legs. Where the trailing leg cannot reach its
  donor foot, the heel rises further about the ball (up to 5.8 degrees). Measured: flat-stance knee 8.8-18.2 degrees,
  swing peak 78 degrees, pelvis bob 3.7 cm (R1: knees 14-79 with 33-45 degrees at loading, bob 7.6 cm).
- Weapon carry, arm swing, chest, head, cloak method: as R1. Fresh native Cloth bake for the new body motion.
- **Skirt over the thighs** (found in the new leg close-ups; R1 and the walk built on the approved outfit had it
  too): the trouser thighs pierced the quilted team-cloth skirt when a leg swung forward (the trousers and skirt are
  one mesh, `Varangian_Armour_Torso`). In the walk copies only, `panel_fit.py` lets each front skirt panel follow its
  thigh part of the way (0 at the belt to 60 % at the hem, fading out over 4 cm at the hip line; moves up to 20 mm),
  as per-frame bind-space shape keys; the approved mesh, weights and materials are unchanged. Letting the back panels
  follow too pushed them into the baked mantle (74 pairs), so they stay. A second step that tucked the trousers under
  the skirt (`layer_fit.py`) flickered at the hem edge (45 mm frame-to-frame steps) and was dropped; its scene is kept
  as `*_layer_rejected.blend`.

## Checks (fresh reopen of the saved scenes)

`verify_{sword,axe}.json`, `pops_{sword,axe}.json`, `cloth_checks_{sword,axe}.json`, `clearance_{sword,axe}.json`,
`manifest.json`.

- Native leg guards and rest bind intact; loop seam 1e-6; grip and strap matrix error below 1e-6.
- Boot soles: lowest point -3.7 mm, highest per-frame minimum +3.2 mm.
- Weapon to legs: nearest point 75 mm (sword), 60 mm (axe); weapon/body crossings 0 (grip contact as in the rest).
- Shield/bracer 104 pairs and shield/upper-arm armour up to 43 (rest 39), as R1; shoulder wrap/torso 4 pairs.
- Pop detector (loop wrapped, cloak vertices included): largest 2.44x, the heel-strike foot and toe roll
  (4.7 degrees per frame); calf 2.24x at the end of swing; toe straightening after toe-off 16 degrees in one frame
  (2.24x). Cloak, weapon and shield at most 1.5x; cloak closing step 7.6-8.8 mm against 5.7-6.0 mm typical.

## Review media (production path)

Every frame 0-59, 2000 ms per GIF: `onehand_walk_r2_{sword,axe}_{game,close,side,legs_front,legs_side}.gif`.
`legs_front` and `legs_side` are the requested close-ups below the belt. Decoded per-frame sheets
`*_decoded.jpg` and six-facing phase sheets `*_phase_NNN.jpg`.

## Known limitations

- Mid-swing foot up to 5.7 degrees from the donor's foot orientation (native ankle limit).
- Cloth is not an exact period (last 15 frames cross-faded into the previous cycle, as R1).
- In-place loop; runtime cadence and travel untested; no sprites.
- Recipe: as R1 plus `prepare.py` (boot calibration) before `fit.py`; `render.py <review> <key> loops <views>`.
