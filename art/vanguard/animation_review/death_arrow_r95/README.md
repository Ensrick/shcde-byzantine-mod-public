# Vanguard arrow death R95 — guided ragdoll adaptation

Author: "Ok, let's see it. Use ragdolls and guidance. We have done many of these now."
Current appearance comes from the approved R90 Vanguard walk scene, not the legacy
installed atlas. Exact files/hashes and final action are in manifest.json. R90 and
all previously approved scenes remain unchanged. No sprites or runtime deployment.

## Motion and equipment

Reuse the Hoplite R2 arrow-death body bake. Its reference-led onset derives from
Quaternius UAL1 Death01 (CC0), followed by a constrained Blender 4.4 Bullet fall.
R2 locks torso/clavicle segments and limits limb folding; the Hoplite R4 notes
explicitly protect the approved R2 ranged fall. This is an existing preservation
checkpoint, not a claim that every transfer is automatically natural. The current
Vanguard's equipped motion is reviewed independently.

The source and Vanguard FK review rig have exactly matching recorded rest matrices.
Original finger locals, bone lengths/scales, geometry, UVs, weights, armor, helmet,
materials and native guarded rig are retained. Current carry-arm rotations blend
into the body bake through physical frame 12. The body is **not newly simulated**.

Sword and kite shield receive new separate Bullet drops, using actual static mesh
coordinates, 20 substeps, 100 solver iterations, gravity and ground collision.
Release roll is frozen so arm motion does not launch the sword. A small tipping
rotation and outward release velocity guide the drop. The shield's baked translation
then receives a smooth additional 0.4m outward guide between physical frames 4–14
to clear the falling feet. A post-impact guide blends equipment toward a flat
landing over physical frames 24–44, then holds; this suppresses repeated shield
rocking seen in the first complete preview. The early drop retains the Bullet motion.
Body/equipment collision response is disabled, as in the Hoplite source; explicit
equipped checks are necessary. This is offline animation authoring, not game physics.

Death-only equipment copies share the original meshes/materials. The scabbard copy
rotates around its upper belt anchor for ground clearance rather than raising the
corpse. Originals keep their mount and data but are hidden during this death.
A 44cm arrow embeds 8.5cm into a raycast hit on the actual scale cuirass. A small
dark blood pool appears during the settling phases. Existing death sounds are reused.

## Checks and review

verify.py independently reopens the scene and checks original finger locals/scales,
actual visible floor surfaces at 169 samples (half-frame intervals through impact
and extra held poses), corpse-hold stability and released sword/shield surface
intersections against armor, helmet, legs, feet and arms at native phases.
It compares all original mesh/UV/weight, material/image and hierarchy records and
the native rest rig against R90. New prop copies/arrow/blood are allowed additions.
Modifier/constraint graph and continuous collision/anatomical certification are
outside the generic snapshot's scope. Numeric success is not author approval.

render.py uses actual saved materials and atlas lights, with three fixed cameras
fitted across all 24 native poses. compose.py builds GIFs from real Blender pixels
and verifies every decoded phase and stored duration. The mapped native cadence is
75ms per phase, with phase 24 held for four entries; GIFs add a one-second review
hold (3.03 seconds total after GIF rounding). Repeating from corpse
to standing is preview looping, not an animation transition.

Before approval, inspect the complete phase sheets from all three cameras,
especially release, impact and the final body/equipment pose. Export and in-game
acceptance remain separate.

## Reproduction

Use headless Blender 4.4 via ../victory_dig_r70/run.ps1 (that runner's historical
name does not select any R70 motion). Scripts resolve repository files themselves.
Heavy scenes, physics trajectories and frames go to D:/Codex-art-work/shcde-byzantine-mod.
Run serially: inspect.py on R90, build.py on R90, fix_drops.py on the first bake,
then guide_shield.py on the corrected bake and settle_equipment.py on that result.
All scripts use separate outputs.
The historical delivered run additionally used fix_rotation_modes.py; constructors
now explicitly set QUATERNION, so this repair is unnecessary for a new bake.
Follow actual resulting manifest.scene paths; do not assume an old fixed hash.
Run verify.py, render.py, and compose.py against the final recorded scene.

## Rejected passes and process hardening

- Initial release inherited arm rotation and launched the sword; freeze release
  roll and inspect the complete equipped drop.
- Prop copies retained XYZ rotation while receiving quaternion curves. Intended
  floor-clamped matrices looked correct in the builder but saved playback ignored
  their rotation. Constructors and verification now assert matching rotation mode.
- Collider intake now uses original static vertex coordinates and explicitly
  checks that copies have no modifiers/constraints, avoiding evaluated-cache ambiguity.
- The belt sheath penetrated the floor. A death-only anchored rotation solves it
  without modifying the original model or lifting the entire body.
- Once playback rotations were fixed, the kite shield crossed the falling feet at
  four native poses. The retained failed contact report led to the outward guide.

Keep these failed receipts; do not treat them as passing results or weaken checks.
