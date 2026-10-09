# R44 level T-grip and first moving stroke

The author requests animation **from R43 AJ**, with the rear T crossbar parallel
to the ground. This explicitly supersedes R43's previous static-only phase.
It does not approve R43 or the current motion. This is a native review trial.

Current scene: `out/hoplite_tgrip_motion.blend`. Current evidence: `manifest.json`.
The 4.8-second loop covers preparation, arm-led insertion, handle-down/blade-up
levering, empty lift and full recovery. Hips and planted soft-knee legs remain at
the R43 starting stance. The chest accommodates the arms by -5 to +6 degrees.
There is no authored dirt load or side deposit yet; complete dig/fill stays open.

`level_start.py` changes the actual new shovel orientation and refits the right
native arm. The T crossbar changes from 26.95 degrees of tilt to effectively zero.
The entire LEFT starting hand matrix and its underhand role stay unchanged.
During motion, the LEFT hand travels up the shaft at most 8 cm for leverage and
returns. Both hands tilt/turn within the original anatomy limits; the RIGHT hand
stays on its original end-bar contact center and overhand. Fingers never change.
This is **not** a fixed complete hand-to-tool matrix motion. Center/socket checks
do not certify the actual closed-finger wrap or absence of prop penetration.

`build_motion.py` initializes the immutable BOTH-arm source calibration on
untouched p14 before binding AJ. No trial redefines source anatomy, rest matrices,
native lengths, scales, original wrist ellipse, forearm twist, hinges, clavicle
or humerus limits. The R43 positive forward-wrist cone is retained. Native joints
are checked before keying. Return elbow guides explicitly converge to the exact
initial elbow circle branch instead of relying on a redundant IK fit to drift back.

`check_saved.py` reopens the final bytes. All 577 complete/half-frame samples pass
its mechanical scope: original arm guards, positive wrist direction, grasp roles
and center/station bounds, original 40 fingers, planted feet and soft knees, fixed
pelvis, spine-relative shield mount, continuity and exact endpoint recovery.
Actual equipped geometry is separately sampled at 25 poses. Arm/coat contacts
remain RED. The source AJ already has contacts and the moving trial adds contacts.
The complete actual finger/tool surfaces have not been calibrated or certified.
This same-agent second pass is not an independent art review or universal anatomy.

The production renderer retains the approved costume/material recipe and fixed
front/back/left/right camera bank. The animation preview adds a ground patch at
z=0; it is review-only context. `out/key_review` hides the shield to expose all
arm joints. `out/motion_review_b` includes the shield and the game camera.
Boards and video frames copy native480px images without scaling. The compact
GIF scales the assembled board to640x672 and quantizes colors; native detail is
retained in the MP4 and stills. The inherited renderer's label "loaded lift" is corrected
to "empty lift" by the board assembler because no dirt is present.

`out/shared_human_body_bank.json` preserves all 65 named shared human bones,
their hierarchy/rest matrices and 289 frames, with tool/shield cues. It is an
UNAPPROVED reusable review bank. Receivers still require costume/grip fits and
native/equipped checks. No accepted shared dig, reverse fill, sprites or game
installation has been released. Installed B4 and all non-dig approvals remain.

Source/reference pins are in `inputs.json`. Primary pose references are the
author's three marked views in R43 (1 left, 2 diagonal front from right, 3 right).
The original KayKit `Dig` body-only overview and existing fitted-prop findings
were inspected for rhythm/arm-scoop comparison, not used as a shovel-contact
certificate or directly assigned to this shared skeleton.

Continue with the author's motion verdict and actual equipped/prop contact
corrections. Retain this preview and source; do not widen limits to fit new motion.

Owned tracking rows and structured reference/dependency checks pass. The full
board validator currently reports an unrelated U-VAR-01 row mismatch; that
foreign row was preserved. See `out/tracking_validation.json`. Shared DESIGN
contains a foreign legacy-encoded byte; appended decisions preserve all raw bytes.
