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
- 197 of 591 front vertices drift more than 60 mm between cycle end and start. All are on the left (+x) front panel
  (x 0.04-0.40, y -0.86 to -0.42, z 0.66-1.20). At every sampled phase the rider's left lower leg/boot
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

Side convention, corrected 2026-10-06: the first R51 report called this the right leg. `rider_labels.json` shows
`thigh_l` at x = +0.09 m, so +x is the rider's (and horse's) left.

## 5. Review files (D:/CodexArt/shcde-mameluke-design/design_r51/review_raw_unclosed/)

- `mameluke_gallop_barding_shot.gif`: R50 forward shot riding, game (0,.866,-.5) + side (-1,0,-.12), target
  (0,0,1.55), ortho 4.25, every 2nd of 120 frames at 30 fps; barding from the unclosed samples (jump at each wrap).
- `mameluke_gallop_barding_cycle.gif`: the 32 simulated phases, game + side + front close-up, with the slit width.
- `mameluke_front_opening_before_after.png`: R50 as rendered vs R51 at phase 22 (widest), game/side/front.
- Inputs and bakes: `capture.npz`, `Captured_Gallop_R51_Templates.blend`, `Native_Physics_{Setup,Baked}_R51.blend`,
  `physics_input.npz`, `native_physics_raw.npz` in `D:/CodexArt/shcde-mameluke-design/design_r51/`.

## 6. Unresolved

- The closure gate blocks a reviewable loop. The evidence points to persistent contact between the Mameluke's left
  leg/boot and the left (+x) front panel. Possible directions all change the approved recipe or the rider fit, so they
  are the author's/lead's decision: rider leg clearance from the front panel, a rider collider without the legs, or a
  different rider pose. More settling alone does not help (see the diagnostic).
- Hind rendered-surface contact at phase 4 (5 pairs).
- Lance variant only. Sabre variant, other actions (stationary, walk, other aims), bow case/scabbard against the moving
  barding, and sprite export are not checked. The R50/R49 binding defect (section 1) is reported, not fixed.

## 7. R51b, author decision 2026-10-06: rider legs out of the collision set

Author: "why can't it just ignore his leg?" Deviation: `rider_labels.py` tags every Rider-collider vertex by dominant rig
bone, and `physics.py colliders=nolegs` drops the 3,884 vertices in the `thigh_l`/`thigh_r` subtrees (lamellar 1,008,
greaves/boots 2,876) and the 5,641 faces touching them. Horse, saddle, armour inputs and all cloth settings are
unchanged. Seams: front 35.8 mm, hind 53.0 mm, both under 60 mm, closed (`loop_closure_nolegs.json`); slit 12-246 mm.
Superseded by R51c after further author feedback.

## 8. R51c, author 2026-10-06: fastened parts get no physics; legs/feet out of collision; feet in the stirrups

Author: "The parts of the horse armor fastened to surfaces tightly don't need physics. The neck part is clipping through
the horses neck. ... The foot is outside the stirrup now too. Probably would've just been better if the physics
ignored his foot"; then "The horses leg is clipping through the armor too".

Why the Mameluke differs from the approved Cataphract canter (`investigation.json`, `investigate_*.py`, read-only on
the Cataphract):
- The feet don't sit in the R6 stirrups. In the Cataphract the ball of each foot is 16 mm from its R6 tread at every
  canter phase. The Mameluke's legs follow the Border Rider gait pose, whose balls sit 84 mm (left) and 116 mm (right)
  inboard of the R6 irons at every gallop phase.
- The boots sit closer to the horse. Mameluke boot x spans 0.15-0.38 (left) and -0.37 to -0.14 (right), against the
  Cataphract's 0.24-0.48 and -0.47 to -0.22. The minimum boot-to-front-panel distance per phase is 26-36 mm, against
  35-58 mm for the Cataphract. The collision gap is 18 mm plus 9 mm collider thickness, so this is constant contact.
