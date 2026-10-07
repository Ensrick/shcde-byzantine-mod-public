# Vanguard R103 — relaxed idle with javelins

**REJECTED by the author:** "That's not what I recall the javelin grip looking
like. Something got messed up with the shield arm". See `rejection.json` and
`../javelin_grip_r104/README.md`. The following recipe/checks are preserved
diagnostic history, not the current approved carry or a recipe to integrate.

Reuse the author-approved R37 relaxed look-around idle on the current R102
appearance. R37 derives from Quaternius UAL1 `Idle_Loop` (CC0) with coordinated
small idle offsets and two slow head glances with pauses. The R37 source scene
hash is `4567c8fc6f7d83e122175f2709e630082dc10f52b0fe7cf942fc65653f5d659f`.
`CURRENT_REVIEW.json.relaxed_idle_review` records the later complete-motion
approval, "Ok, good good. Let's see the attack animations"; the older R37
manifest's pending label is historical. R102 appearance was approved separately
on 2026-10-07: "Excellent! Next?" (`approval.json`, approval commit `adb63100`).

`probe.py` checks the actual source/current rigs: 65 common body bones, identical
rest matrices and hierarchy. Copy the complete action, not a single idle frame.
The existing right-forearm skinning bridge on the current 66-bone review rig
stays at identity local basis. Preserve the separate native guarded rig; migration
and native export remain future work.

The initial walking-kit attachment directions cross the skirt and legs when
the arm lowers. `build.py` saves that diagnostic candidate; its original dense
failure report is `rejected_mount_checks.json`. `fit_spares.py` retains rigid
equipment-only auditions; `spare_fit_y_rejected.json`, `spare_fit_x_rejected.json`
and `spare_fit_upright_rejected.json` preserve their failures. Do not weaken the
surface checks or repeat these fixed-axis trials as if they were new evidence.

`fit_carry_arm.py` found a small whole-arm adjustment: four degrees forward at
the left shoulder and a common upright spare-pair fit about the original palm.
This keeps the elbow bend and wrist/finger local pose unchanged. Only the four
left shoulder quaternion channels change; the constant delta is applied to
points and handles, retaining their timing and interpolation. Geometry, UVs,
weights, material slots and other body channels stay unchanged. Floor correction
slides each shaft along its own axis. The original sword is sheathed.

The shoulder adjustment is an action-specific bounded trial, not a universal
anatomical limit or a validated replacement for the native rig's guard.
`verify.py` independently reconstructs the changed curves from the R37 source,
checks every other source channel and actual local basis at 313 half frames,
and checks the unchanged non-left-chain world matrices. It also verifies 79
protected mesh/UV/weight/material-slot hashes, original finger rotations, rigid
mounts, floor clearance, and actual equipment/body surfaces. Grasping hand/finger
triangles are excluded from the bare-arm target; designated shield attachment
arm surfaces are exempt. This is sampled surface checking, not continuous
collision, containment, complete hand-contact or universal anatomy certification.
See `saved_checks.json` for the actual measured coverage.

Reproduce headlessly through `../victory_dig_r70/run.ps1`:

1. Run `probe.py` and `build.py`; the builder refuses to overwrite its scenes.
2. Run `fit_carry_arm.py` against the saved unfitted three-javelin scene. It
   records the bounded fitting trials and saves fresh three/two/one-count scenes
   under `carry_arm_fit`. Running rejected equipment-only auditions is optional.
3. Run `verify.py` against the fitted scene selected by `manifest.json`.
4. Run `render.py` with `front_quarter`, `side`, `rear_quarter`, `sword_side` as
   separate arguments/jobs. Run `compose.py` with ordinary Python and Pillow.

Set `BYZANTINE_ART_WORK` to a fresh output workspace for a new reproduction.
All body/appearance/attachment source hashes are frozen in the manifest.
Render the complete 6.5-second action: 78 phases per view, 12 fps preview,
Cycles with original sprite-config lights, 512x512. Fixed per-view cameras fit
all phases. The compositor independently decodes every GIF phase and duration.
Review cadence is inherited from R37, not verified native game timing.
Run `make_overviews.py` to pack every phase into eight inspection mosaics, then
inspect them plus the original diagnostic views before `record_review.py
--all-phase-sheets-inspected`. This review inspected 312 rendered poses across
40 sheets/eight mosaics; every GIF's pixels and 6500 ms loop duration were checked.
See `media_review.json` for hashes and the explicit review limits.

Saved check result: 313 half-frame poses; 79 protected mesh hashes; zero protected
local-basis or non-left-chain world-matrix error; shoulder-delta reconstruction
error under 0.00000018; finger error under 0.00000012; mount error under
0.00000024; minimum shaft floor clearance 0.06498 m; zero tested intersection
frames. These numbers do not replace the full material review.

State: **REJECTED**. R104 corrects the equipped carry as one sourced assembly.
Reduced-count copies inherit this rejected fit, not separate approval. No native
migration, sprite export, installation or game launch.

Local process lesson: fitting equipment in one arm posture does not validate its
mount in another. Preserve the human whole-body clip first, diagnose actual
surface conflicts, then allow only a declared, small chain-level carry correction.
Recheck the saved interpolated motion and inspect complete material views.
