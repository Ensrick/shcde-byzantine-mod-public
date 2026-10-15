# Lord greeting R42: unarmed address

This separate action follows the author's direction: fists on hips, look over
his own right shoulder with the torso, both palms up, address the right, return
to hips, then a small final right glance. The source clock is **0..432 at
60 Hz (7.2 seconds)**. Native 48-pose/five-order export timing remains pending.
R41's paired carry is preserved separately.

The current body receipt is
`D:/CodexArtWork/Lord_Greeting_R42/actor_v8_verify/ACTOR.json`, SHA
`83bb445c037376525759b1b7cd9e3f3414f0891147d396500d91bf63ab3b36bc`.
It verifies the existing V7 scene, SHA
`6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf`.
V8 did not save or reauthor it. This remains an **unaccepted diagnostic**, with
no author approval, game installation or export acceptance.

## Source and construction recipe

`CASE.json` binds the unchanged `03bb307c…7b2dad` R40/R41 model: meshes, UVs,
materials, weights, rest bones, native arm limits and original actions remain
protected. `Lord_Mace` stays intact and parented but hidden for this greeting.
The full-human source is Quaternius CC0 UAL1 `Idle_Talking_Loop`, frames 0..88
at 30 Hz. Its retimed coordinated fine motion accompanies the whole-pose goals
in `macro_plan.json`. Hip targets follow the waist; gesture targets follow the
chest. An isolated original Male_Peasant retarget supplies forty digit channels.

The actual construction chain is:

1. **V3 baseline:** `actor_adapter/build_v3.py` generated 433 fitted rows. Its
   later preservation refusal remains historical; V3 is not the current launcher.
2. **Continuous arm path:** `motion_smoothing/smooth_trajectory.py` produced
   work-root `smoothing_r1/global_v2/CONTROLS.json`, SHA
   `1e2c48194369d7566d4069173274899d27296b4a548c630c349fc21d4d26f339`.
   It replaces the twelve arm controls together, preserving the body/hand recipe.
3. **V6 exact RNA restore:** native location, scale, mode and rotation channels
   are restored directly instead of decomposing `matrix_basis`. This removed
   the measured 83 scale differences without loosening preservation or limits.
4. **V7 saved diagnostic:** `actor_adapter/build_v7_keys_diagnostic.py` replayed
   the selected controls and saved the current scene. Its signatures, native
   poses and complete new-action key/handle/type arrays locate readback changes.
5. **V8 verification only:** `actor_adapter/finish_saved_v8.py` verified that
   existing scene. Only the hidden mace's derived `matrix_local` cache is outside
   serialized equality; the twelve differences remain **NOT CHECKED**. Its raw
   mesh, authored basis, parent/inverse and every other field remain exact.

See [actor_adapter/README.md](actor_adapter/README.md) for the control/hand
contract and [RESOURCE_AND_POSE_REVIEW.md](RESOURCE_AND_POSE_REVIEW.md) for failed
versions. Frozen producers embed exact paths/SHAs. Continue from the verified
ACTOR receipt; reconstructing elsewhere needs a new owned case and dependency
freeze, never edits to failed outputs or old frozen sources.

## Render and package

Run from the repository root with the project's Python. The root owns headless
native launches: two threads, BelowNormal, sustained entry RAM, 2 GiB live
reserve, and no control of other jobs. Wait for memory and use fresh paths.
The actual full-body render used 8 GiB entry and a 1200-second bound; key-pose
and verification jobs used 600 seconds.

```powershell
$r42 = 'art/lord/varangian_base/remaining_actions_r39/greeting_r42'
$work = 'D:/CodexArtWork/Lord_Greeting_R42'
python -B "$r42/prepare_render.py" --actor "$work/actor_v8_verify/ACTOR.json" --mode motion --out "$work/FRESH_motion"
$renderPlan = Get-Content -LiteralPath "$work/FRESH_motion_PLAN.json" -Raw -Encoding UTF8 | ConvertFrom-Json
python -B "$r42/run_job.py" --scene $renderPlan.scene --scene-sha $renderPlan.scene_sha256 --script "$r42/render.py" --output "$work/FRESH_motion" --job "$work/FRESH_motion_dispatch" --dependencies "$work/FRESH_motion_DEPENDENCIES.json" --entry-ram-gib 8 --max-seconds 1200
python -B "$r42/package_v2.py" --render "$work/FRESH_motion/RENDER.json" --out "$work/FRESH_motion_media"
```

`--mode key` instead captures ten poses in three views. Motion captures 217
source times, 0, 2, ... 432, per view. **Use `package_v2.py`**: it applies the
unchanged pixel guard to each 480×576 panel and compares every decoded
composite with its source. The old `package.py` refused the larger composite;
its failed output remains preserved. The thirty V8 key images and complete V6
body movie have been reviewed as body diagnostics, not final cloth approval.

## Open checks and fresh cloak

The producer completed 433 pre-key native guard checks. V8 passed seven saved
review phases and three terminal holds. The original additional global-FK
checker refused at frame 2.5: `7.469510711e-6` against `3e-6`. Its immutable
diagnostic shows exact noncontrol bases and accumulated constrained-link
precision differences; it remains a failed global-prediction test.

The separate `review_motion_v3_links.py` checks every original arm link against
its actual evaluated parent at the same strict `3e-6` bound, while recording
raw global error as a measurement. The actual saved run passed all 433 integer
and 432 half samples: maximum link error `1.929899652e-6`, neutral wrist delta
zero, endpoint surface difference `1.732260002e-6` metres. Final actor surfaces
hold exactly at 433/462/552. Nine actual-data offline checks include the old
global RED and hostile-link refusals. This is scoped consistency and native
guard coverage, not a claim of complete physical or realistic motion acceptance.
The exact result is work-root `saved_motion_v3_links/RESULTS.json`.

Fresh action-specific cloak preparation, solve and reopened scoped audit have
completed. The saved cape scene is work-root sibling backup
`D:/CodexArtBackups/lord-varangian/greeting_r42/greeting_r42/Lord_R39_greeting_r42_Cape.blend`,
SHA `fac1ca8116a77e95a35fbbff6b62d674f01f335fa962cb442514d4c9b3950d26`.
It contains `Lord_R39_Native_Cape_greeting_r42`. There are 553 native samples,
433 selected poses, 433 integer body/self-contact observations with zero
measured crossings, and 865 integer/linear-half replay checks. No walking/R41
replay was reused as new physics. Continuous/half-body/coplanar/containment
clearance remains outside that audit.

The complete caped movie is work-root
`final_caped_motion_v1_media/Lord_Unarmed_Greeting_Three_Angles.mp4`, SHA
`41ff3c2b77680e3e0efca8510ea44729b3a1ac19579b2af55db2c6ba5169d4c7`.
All 217 decoded frames were pixel-checked against 651 original PNGs. Root and
peer image reviews are documented; neither claims real-time playback. The
author should judge the held open-hand pacing and the preserved broad mantle
shape/bright front folds. See [REVIEW.json](REVIEW.json) for actual receipts.
Final capture uses that exact `--scene` and `--cape-object` in
`prepare_render.py`, followed by `package_v2.py`.

Author approval, complete contact/continuous-motion checks, sprites, native
timing and game installation remain pending.