- Seat and gait: pelvis mean (0.014, -0.268, 1.499) vs (0.014, -0.268, 1.493). Pelvis bounce is 60 vs 94 mm, Torso2
  bounce 88 vs 127 mm (gallop vs canter). Fore-hoof reach is similar; hind lower-leg heads rise to 0.90 m vs 0.84-0.88 m.
- Pin partition (identical meshes): front 115 shrink-fitted vertices, of which R53 pins 57 (median-z cutoff) and
  simulates 58; hind 760 fitted, 380 pinned, 380 simulated, in both units. The Cataphract therefore also simulates
  part of the fitted upper barding, including 7 of the 36 neck-weighted front vertices.
- Neck clip: R6 vertex 46 is 100% `Head`-weighted, below the pin cutoff (z 1.143 < 1.189), and simulated toward a
  trunk-carried target 218 mm from its head-skinned place. It was 16.7 mm inside the neck at phase 24 (1.3 mm at
  phase 4). The Cataphract canter loop has no detected clip with the same structure (`clip_analysis.json`).

R51c changes (`physics.py colliders=nolegs,partition=fitted`; `render.py cache=r51c*`):
1. Fitted region = `Full_upper_barding` (> 0.5) plus neck-weighted vertices: front 115, hind 760. They are pinned at
   weight 1 to their own R50 stack surface per phase (original skin + shrinkwrap). Blender moves weight-1 pins exactly
   (measured 7e-6 mm), so they carry no physics. `capture_fitted.py` records that surface with the binding fix.
2. Free curtain (front 476, hind 1,402) is simulated with the unchanged R53 settings; legs/feet are out of collision.
3. R50 binding defect fixed for this render (`mameluke_scene.fix_bindings`): `Kenchoo_Barding_Collider`,
   `Cataphract_R15_Unthickened_Front_Driver` and the reins' `Kenchoo_Body_CC0_Gaits_PROOF.001` are re-pointed to
   `AnimalArmature` / `Horse_Turntable`. Measured at phase 8: collider vs galloping body 0.0 mm, driver vs R6 0.0 mm.
4. Stirrups: the Border Rider leg motion is untouched. Each frame, each R6 iron moves rigidly so that ball minus tread
   equals the Cataphract's mean offset (iron shift about 100 mm inward per side). Its leather shears from the
   unchanged saddle anchor (weight 0 at the top to 1 at the iron), and the original tack is hidden. Ball-to-tread is
   16.0 mm at every phase, both sides (was 84 / 116 mm).

Results (`physics_settings_r51c*.json`, `window_selection_r51c20.json`, `review_receipt_r51c20_raw_unclosed.json`):
- Seams: front closes (24.1 mm in the first bake; 17-28 mm in cycles 11-20 of a 20-cycle run). **Hind never passes
  60 mm**: 96.9 mm, then 66.7-129.7 mm in all 11 windows of cycles 10-20. The drifting hind vertices (26 over 60 mm)
  are free curtain on the horse's right hind (x -0.28 to -0.08, y 0.28-0.71, z 0.74-1.14), within 30-37 mm of the
  right hind leg at every phase, i.e. in constant collision contact. The review renders use the best window
  (cycle 18: front 19.7 mm, hind 66.7 mm), UNCLOSED, so the hind jumps up to 67 mm at each 0.8 s wrap.
- Horse-leg gate (R53 leg set, rendered subdivided/thickened surfaces and leather strips; triangle pairs plus
  inside-vertex test): **0 at all 33 samples, front and hind**. The R51 review bake had 5 hind pairs and 1 vertex
  0.5 mm inside the leg/hip region at phase 4.
