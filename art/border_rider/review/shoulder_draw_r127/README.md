# R127 complete medium thrust — proposed review

The author preferred the earlier R124 attempt to R126's failed reach trial and
asked us to continue. This is one complete medium attack with preparation,
delivery and recovery. It is not exported or installed. Original R122 inputs,
R124 scenes and previous approvals remain intact.

## Actual change

The saved native hand draws **9.55 cm farther rearward than R124** along the
original straight spear line. Preparation travel increases from 25.75 to
35.30 cm; delivery stroke increases from 70.04 to 79.59 cm. The earlier proposed
30 cm additional draw is **not achieved**: the wind-up still misses that marker
by 19.88 cm. The acceptance item remains open, regardless of numerical passes.

Timing is now 61 native frames at 24 fps (2.5 seconds): approximately 0.5 seconds
to prepare, 0.54 seconds to deliver, then follow-through and full recovery.
The source coordinated body action and recovery are retained rather than
constructing an isolated hand translation. The original cupped fist, palm socket,
rig constraints, model surfaces and material networks are preserved.

The fitting separates shoulder-girdle motion in the chest frame from native
shoulder, elbow, forearm and wrist controls. The selected endpoint uses only a
small girdle adjustment; most additional reach comes from connected torso turn,
arm articulation and a seated pelvis rock of at most six degrees. This is an
action-specific candidate, not a general anatomical guarantee. No finger edit,
limb stretch or guard bypass is used to reach the goal.

## Verification

Fresh reopen of the saved native scene checks 121 half-frame samples, 50 original
meshes, 65 original shader networks and 3,538 protected-bone comparisons. Maximum
shaft direction error is 0.30 degrees; original fist error is below 0.001 mm.
Loop closure is zero. Maximum sampled native-arm angular speed is 444.34 deg/s
(R124: 548.6 deg/s); the existing 700 deg/s fixture is not a clinical or visual
quality certificate. Native guarded constraints remain unchanged and enabled.

An intermediate R127 verification exposed a hip-detachment defect inherited from
the experimental R126 helper: cancelling the pelvis with full world matrices
translated the thigh sockets. R127 now restores original local joint translations
and scales after deriving the leg counterrotation. Fresh checks show no translated
or stretched sockets, preserved segment lengths and leg orientation, a fixed seat
origin and at most 2.21 mm attached-leg displacement. The rejected R126 evidence
is preserved. Do not describe the legs as exactly stationary.

The deeper-draw regression fails R124's measured stroke below 0.78 m and passes
R127 above 0.78 m with more than 0.075 m added draw. This establishes a measurable
change, **not** the original 30 cm target or the author's visual acceptance.
Existing sampled weapon/wrist/visible-outfit/horse checks run on the actual native
action. They do not cover continuous collision, every arm/torso containment case,
every attack height, facing, horse/shield variant or transitions to other actions.

## Review and equipment

`complete_thrust_r127.mp4` shows the whole equipped action from the weapon side,
front quarter and game camera, repeated three times. `previous_and_new_r127.mp4`
uses matched side cameras: R124 runs at its original 2.0-second timing followed
by a labelled 0.5-second final hold; R127 uses its native 2.5-second timing.
`matched_phases.jpg` compares wind-up, delivery and recovered poses.
The three `*_whole_cycle.jpg` sheets sample preparation through the loop seam.
These files must exist and their native-frame and media hashes must verify before
the package is reported as ready to view.

The approved round Chi-Rho shield, saddle-mounted R122 Mameluke bow case and
cased bow are retained. A new native cloth simulation follows the changed action,
with wind/noise off. The display loop blends adjacent simulated cloth cycles;
raw cache and fitting corrections remain separately recorded. Cloth residuals,
equipment contact coverage and visual review are in `review_manifest.json`.
Do not infer collision-free cloth from a successful bake or surface-only checks.

## Reproduction

Run from the repository root using headless Blender. Source discovery/doctor and
failed-change review precede correction. The exact source is the protected R46
scene (SHA in `build_receipt.json`) and the R124 preparation prior. Human source:
Quaternius UAL1 `Punch_Cross`, CC0, adapted to a fixed mounted seat; it is not
cavalry mocap. Private Mameluke gear is an external licensed donor; raw scenes
stay in ignored `_work`, never in this public review package.

```powershell
Copy-Item art/border_rider/review/shoulder_draw_r127/selected_fit.json art/border_rider/review/shoulder_draw_r127/_work/nearer_fit.json
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/build_shoulder_draw_r127.py -Tag shoulder_draw_r127_build
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/verify_shoulder_draw_r127.py -Tag shoulder_draw_r127_verify
& art/border_rider/candidates/shared_mount/run_shoulder_review_r127.ps1 -BowCaseDonor '<licensed local R40 Mameluke scene>'
py -3 art/border_rider/candidates/shared_mount/compose_shoulder_draw_r127.py
py -3 art/border_rider/candidates/shared_mount/compact_shoulder_draw_r127.py
py -3 art/border_rider/candidates/shared_mount/audit_review_shoulder_draw_r127.py
```

Create the ignored `_work` directory first on a fresh checkout. The public
`selected_fit.json` preserves the exact endpoint controls used by the bake;
the optional solver audition is `shoulder_draw_r127.py --nearer`. Restore or
reproduce R124's private fitting/proof inputs using its own documented recipe
before this build; their compact receipts are not substitutes for those inputs.

The complete motion is a proposed author-review candidate. Export, installation,
game cadence and the deeper-draw request remain open until separately verified.

Final equipped check: 76 poses, no reported new case/cased-bow surface crossings
against the selected targets. Fresh 541-frame cloth simulation, 13 enabled
colliders and 21 preserved display meshes/material assignments; selected cycle 5
has a zero fitted seam and no pin error. The adjacent-cycle display fitting
deviates by at most 21.27 cm from the raw simulated cycle; up to **58 cloth/armor
triangle pairs remain**. Wind/noise are off. Static whole-cycle and critical-frame
self-review is recorded; this is not a claim of real-time playback inspection or
author approval. The proposed wind-up still leans backward somewhat and requires
the author's verdict on posture and sufficient draw depth.


## Later author verdict

Author accepted the shown complete medium on2026-10-07: "That's good enough, let's see high and low now". See approval.json for exact source/video hashes. This supersedes the earlier extra30cm marker as a requirement for this accepted medium. The measured shortfall remains historical evidence, not an unfulfilled current medium target. High/low and all export/game gates remain separate.
