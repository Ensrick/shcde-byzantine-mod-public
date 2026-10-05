# Lord R20: purple trousers and a softer crouched strike

Current author request: restore purple pants; smooth the complete swing, avoid
elbow lockout, and crouch with the upper body into the strike. R19 is the costume
authority, including its fixed skinned jacket cut. Original R13 remains the
native guard authority; no limit is widened or recalibrated on the edited rig.

Candidate: `D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend`.
Action: `Lord_R20_Soft_Crouched_Overhead_Attack_and_Recovery`.
All source scenes remain unchanged. No game deployment or sprite export.

## Changes

- 25-degree local minimum elbow flex, above the original guard's 10-degree
  minimum. Adjust the whole paired-arm target rather than bending fingers or
  stretching a bone. Both original fists and palm channels stay protected.
- An additional 4.5 cm hip descent during the drive, with eight degrees of
  distributed pelvis/spine forward bend. Fixed-length legs preserve the planted
  foot and original 12 cm backward step. Native limits stay unchanged.
- Bring hands 5 cm closer and 2.5 cm higher during the drive to avoid straight-arm
  reach. Whole action lasts 25% longer (20% slower playback), including mace,
  cape and recovery.
- The hold reuses its already checked coupled pose. Recovery follows the checked
  forward phase path rather than searching a fresh redundant arm branch every
  frame. This avoids optimizer drift on an identical target. Each reconstructed
  pose still goes through the equipped guard before a key is accepted.
- Both trouser material slots use the same deeper purple cloth base color
  `(0.115, 0.025, 0.205)` in linear RGB. Neither is a team-color target. No other
  shader, texture, mesh, UV or weight change is intended.

## Evidence and reproducibility

Recipes are beside this note: `soft_strike_r20.py`, `audit_soft_r20.py`,
`render_soft_r20.py`, `package_soft_r20.py`, `preserve_soft_r20.py` and
`color_proof_r20.py`. The authoring recipe requires the
retained checked forward samples in
`D:/CodexArtBackups/lord-attack-r20/rejected_trial_2.json`. Those poses are
rechecked before use; the failed later hold pose is excluded. Trial 1 and trial 2
failures remain separate evidence, not completed review scenes.

Use `run_review.ps1` with the original R13 overhead source to run authoring and
the reopened audit; use the saved R20 candidate to run the render recipe in mode
`all`. Package the rendered frames with the bundled Pillow Python only after the
audit succeeds. Actual human motion reference remains the original CC0 KayKit
`2H_Melee_Attack_Chop`, inspected through its original whole-action sheet.

`authoring_report.json` records all 136 integer pre-key observations. Independent
`verification.json` samples the saved action at half frames, including the full
recovery, and compares all source mesh/UV/weight records and original actions.
Rendered GIFs use one palette for each full cycle with cloth colors represented
explicitly. PNGs remain the authoritative full-color review frames.

## Status and limits

Saved candidate; 271 reopened half-frame core checks pass. Minimum actual elbow
flex is 24.99998 degrees and maximum sampled palm/socket error is 3.87663 mm.
Full semantic meshes, packed images, rest rig and object hierarchy match R19;
all 81 other materials and all 30 original actions are unchanged. All four
complete views are packaged; whole-action sheets and decoded GIF samples have
been inspected. The first bounded render worker timed out near the end; the
unchanged source/settings resumed only missing frames. Author approval is pending.
Cape movement remains rigid transport of
the previously settled cloth, not a fresh cloth simulation. Inherited coat/armor
and rear skirt/seat overlaps are outside the arm/grip check and still need visual
cleanup before production export. Sampled checks do not prove continuous collision
clearance across the entire costume.