- Neck: rendered clearance to the horse body is 29.7-31.1 mm at every phase (no clip).
- Body (non-leg) penetration remains on the fitted, unsimulated hind surface, i.e. R50's own skinned + shrinkwrapped
  shell: saddle-cut edge under the cantle, up to 4.4 mm (phases 14-20), and tail-parting edge at the tail root, up to
  18 mm simulated / 21.7 mm rendered (phases 21-23). Applying R53's pinned-region fits to the whole fitted region was
  tried (R51d) and stopped by the recipe's own guard: the hind topmost-surface rule asks 216 mm at vertex 703, phase 4
  (limit 150 mm).
- Boots: with legs out of collision, 15-21 barding vertices per phase lie inside his greave/boot meshes, max 29.6 mm
  (left) and 34.4 mm (right). This is approximate: the boot meshes are open (876 open edges per side).
- Slit at hem 256 mm at its widest (phase 23).

Media (D:/CodexArt/shcde-mameluke-design/design_r51/review_r51c20_raw_unclosed/): `mameluke_gallop_barding_shot.gif`
(forward shot, game + side, shield and lance on the back), `mameluke_gallop_barding_cycle.gif` (32 phases, game/side/
front), `mameluke_r51c_closeups.png` (leg before/after at phase 4, neck side/front at phase 29, both feet in the
re-hung stirrups), with the single stills in `stills/`.

