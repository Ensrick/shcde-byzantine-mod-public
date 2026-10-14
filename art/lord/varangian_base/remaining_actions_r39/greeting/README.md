# Lord troop greeting R39

Owner: `lord_greeting_r39`. New action on the R38 equipped ArmV2 actor; the accepted R38
armed walk and its cape remain frozen. The root owns shared ledgers and final integration.

## Source and timing

Quaternius UAL1 `Idle_Talking_Loop`, CC0-1.0, in
`art/shared_humanoid/assets/UAL1_Standard.glb` (SHA256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`).
The actual local clip is 2.933333 seconds, 195 channels. Its name establishes a candidate,
not a suitable equipped motion: original full-body pixels must be auditioned first.

Native authority: `art/lord/NATIVE_REQUIREMENTS_SURVEY_2026-10-02.json` and
`art/lord/ANIMATION_REQUIREMENTS_2026-10-02.md`. Greeting occupies 48 poses × 8 facings
(slots256–639) and uses five **different orders through those same poses**. Four simulation
updates display each entry, so at default40Hz the orders last6.2,10,10,12.6,10 seconds.
The phase1 pose is restored at visit completion. A donor rendered once forward is insufficient.
The root's initial113-frame estimate is superseded by these actual native tables.

## Intended adaptation

Retain a supporting right-hand mace grip and original closed fists. Use restrained left-hand,
head and torso movement from the human-authored full-body talking clip. Build a complete gesture
with a balanced entry and return, not isolated key rotations of one joint. Fit the entire arm
through its current fixed-length anatomical controls and existing palm/haft frame. Do not open
or pose fingers to conceal a grip problem.

R16's historical source profile is not interchangeable with the rebuilt R26/R28 arm rig.
Initialize preservation and native-bound checks on the untouched current ArmV2 source and
retain its existing constraints exactly. Use its original-arm/fist guard and clavicle guard
as applicable; never relax the source's bounds or initialize them on a changed candidate.

## Required review

- Original donor full motion and explicit equipment mismatch.
- Added action on the current actor; saved-file original geometry/UV/weight/material/rest/fist
  preservation; previous approved actions unchanged.
- Complete keyed/intermediate motion, elbow hinge/wrist restrictions, actual palm/shaft grip,
  both equipped arms against torso/waist and visible sole support.
- All five native greeting orders, including reversed subsections and48-to1 join.
- Multi-angle current-material videos, independently decoded frame review, with source rate
  distinguished from native playback timing.
- Current cloak needs a fresh action-specific solve; the approved walking replay cannot be
  reused as a greeting cape. Until that solve/review exists, label capeless motion honestly.

No game, desktop, runtime, install, Downloads, sprites or protected-source write. No author
acceptance is inferred from an exit code or numeric check. Outputs stay in the owned D: folders.

## Prepared complete-action recipe

`build_v5.py` is the latest **failed, unsaved** actor recipe (`BUILD_V5_FREEZE.json`).
It stopped at phase 6 because the count of right lower-scale/torso triangle contacts increased
by one relative to standing entry. This does not yet establish a new visible defect: the
approved original R38 carry phase 240 already contains intersecting armor triangles, and
the exact faces and contact regions must be compared. Neither a count increase nor the
original source's larger count is sufficient classification. The root grants exclusive
headless resources before any native process is launched. The recipe uses the same standing
body seed as inspection: `Varangian_Danish_Alert_Idle_R1` at0, retaining current R38 arms/fists.
Root, pelvis and native leg posture remain planted. Relative donor spine/head movement and
the free-left wrist/forearm path produce coordinated speech gestures while the actual right
palm keeps its original mace mount. The original wrist remains neutral on both sides.

The dense source keys cover0..282 at60Hz. Native48 phases sample0,6,…282; each displayed native
entry lasts0.1seconds. Forward/reverse/subsection orders are in `NATIVE_TIMING.json`, not a
guessed113-frame action. The model intentionally retains closed hands instead of copying the
donor's open fingers. The left hand is free: its5mm fitting budget is source adaptation,
whereas the held right palm/actual mace geometry is separately calibrated and tightly checked.

`audit_saved.py` is prepared for565 native half-frame checks and48 actual equipped triangle
snapshots after a candidate exists. It reports its actual coverage and inherited source-contact
counts. It does not certify continuous clearance or replace author review.

Observer V2 actually ran under E22 and stopped at phase 24 with a left shoulder temporal
step of 3.0527304 degrees, before complete arrays were written. Its native failure and exact
frozen inputs remain intact. The next observer V5 is frozen and unlaunched. It retains the
same rejected fit and reuses shared original phase 240 surface arrays, verifying evaluated
face identity. It persists original raw weights/bindings/material indices and every dense
phase's actual source target, control values, body/arm matrices, face contacts and surface
arrays **before** temporal/source-fidelity quality decisions. Those decisions accumulate
explicit RED failures; original anatomy/fist/wrist/bounds/finite/held-mount gates stay hard.

All 565 projected half phases use direct component-linear pose assignment. No action curves
or native candidate are created; saved action interpolation remains a separate later audit.
`run_observer_v6.py` keeps the root's latest 6 GiB launch floor sustained for 15 seconds,
2 GiB live reserve, 0.5-second memory monitor, BelowNormal priority and 600-second owned-child
bound. All refused attempts and previous wrapper versions remain as evidence.

Next: compare every source/action face pair in joint coordinates and inspect actual surface
witnesses, including the moving left fist against the mace. The rejected prefix exposed
left-arm contacts as well as the initial right-arm count increase. Correct the **whole**
gesture using source-aware targets, native bounded controls and a coupled temporal/contact
objective. The existing-action owner's audited batched-FK/B-spline method is a candidate;
the greeting residual needs its own scalar equivalence and actual geometry proof. Preserve
the mounted mace, neutral wrists and fists. Do not move armor vertices, enlarge joint limits
or waive contacts. Only then can a complete actor recipe be built and reviewed.

Failures/refinement are preserved in `BUILD_FAILURE.md`, `TIMING_FAILURE.md` and
`FREE_HAND_TARGET_REVIEW.md`. Original source pixel review is in `DONOR_REVIEW.json`.
