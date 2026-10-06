# R51 Mameluke gallop barding: the Cataphract's cloth physics and form, 2026-10-05

Author: "The horse armor part in the front doesn't open when the horse gallops as well. We'll need the proper
armor physics and form from the Cataphract"

Status: BLOCKED at the recipe's loop-closure gate. The approved-settings native bake opens the front at the gallop,
but the front piece does not come back to the same state after one cycle: its raw seam is 175.7 mm, over the
unchanged 60 mm closure limit (hind 56.9 mm passes). No closed loop was made. The review media below come from the
**unclosed** native bake and are evidence only. Nothing is installed, no game files, no sprites.

## 1. What the Mameluke barding is (barding_inspection.json, scene_probe.json)

- R6 front / R7 hind raw meshes are **identical** to the Cataphract R43 objects that the approved R53 capture evaluated:
  4,274 / 4,257 vertices, 3,086 quads each, the same face lists, 0.0 m coordinate difference, the same UVs,
  the same weights in every vertex group, the same group names. Pin source groups `R15_Upper_Armor_Attachment` and
  `Full_upper_barding` are present (2,064 vertices over 0.5 each); trunk bones Body/Torso/Torso2/Torso3/Back exist.
- The modifier stacks are also identical: MASK (`R6_Anatomical_Front` / `R6_Anatomical_Hind`), ARMATURE
  (`Follow_verified_horse_skin`), SUBSURF SIMPLE 1 (`Dense_upper_fit`), SHRINKWRAP nearest-surface-point to
  `Kenchoo_Barding_Collider` (+32 mm, group `Full_upper_barding`), SOLIDIFY 5 mm centred with rim. Capture-style
  evaluation (SUBSURF/SOLIDIFY off) gives 591 / 2,162 vertices, the counts in the R53 capture.
- R53 `capture.py`'s `i//129` row labels assume the raw 33x129 grid. They are applied to the masked 591 / 2,162-vertex
  evaluated mesh, so they don't index rows there, and `native_physics.py` then clears that group and refills it from the
  source groups before use. They never reach the solver, so they are not reproduced.
- Only the material differs: the Mameluke's effective slot is OBJECT-linked
  `R35_Ruddy_gold_Mameluke_Helmet_Metal_Cataphract_Varangian_Steel`, and its hem trims display
  `Mameluke_Horse_Armor_Gold_Edging_R15` (data fallback `Cataphract_R10_Rider_Matching_Hem_Leather`).

Form, current Mameluke (R50) vs approved Cataphract (R53 `render.py`):

| | Mameluke R50 | Cataphract R53 approved |
|---|---|---|
| Motion | armature skin only (no cloth) | native Blender Cloth, played back per phase |
| Subdivision | SIMPLE 1 before the shrinkwrap | SIMPLE 1 after simulation |
| Thickness | 5 mm, centred, rim | 4 mm, outward (`offset=1`) from the collision-tested inner surface |
| Edges | independent Surface-Deform trims: `R10_Hind_Leather_Hem`, `R15_Split_Front_Leather_Hem`, `R15_Open_Front_Seam_Leather` | those hidden; 18 mm leather strips rebuilt each frame from the simulated lower border (z < 1.18), 2 mm off, 3 mm thick |
| Front slit in the gallop | **5.0 mm at every phase** (both lips carry the same weights) | opens 10-244 mm at the hem over its canter |

R50 scene defect, found on the way (not fixed in R50, which is not edited): R50 appends R6/R7 but not their shrinkwrap
target `Kenchoo_Barding_Collider` or the R15 trims' `Cataphract_R15_Unthickened_Front_Driver`. Both arrive as hidden
dependencies still deformed by the Mameluke file's own `AnimalArmature.001`, so they never gallop. In R50 the upper
barding is shrinkwrapped onto a non-galloping horse (up to 105 mm standing, 148 mm at gallop phase 8), and the
front hem/seam leather follow a non-galloping driver. R49's `render_bow.py` appends the same list without the
collider, so its riding renders have the same binding.

## 2. Pipeline (all run from the shcde-byzantine-mod root; one Blender job at a time)

    $W = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r51'
    $BR = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
    $R42 = 'D:\CodexArt\shcde-mameluke-design\design_r42\Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend $R42 -Script "$W/inspect_barding.py" -Tag claude_mameluke_r51_inspect
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend $BR -Script "$W/probe_scene.py" -Tag claude_mameluke_r51_probe
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend $BR -Script "$W/capture.py" -Tag claude_mameluke_r51_capture -TimeoutSec 3000
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script "$W/physics.py" -Tag claude_mameluke_r51_physics -TimeoutSec 14400
    py -3 $W/close_loop.py                      # REFUSES: front seam 175.7 mm > 60 mm
    py -3 $W/measure_opening.py
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend $BR -Script "$W/render.py" -Tag claude_mameluke_r51_render_raw -TimeoutSec 5400 -ScriptArgs "cache=raw,step=2,modes=shot+cycle+stills"
    py -3 $W/compose.py raw
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script "$W/settle_diagnostic.py" -Tag claude_mameluke_r51_settle_diag -TimeoutSec 7200 -ScriptArgs "cycles=20"