Needs an author/lead decision:
1. Hind loop: the best window misses the gate by 6.7 mm. Options: allow 70 mm hind closure; or keep the hind curtain
   off the right hind leg (R53's 55 mm crown clearance, or a larger hind collision gap). Each changes approved values.
2. R50's fitted hind shell enters the body at the cantle (4.4 mm) and tail root (up to 21.7 mm) in the gallop.
   Options: a larger shrinkwrap offset on those edge groups, or including them in the simulated curtain.
3. Ignoring his legs lets the front curtain pass through his boots by up to 34 mm.

## 9. R51d, author 2026-10-06: resting parts rigid (rigged to the horse), hanging parts cloth

Author decisions on R51c: hind seam 66.7 mm "I don't see a significant issue" (accepted); shell dipping into the body
"make the armor resting on the surfaces of the top of the horse rigid (like they're securely fastened/rigged) and then
let the hanging parts hang naturally"; front curtain inside his boots "Accept it".

### The reusable rule: `rigid_partition.rigid_barding()` (pure numpy; the Cataphract port calls the same function)

    rigid_barding(ref_barding, body_phases, body_faces, exclude_body_vertices, ref_phase, offset, max_gap,
                  min_normal_z, force, normal_radius=.06, clear_radius=0., clear_margin=.008)

Inputs: barding vertices at one reference phase (n,3), horse body vertices at every phase (k,m,3) plus faces, body
vertices the armour may not rest on, optional forced-rigid vertices. Output: `rigid` mask, `positions` (k,n,3) for the
rigid vertices, and stats. A vertex is RIGID when, at the reference phase, its nearest point p on the non-excluded body
surface satisfies:
- |x - p| <= `max_gap`, and
- the smooth surface normal at p has n_z >= `min_normal_z` (faces upward or outward), and
- x lies above the trunk's widest line (per 20 mm slice along y: the z of the non-leg body vertex with the largest |x|).

Each rigid vertex is fastened to its triangle: at every phase it sits at the same barycentric point plus `offset`
along the trunk normal averaged within `normal_radius`. A single triangle normal flips where the skinned horse folds,
e.g. the spine crease at gallop phase 8. Hanging vertices become cloth, pinned at the boundary by the caller. The
optional envelope term (`clear_radius`) was tried and rejected (section 9 results); it is off.

Mameluke values (`py -3 rigid_partition.py`; `rigid_partition_r51d.json`): reference = gallop phase 0 of the fitted
surface; excluded body = legs (upper + lower leg weight > .5; shoulder and haunch tops are trunk-weighted and stay);
**max_gap 50 mm, n_z >= 0.1, above the widest line, offset 32 mm** (R50's shrinkwrap offset), force = neck-weighted
front vertices ("neck static").
- Front R6: 84 rigid (62 by rule, plus 22 neck), 507 hanging.
- Hind R7: 702 rigid, 1,460 hanging.
- Versus the old `Full_upper_barding` group: front 82 shared, 33 old-only, 2 new-only; hind 675 / 85 / 27.
- Rigging moves rigid vertices from their designed place by a mean of 3.4 mm (front, max 21) and 4.0 mm (hind, max 54).

Threshold choices, all measured:
- A 75 mm gap with n_z >= 0 put hind vertices on the thighs (down to 31.6 mm inside).
- Adding the widest-line and leg rules fixed that but kept 4 near-vertical-surface vertices (n_z 0.02-0.07). n_z >= 0.1
  removed them.
- 75 mm still pulled some vertices up to 83 mm, and that bake slowed to about 32 s per frame. It timed out at frame
  449/673. 50 mm runs at 0.7 s per frame.
- The envelope (40 mm / 8 mm) raised 48 hind vertices by up to 140 mm and failed the self-check.

### Bake and results (`physics.py colliders=nolegs,partition=geom,cycles=14,keep_cycles=1`; `render.py cache=r51d`)

Kept from R51c: rider legs/feet out of collision, neck static, stirrups re-hung (ball-to-tread 16.0 mm both sides,
every phase), R50 binding fix (collider vs galloping body 0.0 mm, driver vs R6 0.0 mm). Cloth settings are unchanged
R53.
- Seams: cycle 10 front 17.9 / hind 76.3 mm. The earliest later window of the same run that passes 60 mm is cycle
  11: front 40.6 / hind 48.3 mm. It is used (deviation recorded in `window_selection_r51d.json`) and closed with the
  standard 60 mm limit.
- **Rigid parts vs horse body (whole body, legs included): 0 vertices and 0 rendered surface points inside at all 33
  samples.** Front rigid clearance is at least 29.0 mm. The nearest-face-normal sign alone reads -24.9 mm for a hind
  rigid point at phases 15-18, where the parity test says outside. The gate uses normal AND parity.
- Was inside in R51c: tail-root edge up to 21.7 mm (phases 21-23) and cantle edge up to 4.4 mm (phases 14-20). Both
  are 0 now (`mameluke_r51d_partition_and_shell.png`).
- **Horse-leg gate: 0 at 32 of 33 samples. Phase 8: 2 rendered hind triangle pairs cross, with 0 vertices inside**,
  at the croup top (0.03, 0.37, 1.40). That is the horse mesh's own hip fold at gallop phase 8 (hip-weighted triangles
  rising about 50 mm above the croup), poking between shell vertices. Smallest fixes, not applied: a larger constant
  offset only on the croup-top rigid vertices over that fold, or fixing the horse skin fold at phase 8.
- Neck clearance 28.9-30.3 mm. Slit at hem 10-243 mm (widest phase 23). Boots: 13-27 barding vertices inside per
  phase, max 31.4 mm (accepted by the author).

Media (D:/CodexArt/shcde-mameluke-design/design_r51/review_r51d/): `mameluke_gallop_barding_shot.gif`,
`mameluke_gallop_barding_cycle.gif`, `mameluke_r51d_partition_and_shell.png` (partition side / high quarter;
tail-root and cantle before R51c / after R51d), `stills/` (partition game view, neck, feet in stirrups).

## 10. R51e, lead decision 2026-10-06: local lift over the hip fold

Decision: "fix it with a smooth, local extra offset only on the croup-top rigid vertices over the horse's hip fold
(falloff to zero, nothing else moves, no global lift rule), as small as gives zero leg/fold crossings at all 33 phases."

`fold_lift.py` (factory Blender, BVH only) reproduces the leg gate offline: the hind shell (inner surface plus 4 mm
outward) overlapping the horse leg triangles gives 2 crossings at phase 8 and 0 elsewhere, the same as the render. The
lift is `rigid_partition.local_lift()`: amount * (1 - (r/R)^2)^2, with r the reference-phase distance to the centre
(the crossing shell vertices 143, 144, 188, 189; centre (0.066, 0.267, 1.452)), and exactly 0 beyond R. It is added to
those rigid vertices' constant offset along their rig normal (`rigid_barding(extra_offset=...)`).
- Smallest clearing value: **4 mm at R = 0.10 m**, so 45 croup-top rigid vertices lift by at most 3.6 mm.
- None of them shares a face with a hanging vertex, so **no re-bake**. The R51d closed loop is kept, and only those
  pinned rigid positions change (pinned vertices equal the rig). Files: `fold_lift_r51e.json`,
  `loop_closure_r51e.json`, D:/.../`*_r51e.*`.

All gates re-checked (`render.py cache=r51e`, `review_receipt_r51e.json`):
- Horse-leg gate: **0 triangle pairs and 0 inside vertices at all 33 samples, front and hind.**
- Rigid parts vs the whole horse body: 0 vertices and 0 rendered points inside, all samples.
- Seams: R51d cycle-11 window, 40.6 / 48.3 mm raw, closed.
- Neck 28.9-30.3 mm; feet 16.0 mm from the re-hung treads; bindings 0.0 mm; boots up to 31.4 mm (accepted).

Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51e/`mameluke_gallop_barding_shot.gif` and
`mameluke_gallop_barding_cycle.gif`.

## 11. R51f, author 2026-10-06: whole hind top surface rigid and taut

Author: "I see the rear of the horse still has the armor on it's butt flying upwards. It's not securely attached on
the top surface where it ought to be rigged and taut." Evidence in R51e: 50 hanging hind vertices above z 1.128 and
behind y 0.3 lift up to 105 mm off the horse (phases 23-29, worst 25-26).

### Partition (`py -3 rigid_partition.py out=r51f`, `rigid_partition_r51f.json`)
Front unchanged (R51d rule). Hind:
- proximity `max_gap` 150 mm and **no normal test** (the rear slope faces backward);
- above **one hindquarters widest line** (`widest_level`): z 1.128 m, from the non-leg body vertex with the largest
  |x| over y 0.1-0.8, at (0.304, 0.301, 1.128);
- legs excluded from resting and binding;
- rigid vertices fastened at 32 mm with `keep_tangent=0.015`.

Result: 836 rigid / 1,326 hanging, including 49 of the 50 flying rump vertices (the 50th sits on the line).
Self-check: at least 5.7 mm outside the whole body at every phase. Rig lift-off: at most 35.3 mm from the nearest
horse surface (offset 32 mm).

What the rule had to learn (documented in the `rigid_partition` docstring for the Cataphract port):
- Thigh-inclusive widest line rejected: 11 thigh-side vertices up to 31 mm inside the swinging legs.
- Per-slice trunk lines rejected: they fall to z 0.61 at the tail root, or rise to z 1.22 at y 0.45-0.55.
- Plain nearest-point snapping collapsed rest-pose outliers onto one point (min edge 0.0 mm, 4 degenerate
  cloth-boundary triangles). The cloth exploded on the first step (seam 827 m; 6.8 km with a Gaussian carry), with a
  1.4 m jump on frame 2.
- Keeping the rest tangential offset fixes that (min edge 0.13 mm, no degenerate boundary triangles). Uncapped, it
  left rigid vertices up to 88.6 mm off the horse; capped smoothly at 15 mm (tanh) the maximum is 35.3 mm.

### Cloth start (lead decision): harmonic extension (`physics.py start=harmonic`)
The rigid snap displacement is extended into the hanging curtain by a harmonic solve (uniform graph Laplacian, rigid
vertices fixed, hem free). The displaced mesh is the start and rest shape, and the curtain goals shift by the same
constant (mean 64 mm, max 237 mm in the test). Cloth settings are unchanged R53; no pin ramp was needed.

### Bake, window and closure
- `cycles=24, keep_cycles=1`. Window scoring (`window_gate.py`, `window_gate_r51f0.json`): leg crossings 0 in every
  window except cycle 22 (13 front). Hind seams 73-198 mm; best **cycle 21** (front 18.3, hind 73.1 mm).
- Closing the 73 mm hind drift with the half-cosine pushed the curtain into the legs (272 crossings, phases 19-30). So
  the **hind stays unclosed** (visible seam about 73 mm; the author accepted about 67 mm, "I don't see a significant
  issue") and the front is closed (18.3 mm). Recorded in `loop_closure_r51f0.json` (`raw_pieces=R7`).
- Hip-fold check (`fold_lift.py src=r51f0,part=r51f,dst=r51f`): 0 crossings, lift 0.

### Gates (`render.py cache=r51f`, `review_receipt_r51f.json`), all 33 samples
- Horse legs: **0** triangle pairs, 0 vertices inside. Nothing inside the horse body on any rendered surface.
- Rigid parts inside the horse: **0** vertices and 0 rendered points.
- Rigid lift-off (new): max gap **35.3 mm hind, 32.0 mm front**, against a 32 mm offset (+3.3 mm).
- Neck 28.9-30.3 mm; feet 16.0 mm from the re-hung treads; bindings 0.0 mm. Front slit up to 253 mm. Barding inside
  his boots up to 35.2 mm (accepted).

Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51f/ (`mameluke_gallop_barding_shot.gif`,
`mameluke_gallop_barding_cycle.gif`, `mameluke_r51f_rump_before_after.png` = R51e vs R51f, rear three-quarter, phase 25).

## 12. R51g, author 2026-10-06: "The parts HANGING should have physics. The parts RESTING should REST."

Time-boxed, no re-bake. R51f's hanging cloth is kept. `make_r51g.py` replaces the R51f resting hind vertices with ONE
solid shell per phase: a Kabsch rigid transform of the 538 non-leg body vertices within 120 mm of the shell, applied to
its phase-0 fitted pose, with a 60 mm smoothstep band back to the baked pin trajectory at the cloth boundary
(`r51g_resting_shell.json`).
- Result: **it does not fit the galloping hindquarters.** The rigid shell is up to 142 mm (mean 47 mm) from the baked
  boundary pins and sinks up to 49.7 mm into the body (up to 55 vertices, phases 3-29), because the croup/hip skin
  flexes.
- Partition at the rump view (left panel of the sheet): the R7 resting part (amber) and hanging cloth (blue) cover only
  part of the rump. The creased right-rear quarter is not R7 at all. In the R42 scene the other meshes covering that
  area are `Cataphract_R13_Upper_Tail_Lamellar_Closure`, `Cataphract_R13_Arched_Tail_Opening_Leather` and
  `Cataphract_R12_Leather_Tail_Parting_Edges`. All three are plain armature-skinned, with no physics and no rig, and
  are unchanged in every R51 round. Not yet confirmed per object in the gallop scene.

Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51g/`mameluke_r51g_rump_partition_r51f_r51g.png`
(partition | R51f | R51g, rump rear three-quarter, phase 25).

## 13. R51h: which piece is the creased rump, and the tail pieces rigged (time-boxed, no bake)

Gallop-scene check at the review view/phase (`render.py cache=r51f,modes=rumpobjects`, `review_receipt_r51f_r51h.json`).
**Correction to section 12:** in the gallop scene the creased right-rear rump region (x < -0.05, y 0.35-0.80, z
0.95-1.45, phase 25) holds 981 rendered R7 (R51f hind) points, 132 `Cataphract_R12_Leather_Tail_Parting_Edges`
vertices, and 0 of either R13 piece. The colour-coded still shows the crumpled area is R7 itself. The tail pieces only
line the tail opening. Section 12's attribution came from rest-pose data in the R42 scene and was wrong.

Rigging the three tail pieces with the R51f resting treatment (`modes=tailrig`: `rigid_barding` to the galloping body,
legs excluded, capped tangent, each vertex's own rest offset kept constant, at least 32 mm) does not work:
- R12 parting edges hang up to 316 mm off the body. 111 of them end up inside the body at some phase, and they render
  mangled.
- The R13 closure has 5 vertices inside, the same as its raw skinning; the R13 arch has 0.

Not adopted; R51f stays the base. Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51h/
`mameluke_r51h_rump_objects_r51f_r51h.png` (colour-coded | R51f | R51h) and `stills/side_r51h_p25.png`.

## 14. R51i stable fallback (lead decision 2026-10-07): whole hind rigged, no cloth

`make_r51i.py`: every R7 vertex uses `rigid_barding`, bound to the body minus the lower legs, constant 32 mm
offset, 15 mm tangent cap. R12/R13 are rigged at render time (`render.py modes=tailrig+shotrig,tail_exclude=lower`). The
front is the unchanged R51f cloth. No bake.
- Rump at phase 25: smooth and tight to the haunches, no lift. The hem bottom renders jagged.
- Not 'never inside': R7 has 2-91 vertices inside the body (sampled every 4th phase, max 33.1 mm, worst phases 12-16).
  These are curtain vertices bound to the thighs, swept by the moving legs. R12 parting edges: up to 58 inside.
  R13 closure: 5 (as raw). R13 arch: 0.
- Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51i/ (`mameluke_r51i_shot.gif`,
  `mameluke_r51i_rump_r51f_vs_r51i.png`, `stills/side_r51i_p25.png`).

## 15. R51j (author OK'd 2026-10-07): rigid hind top as R51i, cloth only on the hanging hind

- Hind top: the R51f resting set (836 vertices) at the R51i rig positions (`rigid_partition_r51j.npz`).
- Hanging hind (1,326 vertices): cloth with the unchanged approved settings, harmonic consistent-rest start, pinned to
  the top (`physics.py partition=geom,rigid=r51j,start=harmonic,cycles=24,keep_cycles=1`).
- Front: R51f cloth, unchanged.
- R13 pieces: rigged as in R51i.
- R12 tail edges: bound to the simulated R7 surface they line (`render.py tail_r12=r7surface`), so they hang with it.

Window (`window_gate_r51j0.json`): cycle 11 is the best window with **0 horse-leg crossings on both pieces**. Front
seam 22.5 mm (closed); hind raw seam 89.9 mm, left unclosed as in R51f. The final loop's leg-crossing check
(`fold_lift_r51j.json`) gives 0 at all 32 phases.

Open items: R12 bound to the R7 cloth has up to 94 vertices inside the body at some phase, and one gold fragment
sticks out at phase 25 on the right. R13 closure keeps the 5 inside vertices of its raw skinning. The hind seam
(90 mm) is larger than the 67-73 mm accepted earlier.

### Author's lift question (`lift_question.py`, `lift_question.json`), measurement only
"the rump is still popping up above the horses legs ... lifting up too much on top of the rump where the horses
calf/shoulder meet it". Region: 132 rigid top vertices whose nearest horse vertex has thigh weight above 0.2.
- Over a stride the armour there rises 222 mm, and the horse surface directly under it rises 216 mm (correlation
  1.00).
- The armour-to-horse gap stays 31.9-32.2 mm (max 33.4 mm), the fitted offset.
- Relative to the croup top, the armour rises 87 mm and the surface under it 79 mm.
- The trunk-only R51f rig gives the same numbers (221 / 215 mm, gap 32-35 mm).

**The rump is not lifting off the horse. The horse's own hip/thigh surface bulges up about 8 cm above the croup line
as the hind leg swings, and the fastened armour rides on it.** Reducing that would mean not following the thigh
(e.g. bridging over the bulge), which is a design choice.

Media: D:/CodexArt/shcde-mameluke-design/design_r51/review_r51j/ (`mameluke_r51j_shot.gif`,
`mameluke_r51j_rump_r51i_vs_r51j.png`, `stills/side_r51j_p25.png`).
