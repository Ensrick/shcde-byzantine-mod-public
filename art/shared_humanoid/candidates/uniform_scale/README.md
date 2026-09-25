# Uniform-scale spearman (isolated candidate)

**Status:** candidate for review, not approved. The approved files were only read.

## The problem

`build_shared.py:170-190` shortens the shared humanoid with the empty `Shared_Humanoid_Height`,
scaled (1, 1, 0.9): Z only. A bone that rotates under a non-uniform parent shears everything it
carries. Measured on the approved spearman (`old_metrics.json`):

- The 2.860 m spear measures 3.139 / 3.171 / 3.162 m at thrust frames 12 / 17 / 21.
- The shield's height varies 1.0913-1.0944 m and the helmet's 0.4043-0.4072 m in the walks.
- Limbs read up to 11 % longer horizontal than vertical.

## What the candidate is

`Byzantine_Spearman_UniformScale_CANDIDATE.blend` is the approved spearman with these changes:

- **Rest pose.** The approved standing pose is now the rest pose. The 0.9 is baked into the edit
  bones and the mesh vertices. Every object under `Shared_Humanoid_Height` has scale (1, 1, 1), and
  no world matrix has shear.
- **Standing look.** Unchanged: skinned vertices match the approved file within 0.0003 mm.
- **Props.** Spear, shield and helmet are at their authored size in every frame, with no 1/0.9
  compensations.
- **Actions.** All 9 actions are migrated by world matching and keep their names: the 3 approved
  ones, Sol's V2 walk and the 5 shared-humanoid ones.
- **Manifests.** Sol's socket manifests are re-expressed for the new rig:
  `attachment_frames_uniform.json` and `gear_frames_uniform.json`.

## Method

1. **Record** the approved file (read-only, with Sol's V2 walk appended in memory):
   - the standing pose;
   - every action frame's world bone matrices (sheared);
   - the prop matrices and the sole heights.
2. **Freeze the standing shape.** Each skinned mesh is evaluated with only its Armature modifier
   switched on, and that output is written into the base mesh.
   - Vertex groups and weights are untouched (hash-checked).
   - No modifier is applied or re-added, so the stacks and `use_deform_preserve_volume` flags stay
     as they were.
3. **Make standing the rest.**
   - Every edit bone gets the old standing world head and tail, with the roll taken from the old
     world X axis, orthonormalised.
   - The pose is reset to identity.
   - Mesh vertices become the frozen coordinates × (1, 1, 0.9).
   - `Shared_Humanoid_Height` is kept at scale 1 so scripts that look it up still work. It carries
     the property `baked_height_scale = 0.9`.
4. **Props at true size.**
   - Each prop's world placement is the Gram-Schmidt orthonormalisation (Z exact, Y made
     perpendicular) of its old world frame at its prop socket (`spear_main_grip`,
     `shield_strap_center`, `helmet_seat`).
   - Object scale is 1, and the meshes are the authored ones.
   - The two shield rivets' own scale (0.007, 0.003, 0.007) is baked into their meshes.
5. **Manifests.**
   - Each body socket's old standing world frame is orthonormalised the same way
     (`gear_kit.true_size_matrix` convention) and re-expressed in the new bone.
   - The wrist landmark moves with it.
   - The keepout's hand-local threshold becomes 0.064731 m (was 0.065). The plane tilts 2.5°.
   - Prop sockets are unchanged.
6. **Actions**, world-matched per frame, parent first:
   - The pelvis takes the old world pelvis position.
   - Each bone aims at its child's old world joint (a leaf aims at its old tail), with its twist
     taken from the old world X axis, orthonormalised.
   - Bones with several children (pelvis, spine_03, both hands) take the least-squares rotation
     onto their old child joints.
   - Keys are plain per-frame BEZIER keys, like the approved actions (`anim_cookbook.write_keys`).
     Replaying them reproduces the solved poses within 8.4e-7 m.

   Three additions go beyond the brief. Each is measured, and the brief's method alone is kept as
   the `literal` variant:
   - **Spear hand.** `hand_r` turns to the old spear's orthonormalised grip frame, because the thrust
     was authored as world shaft directions (`spear_thrust.py`). Spear direction error: 0.0°
     (literal: up to 6.24°).
   - **Fingers** keep the standing grip. None of the 9 actions animates them (checked per bone), and
     `anatomy_map.json` protects them. The fist stays closed on the rigid shaft in every frame.
   - **Leg pass** (only where the literal ankle error exceeds 1 mm, which means the walks):
     - Each leg reaches the old *ball* joint (the toe pivot) by two-bone IK in the old knee plane.
       The pelvis stays at the old pelvis.
     - A foot is lifted rigidly wherever its lowest sole point would sit below the approved sole.
       The lift is full up to 10 mm above ground and fades out by 30 mm.
     - Where the old sheared leg was longer than the new leg can reach, the IK fades back to the
       literal leg over ±2 frames (circular for loops). This happens on the trailing leg at toe-off
       and the landing leg at heel strike.