- `mameluke_scene.py`: a copy of `design_r50/render_back_carry.py`'s setup (Border Rider `riding_shot_r80` pipeline,
  R42 body and horse gear re-pointed to `Shared_Humanoid_CC0_Rig` / `AnimalArmature`, back carry), plus a
  name-to-appended-object map (R42 names that collide arrive as `.001`) and `pose(t, mode, upper_t)`.
- `capture.py`: R53 `capture.py` + `walk_current_r49/barding.py`'s trunk-only skin. Records R50's barding as-is per
  phase (before), re-points the barding collider, installs the trunk skin, captures 32 phases
  `t = i*0.8/32` of `lower(s, t, 0)` for R6/R7 (SUBSURF/SOLIDIFY off) and the colliders; saves templates.
- `physics.py`: R53 `native_physics.py` armour branch + `simulate_armor.py` + `fit_sewn_envelope.py`, unchanged numbers:
  mass 7.5 kg, quality 16, air damping 3, tension/compression 2500, shear 1500, bending 80, all damping 30, pin group
  from the source groups (median-z cutoff, 0.08 band, 0.35 distributed goal), pin stiffness 25, goal friction 8, wind
  0.15 / weight 0.03, collision quality 8, gap 18 mm, self-collision 2 mm, collider thickness 9/2 mm, damping 0.8,
  friction 6; hind sewn-crown 2-cut refinement, sewn-panel triangulation, initial fit, moving sewn-target fit (55 mm),
  sewn-face envelope fit; 10 settling cycles, last 33 samples (frames 321-353).
- `close_loop.py`: R53 `close_armor.py` (half-cosine drift removal, 60 mm armour limit), paths only.
- `render.py`: R53 `render.py` form and leg-contact verification in the Mameluke scene; `cache=raw` renders the
  unclosed native samples into `review_raw_unclosed/` (sample 32 differs from sample 0, so each 0.8 s wrap jumps).
- `settle_diagnostic.py`: DIAGNOSTIC ONLY, more settling cycles on the identical setup (not the approved 10).

## 3. Deviations from the Cataphract recipe, and why

