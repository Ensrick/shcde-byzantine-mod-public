# R38 natural arm-drive development

R38 is an unapproved, uninstalled animation study. The author rejected R37's
robotic stroke and deep seated preparation, requesting higher hips, forward
weight over the shovel and more work from the arms. A numerical joint pass
does not establish that choreography or an acceptable equipped surface.

The locked complete hand-to-shovel matrices come from the corrected BOTH seed
`../dig_complete_r36_motion/out/initial_both_bind_seed.blend`
(SHA-256 `a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b`).
Original `../dig_r20/out/key/p14.blend` supplies assets, rest geometry, anatomical
calibration, fingers and planted feet. Its live grasp matrices differ from the
corrected seed. Seed-relative full-grasp success must not be labeled literal
p14 contact equivalence. Physical joint protections and source assets remain
protected throughout these trials.

## Earlier development evidence

`recipe_full_r.json` defines a complete 4.9-second, 60-fps study: ready, shove
(0.9 s), lever (1.65), loaded lift (2.35), side toss (3.05), empty unwind (3.75),
return (4.7) and reset (4.9). Its saved R scene has 295 integer frames and 589
full/half samples. `out/independent_r_summary.json` links the separate evidence.

The raw R world-Z palm-sign refusals are preserved. Rigidly tilting a shovel
and both closed hands can change those world signs without changing their
grasp roles. `out/independent_r_role_reference.json` instead proves exact
shovel-frame palm/channel/station and full-matrix invariance;
`out/independent_r_mechanical_corrected.json` records the corrected mechanical
pass. No wrist or shoulder limit was waived. Its overall result remains false:
`out/independent_r_geometry.json` finds real left forearm enclosure, including
centreline samples at frames 116–268, and right-arm/shield crossings. These
are surface refusals, not merely inherited garment joins.

R's contact-to-burial right elbow descends 5.69 cm and extends 9.48 degrees,
but the shoulder also descends 3.64 cm. The measured shoulder-relative wrist
share is 31.3% vertically and 13.8% along the shaft. These measurements do not
establish an arm-dominant force stroke.

The O loaded lift raises the tool independently by 14 cm while raising the
torso by 10 degrees, producing a left-arm surface regression. V instead
transports upper body and tool together through a 10-degree spine-01 rotation.
Its static guard passes, but zero enclosed centreline samples coexist with
16 enclosed dominant forearm skin vertices and 305 left coat crossing pairs;
`out/loaded_cotransport_v.json` remains surface-refused. V starts from the L
lever pose, not from O, so these are separate snapshots.

W is preserved as a complete development action. `recipe_full_w.json`,
`build_cycle_w.py` and `motion_controller_w.py` replace the independent loaded
tool raise with common spine-01 transport. There is no W surface, style or
author approval claim here; final saved-scene pins and checks must be appended
after the build. R and all refused trials remain evidence.

## Current complete review: X

The canonical candidate is `out/hoplite_natural_arms_r38_x.blend` (SHA
`4ac5b314608cfe0baf2ae45f33652dad5639364996a3716c0715003ae3a6e604`), with
`recipe_full_x.json` and the four-direction loop in
`../../review/dig_natural_arms_r38/review_x/`. X retains W's entire body,
shovel and soil channel arrays byte for byte; only fixed shield keys changed.
`out/rebind_shield_x.json` verifies this before, after and after saved reopen.

`out/independent_x_summary.json` pins the complete independent evidence and
its 33-file reconstruction manifest. All 589 full/half samples pass original
joint limits, full corrected-seed grasps, fingers, feet, soil and loop checks.
Full selected upper/lower arms and sleeves against the shield, and shield
against cuirass, are clear on all 295 integer frames. The left working shield
stow uses `out/stow_w2.json`; it is a new unapproved prop mount, not literal
source-mount equality. Its asymmetry and lower-back air gap are visible.

The LEFT garment verdict remains refused: contacts occur on 270 frames and
conservative forearm-hull witnesses on 243; there are zero new centerline
witnesses. The two-pose material/location report
`out/classify_x_left_coat_summary.json` localizes lever/lift crossings to the
elbow clothing attachment, with no exposed-skin triangle crossings in those
two selections. The coat is open; this does not certify a solid-clear arm or
waive garment overlaps elsewhere. `out/independent_pixel_review_x.md` records
all 328 native images reviewed, including flat torso, compact RH stroke,
modest lift and short downward side-dump style limits. Author review is open.

The reusable candidate body source is `out/source_body_action_x.json.gz`
(589 poses, 65 named bones), with `out/source_body_action_x.json` as receipt.
It stores local skeletal matrices only. Retarget props/grip anchors and check
the target rig/rest/limb proportions separately; do not install or add this to
the accepted shared action bank yet. `../DIG_CURRENT.json` selects X and keeps
R37 D's author rejection. No dig/fill sprite bank or game bytes changed.

## Local reproduction and handoff

Run from the repository root with Blender 4.4 and Python available. Use fresh
output names; pass the recipe explicitly. The following builds a candidate,
checks the canonical saved X mechanics and then all integer-frame equipment:

```powershell
blender --background --python-exit-code 1 --python art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py -- --candidate art/hoplite/actions/dig_natural_arms_r38/out/hoplite_natural_arms_r38_x.blend --recipe art/hoplite/actions/dig_natural_arms_r38/recipe_full_x.json --seed art/hoplite/actions/dig_complete_r36_motion/out/initial_both_bind_seed.blend --seed-sha256 a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b --out art/hoplite/actions/dig_natural_arms_r38/out/recheck_x_mechanics.json --mechanical-only
blender --background --python-exit-code 1 --python art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py -- --candidate art/hoplite/actions/dig_natural_arms_r38/out/hoplite_natural_arms_r38_x.blend --recipe art/hoplite/actions/dig_natural_arms_r38/recipe_full_x.json --seed art/hoplite/actions/dig_complete_r36_motion/out/initial_both_bind_seed.blend --seed-sha256 a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b --out art/hoplite/actions/dig_natural_arms_r38/out/recheck_x_geometry.json --geometry-stride 1
```

Render saved native frames with `render_motion.py --recipe-json <recipe>
--out <fresh-raw-dir> --views front,back,left,right --device CPU --size 480
--samples 12 --step 4 --soil-preview`, loading the scene with Blender's
`--background <scene>`. Assemble with `assemble_review.py --scene <scene>
--raw <raw-dir> --review <fresh-review-dir> --recipe-json <recipe>`.
Step 4 samples the 60-fps timeline at 15 fps; it is not a game-speed proof.

`out/build_r_recovered.json` is read-only post-save metadata recovery: R saved
successfully, then relative-path report formatting failed. It does not recreate
the missing in-memory fit rows or replace independent inspection. The preserved
script and log identify that failure.

`write_source_action.py` emits a candidate-only skeletal action bank plus
receipt from pinned candidate/recipe/checks. This supports later human-body
retargeting; it is not an accepted shared action, an equipment-safe retarget,
or an install. Hand off exact scene/recipe hashes, full mechanics, separate
surface results and all four native views to the root agent. The root owns
final selection, authority, publication and the scoped commit.