7. **Validate in a fresh process** (`validate_candidate.py`). The comparison data comes from
   `measure_approved.py`, which runs the same measuring code (`us_lib.record_file`) on the
   approved file.

## Numbers (`build_report.json`, `validation.json`, `validation_literal.json`, `old_metrics.json`)

**Standing, candidate vs approved**

| Item | Result |
|---|---|
| 13 skinned meshes | Max vertex error 0.0003 mm (armature output 3e-7 m). Weights unchanged. |
| Sleeves (Solidify + Subsurf) | 0.17 mm: the 3 mm quilt thickness is now isotropic |
| Rest joints vs old standing world joints | 2.4e-7 m. New bone lengths are 0.900-1.000 of the old. |
| Spear / helmet | 0.002 / 0.0006 mm |
| Shield | Rim 3.8 mm (band 2.3, rivets 2.0-2.3). The approved shield was not rigid at standing (singular values 1.011 / 1.000 / 0.989); the candidate uses the authored shape. |
| Shading normals | Face normals within 0.016°. Smoothed corner normals p99 1.2-4.4°, max 7.4° (arms), from vertex-normal averaging under the scale. Not visible in the ×8 difference image. |

**Hierarchy and props:**
- **Uniform scale.** Every object under the Height empty has scale (1, 1, 1). World singular
  values are 1 ± 1e-5 at standing and in every keyed and half frame.
- **Prop sizes.** Across all 9 actions, 817 keyed and half frames:
  - spear 2.860002-2.860004 m (old 2.860-3.171);
  - shield 1.0920 × 0.6120 × 0.3703 m;
  - helmet 0.4051 × 0.2833 × 0.3685 m.
- **Socket drift** (`gear_kit.validate_loadout`, spearman loadout through the new manifests, 4
  actions): spear 0.00018 mm, shield and helmet 0.00024 mm, all 0.0°. Lengths are constant (old:
  spear up to 3.1706 m).
- **Manifest migration.** Checked in a fresh process: every body socket reproduces the old
  orthonormalised standing frame within 0.00012 mm and 0.0°.
- **Pre-existing offset.** The shield placed through `left_forearm_shield_strap` still sits 1.54 mm
  from the saved shield, as it does on the approved rig.

**Actions, candidate** (literal in brackets where it differs). Joint direction is the angle
between old and new parent-to-child joint vectors over every frame. Positions are bone heads:
wrist = hand, ankle = foot, toe joint = ball.

| Action | Joint direction max / mean | Wrist L / R max | Ankle max (mean) | Toe joint max | Worst sole below ground, keyed (half) | Intersecting pairs, total |
|---|---|---|---|---|---|---|
| Guard idle | 0.69° / 0.14° [0.44 / 0.10] | 0.8 / 0.6 mm | 0 | 0 | 0 → 0 | 86616 → 85745 |
| Walk carry | 6.26° / 0.28° [10.62 / 0.43] | 0.1 / 3.0 mm | 19.0 (6-7) [36.6 (16)] mm | 6.1 [16.5] mm | 10.32 → 10.32 (8.74 → 8.54) [12.61 (12.26)] mm | 45708 → 45108 |
| Underarm thrust | 7.28° / 0.55° [10.64 / 0.78] | 0.0 / 17.6 mm | 0 | 0 | 0 → 0 | 42382 → 42243 |
| V2 walk | 6.20° / 0.39° [10.62 / 0.52] | 1.1 / 3.0 mm | 18.6 (6-7) [36.6 (16)] mm | 5.5 [16.5] mm | -1.01 → -1.00 (0.13 → -0.19) [1.35 (2.12)] mm | 43138 → 41958 |

Details:
- **Worst joints.** The idle and thrust maxima are finger roots of the rigid grip. Without fingers:
  0.44° / 0.02° and 1.30° / 0.02°. The walk maxima are thigh to knee.
- **Knees** in the walks: max 42 mm, mean 21-24 mm (literal 0-24 mm).
- **Right elbow** at the strike: 16.8 mm.
- **Loops** still close: ≤ 0.00012 mm.
- **Soles.** Negative means above ground; V2 stays 1.0 mm above ground at its worst keyed frame.
  In the approved walk every frame matches except heel strike, which penetrates 4 mm less (−7.0 →
  −3.0 mm). The literal method floats stance feet up to 13.5 mm and sinks them up to 6.2 mm.
- **Planted-foot drift.** These walks are in place, so a planted foot slides back at the travel
  speed. Values are per stance, old → candidate [literal]:

  | Walk | Ankle | Toe joint |
  |---|---|---|
  | Approved | f0-8: 344.2 mm, 1.033 m/s → 344.5 mm, 1.033 m/s [f0-9: 379.8 mm, 1.013 m/s] | f4-13: 381.3 mm, 1.017 m/s → identical |
  | V2 | f0-8: 1.033 → 1.042 m/s | f4-13: identical |

  Idle and thrust: 0 → 0.
