# R42 native arms and source-derived hands

The current body is the preserved V7 scene `6d442b4e…f0b1bf`, completed by the
read-only V8 `actor_v8_verify/ACTOR.json` receipt (`83bb445c…b36bc`) under the
R42 work root. It remains an unaccepted diagnostic. Continue from that receipt,
not a direct V3 launch. [../README.md](../README.md) gives render commands and
the current `package_v2.py` workflow.

## Model and human source

`../CASE.json` binds the unchanged R40/R41 model `03bb307c…7b2dad`. Meshes,
UVs, materials, weights, rest bones and native limb limits remain protected.
The mace remains intact and attached, but hidden in this action. Original
carrying scenes, fists, actions and guard files remain untouched.

The human reference is Quaternius CC0 UAL1 `Idle_Talking_Loop`, frames 0..88
at 30 Hz, in `art/shared_humanoid/assets/UAL1_Standard.glb`, SHA
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
Its full source clock is retimed over 0..432 at 60 Hz. Coordinated fine body/arm
motion accompanies whole-pose goals. Hip goals use the waist anchor; gestures
use the chest. Own-right is measured from actual shoulder landmarks.

`native_arms.CoupledArms` uses twelve existing scalar controls: per side,
R28 clavicle Y, R26 shoulder XYZ, elbow X and pronation Y. FK evaluates both
chains, and `apply` refuses values outside the actual native bounds. Wrists
stay neutral and limb lengths stay fixed. Palm-up uses the measured **signed**
metacarpal normal; an absolute dot product cannot distinguish up from down.

## Forty source-hand channels

1. Retarget the human onto an isolated untouched `Male_Peasant.gltf` with
   `anim_cookbook.retarget_action`. Do not whole-rig retarget directly onto
   R26: its inserted helper-parent hierarchy differs from the original.
2. `source_hands.reference_digit_pose` samples exactly forty original digits,
   preserving source/clip/frame provenance and bind checks. `make_hand_profile`
   interpolates the original fists toward that source pose. Entry/final
   openness is zero, as directed for hands on hips.
3. `install_hand_profile` changes only those forty planned rotation ranges and
   locks in this candidate. Translation, scale, rest, wrists and native arm
   limits do not change. Key the declared LINEAR XYZ profile and bind its SHA;
   terminal sampling is explicitly constant.
4. `action_guard.guard_source_arm_with_hands` retains the old raw-model,
   attachment, no-stretch, neutral-wrist and native arm checks. Its sole hand
   exception is the exact planned forty-digit profile, not a general range box.

## Actual construction and preservation

The recipe is **V3 baseline → global_v2 controls → V6 exact RNA restoration →
V7 saved diagnostic → V8 read-only verification**.

- `build_v3.py` generated the actual 433 target/control rows. Palm weight moves
  from 0.8 to 3 with openness; elbow-guide weight moves from 8 to 4. Its native
  limits stay fixed. Preservation refusal and abrupt original steps remain
  historical evidence; that unsmoothed path is not the current actor.
- `../motion_smoothing/smooth_trajectory.py` produced the selected complete
  twelve-control path, work-root `smoothing_r1/global_v2/CONTROLS.json`, SHA
  `1e2c48194369d7566d4069173274899d27296b4a548c630c349fc21d4d26f339`.
  Native bounds and exact entry/recovery remain; numerical fit alone is not QA.
- `build_v6.py` restores native RNA location, scale, mode and rotation values
  exactly. Matrices remain FK inputs, not restoration assignments. This removes
  the observed 83 scale-only decomposition differences while retaining exact
  `protected_equal` comparisons.
- `build_v7_keys_diagnostic.py` saved the selected scene and captured before/
  after signatures, native pose RNA, assignments and complete new-action key/
  handle/type arrays. All authored data matched; twelve hidden-mace derived
  local-cache values differed.
- `finish_saved_v8.py` verified the existing saved file without a new save or
  reauthoring. Equality excludes only `/bindings/Lord_Mace/local`, recording
  actual differences as NOT CHECKED. All three hide flags, raw mesh, authored
  matrix basis, parent/inverse, structures and every other signature field
  remain exact. There is no new visible-model, curve or limb-limit exception.

Frozen recipes embed their actual paths/SHAs. Reproduction in a new case needs
separately owned bindings and a fresh dependency freeze; never overwrite failed
outputs. Partial `FIT_CHECKPOINT.json` poses are not ACTOR receipts. The two
known masked-empty extras are NOT CHECKED as physical surfaces; unexpected
emptiness still refuses.

## Verified scope and remaining work

The producer completed 433 pre-key native guard checks; V8 verified ten saved
review/terminal poses and authored-data preservation. Sampled BVH candidates
are not complete contact clearance. The original extra global-FK checker
refused at frame 2.5 (`7.469510711e-6` against `3e-6`); its failure is preserved.
Actual diagnostics show exact noncontrol bases and accumulated constrained-link
precision differences. The separate `../review_motion_v3_links.py` passed all
865 saved integer/half samples using the same strict `3e-6` per original link,
anchored to actual evaluated parents. Maximum link error is `1.929899652e-6`;
raw global error remains measured, not retroactively passed. Existing R26/R28,
source-hand, neutral-wrist, endpoint and terminal-hold gates also passed.

Actual key-pose and full body previews have been reviewed. Fresh cloak
preparation/553-sample solve, saved433-frame body/self and865linear replay
checks, and complete three-angle caped media are now documented in
`../REVIEW.json`. Author review and complete actor/continuous contacts remain
pending. No guide or ACTOR receipt here claims export acceptance, game
readiness or installation.
