# R36 complete dig: AO, author review pending

The selected 5.9 s trial contains approach, real 8 cm blade burial, lower-hand
lever, carried load, side release and empty recovery. It is `IN_DEVELOPMENT`:
no author approval, export, install or shared-bank publication. B4 is unchanged.

Native: `out/hoplite_complete_r36_ao.blend`, SHA
`01e0d0f271f417c98c65fc09262e3f48ef2a5cb2ada9b9028d22b99a6a84fd3c`.
Recipe: `out/recipe_ao.json`, SHA
`acec6d65b7c7725382682d1333dfe5a25750861d32ebe5cccf3083145df63aaf`.
60 fps, frames 1–355; 709 exact native full/half keys at 120 Hz.
Use this explicit recipe; the historical `cycle.json` is not current input.

`out/independent_ao_mechanical.json` independently passes all 709 samples:
both full grasps, source-native hinges/caps, assets/fingers/rest, source feet,
shield mount, soil impact and exact empty loop. Maximum native speed is
239.856°/s. RH contact-to-burial elbow drops 4.352 cm world / 11.706 cm relative
to chest and extends from 65.017° to 53.010°. Body preparation and a 15° spine
bank accommodate this stroke; it is not a claim of force or naturalness.

Both complete seed-relative hand/tool matrices and all source fingers remain
fixed. Protected p14 supplies original assets/rest/calibration. The corrected
seed rebuilds the actual bent RH bind hinge without changing numerical caps.
The 6° lever pivots at the lower hand; soil releases at actual derivative peak
3.65 s, stops all XYZ at ground impact, and hides before the empty reset.
See [MOTION_PLAN.md](MOTION_PLAN.md) for phases, provenance and failed trials.

Complete four-view draft: `art/hoplite/review/dig_complete_r36_motion/review_ao/publication_manifest.json`.
Independent geometry checks all 355 full frames and REFUSES equipment surfaces:
196 frames with new LEFT forearm enclosure, LEFT coat crossings up to 367 pairs,
97 frames with RIGHT shield crossings up to 191 pairs, and reported RIGHT
arm-plus-padding/coat crossings. The seed's nine legacy arm-cloth/coat identities
and 148 combined contacts remain open; AO material classification is pending.
Independent [pixel review](out/pages_ao/motion_pixel_review.md) covers all 32 pages /
380 native PNGs plus 14 raw rechecks. The RH arch is lower, but its elbow stays
near the shoulder while the body moves; the pry is shallow and the side release
reads as a short near-boot dump. LEFT sleeve patch/occlusion and RIGHT shield
overlaps persist. Sampled grasps/cuffs stay coherent, without clearing hidden
joins or equipment failures. Author verdict and full motion quality remain open.

`out/source_body_action_ao.json.gz` is a separate `CANDIDATE_UNAPPROVED` rig-only
stage: 65 bones, 709 samples, pinned rest/source/mechanical receipt, geometry
false. It is not an approved reusable bank or a certified humanoid retarget.
Human reference: `art/reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb`
(KayKit CC0); local audit `reference/installed_dig_reference.json`. Protected p14
and the R21 baseline receipt remain immutable.

`out/native_both_motion_interior_helper_checks.json` passes bounded native
hold/purity/rollback tests and injected 0.9999 selection-boundary fixtures.
The independent saved check still enforces the unchanged physical guard 1.0.

Run from the repository root with Blender 4.4 on PATH. All outputs below are
fresh rerun destinations; keep original native evidence read-only. The build
replays AO's declared controller from the corrected seed; it does not reconstruct
the historical ad hoc checkpoint-save/continuation transaction byte for byte.

```powershell
$motion = 'art/hoplite/actions/dig_complete_r36_motion'
$p14 = 'art/hoplite/actions/dig_r20/out/key/p14.blend'
$scene = "$motion/out/hoplite_complete_r36_ao.blend"
$recipe = "$motion/out/recipe_ao.json"
blender -b $p14 -P "$motion/build_cycle.py" -- --recipe-json $recipe --out-scene "$motion/out/hoplite_complete_r36_ao_rebuild.blend" --out-report "$motion/out/build_ao_rebuild.json"
blender -b $p14 -P "$motion/inspect_saved_motion.py" -- --candidate $scene --recipe $recipe --seed "$motion/out/initial_both_bind_seed.blend" --seed-sha256 a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b --candidate-sha256 01e0d0f271f417c98c65fc09262e3f48ef2a5cb2ada9b9028d22b99a6a84fd3c --out "$motion/out/independent_ao_recheck.json"
blender -b $scene -P "$motion/render_motion.py" -- --recipe-json $recipe --out "$motion/out/review_ao_recheck" --views front,back,left,right --frames '1:355:4,61,139,172,202,220,221,238,325,355' --size 480 --samples 12 --ortho 2.2 --focus 0 -.35 .74 --device CPU --soil-preview
python "$motion/assemble_review.py" --scene $scene --raw "$motion/out/review_ao_recheck" --review art/hoplite/review/dig_complete_r36_motion/rebuild_ao --recipe-json $recipe
blender -b $p14 -P "$motion/write_source_action.py" -- --candidate $scene --recipe $recipe --checks "$motion/out/independent_ao_mechanical.json" --out-bank "$motion/out/source_body_action_ao_recheck.json.gz" --out-receipt "$motion/out/source_body_action_ao_recheck.json"
```

The inspector defaults to every full-frame equipment surface check as well as
full/half mechanics. `--mechanical-only` is a limited diagnostic. Render actual
frame 139 from this complete action: the separately saved checkpoint retains
live prefix keys, so its historical static marker is not an unanimated claim.