- **Spear tip at the strike:** about 0.20 m less forward reach, because neither the spear nor the
  upper arm stretches any more (see below).
- **Shared-humanoid actions** (migrated, not reviewed): body joints mean ≤ 0.8°, wrists up to
  31 mm. Their arms hang and swing where the old sheared arm was longer.

**Rebind effect.** This is the step-1 risk: skin difference caused only by binding at the standing
pose, under the candidate's own motion (`build_report.json` → `rebind_effect`).
- Idle ≤ 2.0 mm; walks ≤ 5.2 mm.
- Thrust 19 mm (p99 13) at the right shoulder and armpit, on vertices weighted to
  upperarm_r / clavicle_r. `review/thrust_f17_arm_closeup.png` shows no artifact there.
- Weights and standing shapes did not change.

**Not built: the brief's alternative** (bake 0.9 into the original T-pose rest). Step 1 passed, so
it was only measured (`alternative_tpose_rest_estimate`):
- It would lengthen the hanging right upper arm by 10.7 % (226.9 → 251.1 mm) and the left by 4.0 %.
- At standing, the right wrist and spear would move 26 mm and the left wrist 10 mm, which changes
  the approved standing look.

## Images (`review/`, best first)

| Sheet | Shows |
|---|---|
| `thrust_old_vs_new.png` | Frames 12 / 17 / 21, three-quarter view, measured spear length on each panel |
| `standing_old_vs_new.png` | Front and side, approved / candidate / ×8 difference |
| `sprites_thrust_f17.png`, `sprites_idle_f16.png` | Game camera (ortho, 30° down from −Y), 62 px/m, 8 facings, 3× nearest neighbour |
| `walk_old_vs_new.png`, `walk_v2_old_vs_new.png` | Frames 0 / 8 / 16 / 24: approved / candidate / literal |
| `thrust_f17_arm_closeup.png` | Right arm at the strike, with the ×8 difference |

## What got worse or changed

- **Thrust reach.** The spear tip reaches about 0.20 m less far forward at the strike (the tip is
  0.21 m from its old position). The spear no longer stretches to 3.171 m, and the upper arm no
  longer stretches from 226.9 to 243.7 mm (+7.4 %) when raised, so the wrist is 17.6 mm nearer the
  shoulder. If reach matters in game, the thrust needs a longer lunge.
- **Walk knees.** Knees sit 21-24 mm (max 42 mm) off the old ones. The old sheared legs were 2-10 %
  longer when angled, so keeping the feet planted straightens the knees a little. The literal
  variant keeps the knees but moves the feet (see the table).
- **Walk swing clearance** is up to 12.8 mm lower: rigid toes are longer than the old squashed toes
  when they point down.
- **Shield.** Its standing shape changes up to 3.8 mm at the rim (true shape now).
- **Corner shading normals** differ by up to 7.4° at some corners (see Standing).
- **Intersections.** A few pairs peak slightly higher: thrust cuirass/body 318 → 323; V2
  helmet/body 103 → 107 and cuirass/body 304 → 309. Totals go down in every action.

## Reproduce

`run_all.ps1` runs everything headless in Blender 4.4 at low priority, about 2 minutes:

1. measure the approved file;
2. build and validate the candidate;
3. build and validate the literal reference (`-- --variant literal` →
   `out/Byzantine_Spearman_UniformScale_LITERAL.blend`);
4. render every panel;
5. compose the sheets (`compose_review.py`, system Python with Pillow).

`out/` and `review/_panels/` are git-ignored re-run outputs.

## Promote

1. **Choose.** The author reviews `review/` and picks this candidate or the literal variant.
2. **Replace the spearman file.** Copy the chosen blend over
   `art/hoplite/shared_spearman/shared_spearman.blend`; git keeps the old one.
3. **Replace the manifests.** Copy the `*_uniform.json` manifests over
   `attachment_socket_pilot/attachment_frames.json` and `gear_loadout_pilot/gear_frames.json`, or
   point loaders at the new files. `gear_kit` true-size compensation becomes the identity on a
   uniform rig.
4. **Update the docs:**
   - `GEAR_AND_OUTFITS.md` section 11, issue 1;
   - the rig-scale note in `gear_kit.py`;
   - the "work in armature space" note in `ANIMATION_PLAYBOOK.md` 5.2.
5. **Make it permanent upstream.** `build_shared_spearman.py` still rebuilds from the Z-scaled
   `shared_humanoid.blend`, so a rebuild would bring the shear back. Two options:
   - in `build_shared.py`, replace `scale_height_and_ground` with this bake;
   - run `build_candidate.py`'s steps as a post-step of the spearman builder.

   Then re-check every candidate that opens the approved spearman (grip-wrap, gear pilot).
