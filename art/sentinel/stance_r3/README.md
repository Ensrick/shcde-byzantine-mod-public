# Sentinel standing head alignment R3

Author correction: "Why is his chin over on his left shoulder?"
R2 retained the old archer standing-rest head pose while correcting the arms.
The torso was sideways, while the head looked 66.28 degrees across the chest
and 19.56 degrees down. Preserving those channels protected the checkpoint but
did not make the standing posture natural. The head turn is not a new armor fit.

This separate candidate changes **neck_01 and Head rotation channels only**
in `Sentinel_Standing_Carry_R3_Study`, cloned from R2's static study. The neck
and head align with the chest's horizontal forward direction, with a level gaze.
The body remains in its existing archer stance. Original torso/arm/finger/leg
poses, equipment mounts, meshes, UVs, weights, materials and source actions
remain unchanged. Head-mounted helmet/lappets follow the corrected joints.

`probe.json` records nonempty visible face/eyes/eyebrow/lappet selections,
inspected in three matching Cycles views before editing. Rest-face forward is
the existing -Y convention, checked against the actual face and nasal guard.
The rotation frame is explicitly right-handed (determinant +1). The independent
human-authored reference is Quaternius CC0 `UAL1_Standard.glb` / `Idle_Loop`
(source hash and retargeted measurements in `manifest.json`). Its approximate
16-degree head/chest turn is a reference observation, not a claim of target
motion quality. This correction deliberately requests a neutral level gaze.

Fresh-reopen `audit.json` passes 11 preservation/alignment checks. Yaw and pitch
are within 0.01 degrees of the stated target. The actual head, eyes, eyebrows,
helmet and lappet meshes have 0 sampled bow intersection pairs in this pose.
Those contact selections are nonempty and use evaluated geometry. All arm world
matrices remain unchanged. Garment seam contacts, skin strain, all other states
and moving transitions are not certified by this static check.

Matched atlas-light Cycles review: front, camera side, three-quarter and back
whole figures and close head/chest views. `out/head_comparison.png` focuses on
the complaint; `out/standing_comparison.png` shows the whole figure.
Only this static pose is under review. No idle loop, sprites or installation.
R1 movement remains rejected; R2/R3 arm and posture studies remain unapproved.

Reproduce headlessly: `run.ps1` for the selection probe, `-Script build.py`,
`-Script audit.py`, and `-Script review.py -Extra @('before')` / `after`.
Run `compose.py` with bundled Python/Pillow. Source R2 is immutable and pinned
by SHA-256 in `edit_contract.json`; R3 adds a separate action and scene.

Lesson: when judging a standing carry, inspect head direction relative to the
actual chest, not just the unit's global sprite-facing direction. A sideways
shooting body and target-facing head should not be silently carried into rest.
