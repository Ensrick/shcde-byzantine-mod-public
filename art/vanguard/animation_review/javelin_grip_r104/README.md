# Vanguard R104 — corrected javelin-equipped relaxed idle

**REJECTED by the author:** one spare remains outside the curled hand. See
`rejection.json` and `../javelin_palm_r105/README.md`. Original source preservation
did not certify grip geometry; the original R85 fitting shares this defect.

The author rejected R103's shield arm/javelin grip. See `changes.md` and
`../javelin_idle_r103/rejection.json`. Never treat its previous zero intersection
report as approval of the carry position.

Sources are separated deliberately:

- Whole body/head idle: approved R37, scene `4567c8fc...`, Quaternius UAL1
  `Idle_Loop` (CC0) with coordinated small idle offsets and slow head glances.
- Current appearance: approved R102 three-javelin sprint scene `cb3b1cf7...`.
- Equipped left-arm/hand/shield/spare assembly: approved R85 frame one,
  scene `c67253e0...`, source action `Vanguard_R85_Straight_Shield_Wrist_TRIAL`.

`probe.py` reopens R85, approved R101 walk and rejected R103, explicitly playing
their actual actions/slots and observing arm local rotations, wrist-to-knuckle
alignment, prop parent bones and attachment frames. These diagnostics observe
object-origin axes; a later geometric grip measurement must account for each
spare mesh's own lateral offset. Do not call origin proximity proof of palm grip.

`build.py` uses R37 on the current 66-bone review rig, replacing only left upper
arm/forearm/hand quaternion curves with the original R85 frame-one orientations.
This retains an approved fitted chain, not arbitrary independent joint guesses.
Shield attachment stays on the forearm; both spare hand-relative orientations
are copied exactly. The original right-hand carry stays on the relaxed body.
Original fists and geometry are unchanged. The separate 70-bone native guarded
rig remains preserved; migration is not done by this recipe.

The first candidate is retained as `manifest_unraised.json`; `unraised_checks.json`
found zero tested contacts but a minimum equipment height of -0.00384 m. This is
a failed candidate, not acceptance. `clear_floor.py` keeps the original axes and
slides only the second spare 0.07196 m along its shaft for clearance. It saves a
fresh scene; do not overwrite either source or the unraised diagnostic.

`verify.py` independently reopens R37 and R85 before the saved candidate. It
compares all protected source channels/handles and actual local bases at 313 half
frames, all three original arm orientations, original fingers, 79 mesh/UV/weight/
material-slot hashes, and source attachment frames. The only declared attachment
exception is the second spare's axial floor raise. It requires forearm shield
parenting and source spare angles, rather than accepting any contact-free fit.
Actual equipment surfaces are checked against the named body meshes and each
other, with grasping hand/finger triangles and intentional shield-arm attachment
surfaces exempt. This is sampled surface checking, not continuous collision,
containment, universal anatomy or a guarantee of perfect grasp.

Reproduce headlessly using `../victory_dig_r70/run.ps1`: run `probe.py`, `build.py`,
`verify.py` on the first candidate if preserving its diagnostic, `clear_floor.py`,
then `verify.py` on the fresh fitted scene. Run `render.py` for `front_quarter`,
`side`, `sword_side`, `rear_quarter`; run `compose.py` with ordinary Python/Pillow.
`render_grip_proof.py` supplies original/rejected/restored close-ups from each
shield's back, deliberately shield-relative cameras rather than claiming an
identical world-space camera. Use a fresh `BYZANTINE_ART_WORK` output workspace;
the builders refuse existing target scenes.

The complete-loop render/compositor are adapted from R103 without motion edits:
78 phases per angle, 12 fps, 6.5 seconds, Cycles with original sprite config lights,
512x512. Every decoded GIF phase/duration is compared with the composed output.
Review timing is not verified native game timing.
Use `make_overviews.py` for all-phase inspection and inspect the final
shield-back close-up before `record_review.py --all-phase-sheets-inspected`.

Final saved check: 313 half-frame poses, 79 protected meshes, zero protected
body-local or original arm quaternion change; original fingers within 0.00000012,
attachment reconstruction under 0.00000028, wrist-to-knuckle/forearm angle zero,
spare source-axis difference zero, minimum equipment floor height 0.065 m, and
zero tested surface intersection frames. This verifies the stated assembly
preservation and sampled contacts; the author's visual verdict is still required.

Local process correction: preserve an equipped arm, its shield frame and its
weapon channels as one assembly. A relaxed unarmed/other-kit idle cannot silently
replace that assembly. Declare source-relative orientation and attachment guards
before clearance search; do not rotate gear into a different grasp merely to
obtain a zero-intersection report. Numerical checks and visual inspection still
require the author's verdict.

State: **REJECTED**. Saved scenes and previous checks retained as diagnostic
history. No export/install.