1. Scene and gait: the Border Rider reference scene with the R42 Mameluke appended (R50's setup), and the Border Rider
   gallop `lower(s, t, 0)` (Quaternius `Horse_Gallop`, 32 phases, 0.8 s, 40 Hz), instead of the R43 Cataphract scene and
   the registered canter. This is the requested gait.
2. Rider upper body held at the forward shot's t = 0 pose for every captured phase. The shot lasts 4 s, so letting it
   run would make the colliders non-periodic over the 0.8 s loop. The legs come from the gallop (`lower`).
3. Rider collider: Mameluke lamellar R8 + mail liner (8 faces) + the same Varangian bracers/greaves/boots R2 + gloved
   hands R2 (Cataphract: Varangian torso R1 + the same boots and hands). Horse (7,422 vertices) and saddle seat,
   pommel and cantle (3,718) are the same objects and counts as R53.
4. Scene binding: `Kenchoo_Barding_Collider` re-pointed to the scene horse (armature `AnimalArmature`, parent
   `Horse_Turntable`), as R50's own `retarget()` does for appended objects. Afterwards it matches the galloping horse
   body to 0.0 mm (phase 8). Without this, the captured upper barding would be shrinkwrapped onto a non-galloping horse.
5. Trunk-only skin installed at R50's stationary reference pose (native idle 16), not the R43 file's frame 0.
   Armature-stage rest change is 0.15 mm (float32 rounding of the solved coordinates; gate 0.5 mm). The later
   nearest-surface shrinkwrap flips up to 6.7 mm on 5 hind vertices. The same flip happens with the Cataphract's own
   `barding.py` in the untouched R42 scene (7.8 mm), so it is how the recipe behaves.
6. Physics runs in an empty factory scene from saved templates, not the reopened captured scene. There is no cloak,
   plume or helmet, so the armour carries no cloak-collision modifier and there is no helmet proxy. Armour collision
   uses the same Horse + Rider + Saddle collection. Settling is set to 10 directly (R53's setup wrote 8, then
   `simulate_armor.py` re-set 10).
7. Hind pins 2,078 of 3,860 (R53: 2,075 of 3,857). The pin cutoff is the median z at captured phase 0, which is a
   gallop pose here.
8. Edge strips take the hem's effective (displayed) material, `Mameluke_Horse_Armor_Gold_Edging_R15`, not
   `data.materials[0]` (the Cataphract leather). The Mameluke re-colours through OBJECT-linked slots. There is no R53
   team palette pass; R42 materials are kept as in R50. Leather edge selection: front 123 of 140 boundary edges below
   1.18 m (Cataphract 124 of 140), hind 172 of 422.
9. In-between frames interpolate linearly between loop samples (R53's preview uses LINEAR shape keys).

## 4. Measured results

| | front seam | hind seam | front max frame step | slit at hem (min-max) | widest |
|---|---|---|---|---|---|
| Cataphract R53 canter (approved) | 24.0 mm | 25.6 mm | 203 mm | 10-244 mm | phase 14 |
| Mameluke R50 (before) | - | - | - | 5.0-5.0 mm | none |
| Mameluke R51 native gallop, unclosed | **175.7 mm (fails 60 mm)** | 56.9 mm | 178 mm | 99-261 mm | phase 22 |

- No NaNs and no explosion: collider loops are continuous across the 31-to-0 wrap, and frame steps are comparable to R53.
- 197 of 591 front vertices drift more than 60 mm between cycle end and start. All are on the right front panel
  (x 0.04-0.40, y -0.86 to -0.42, z 0.66-1.20). At every sampled phase the rider's right lower leg/boot
  (x 0.25-0.38, y -0.63 to -0.38, z 0.80-1.14) is within 40 mm of them. Rider legs (z < 1.3) are within 30 mm of
  3-16 front vertices per phase, against 0-2 for the Cataphract (rider collider below z 1.3 spans x -0.35 to 0.38 in
  the Border Rider seat; the Cataphract's spans -0.45 to 0.48). Mean front departure from its pin targets is 73 mm (Cataphract 18.9 mm).
- Rendered-surface leg check (R53 method, 4,482 leg vertices / 7,838 triangles): front 0 contacts in all 33
  samples; hind 5 triangle pairs at phase 4 (R53 reached 0).
- The slit never closes below 99 mm in the gallop (R53 canter closes to 10 mm).

Settling diagnostic (DIAGNOSTIC ONLY, `settle_diagnostic.json`, identical setup, 20 cycles): more settling does not
make the front periodic. Its cycle-to-cycle phase-0 drift stays at 86-177 mm for cycles 2-20 and never goes under 60 mm.
The hind swings between 30 and 108 mm and is under 60 mm in only 9 of those 19 cycles. The rerun's cycle-10 seam
(front 103.5 mm, hind 104.0 mm) also differs from the approved-settings bake (175.7 / 56.9 mm) on identical inputs.
The contact-driven state is sensitive to run-to-run solver differences, so the hind's 56.9 mm pass is not robust either.

## 5. Review files (D:/CodexArt/shcde-mameluke-design/design_r51/review_raw_unclosed/)

- `mameluke_gallop_barding_shot.gif`: R50 forward shot riding, game (0,.866,-.5) + side (-1,0,-.12), target
  (0,0,1.55), ortho 4.25, every 2nd of 120 frames at 30 fps; barding from the unclosed samples (jump at each wrap).
- `mameluke_gallop_barding_cycle.gif`: the 32 simulated phases, game + side + front close-up, with the slit width.
- `mameluke_front_opening_before_after.png`: R50 as rendered vs R51 at phase 22 (widest), game/side/front.
- Inputs and bakes: `capture.npz`, `Captured_Gallop_R51_Templates.blend`, `Native_Physics_{Setup,Baked}_R51.blend`,
  `physics_input.npz`, `native_physics_raw.npz` in `D:/CodexArt/shcde-mameluke-design/design_r51/`.

## 6. Unresolved

- The closure gate blocks a reviewable loop. The evidence points to persistent contact between the Mameluke's right
  leg/boot and the right front panel. Possible directions all change the approved recipe or the rider fit, so they
  are the author's/lead's decision: rider leg clearance from the front panel, a rider collider without the legs, or a
  different rider pose. More settling alone does not help (see the diagnostic).
- Hind rendered-surface contact at phase 4 (5 pairs).
- Lance variant only. Sabre variant, other actions (stationary, walk, other aims), bow case/scabbard against the moving
  barding, and sprite export are not checked. The R50/R49 binding defect (section 1) is reported, not fixed.
