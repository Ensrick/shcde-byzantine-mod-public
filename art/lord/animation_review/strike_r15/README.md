# R15 Lord downstroke correction — in progress, not approved

The author rejected R14 because the arms pass through the torso and fold to
force the mace down instead of using the trunk and shoulders. R13's accepted
overhead pose, fists, model, materials and equipment dimensions are preserved.
Nothing here is exported or installed. This is the directed downstroke/backstep
segment; return-to-ready and complete outfit fitting remain separate work.

## Measured defects and rejected trials

The first 23-sample R14 audit measured up to 261 left and 118 right forearm/
chest triangle intersections. The current independently rerun 89-half-frame
`rejected_r14_contact_audit.json` measures maxima of 341 left and 129 right.
Its earlier grip, hinge and
weapon/body checks missed this. The new checker selects nonempty actual weighted
forearm surfaces and tests the equipped torso across half-frame playback.

`Rejected_High_Hands_Not_Downstroke.blend`, SHA256
`646e6003f6bb2d48590777d184f12c21143ab0c06094ab9c275cd5a064a36064`,
had zero sampled forearm/chest crossings but visually kept the hands high through
the end. Its wrist/hinge and grip-position passes do not establish a valid strike.
The original `stills_receipt.json` and still images describe that rejected trial,
not any later endpoint probe. `Rejected_Lowered_Carry_Not_Strike.blend` is another
rejected trial: hands lower, but the mace does not swing forward/down.

`endpoint_*` files are disposable single-pose diagnostics, not a complete action.
Even a successful endpoint cannot establish continuity or justify game export.
Their results must pass actual rig profiles, entry preservation, forearm/chest
contacts and shaft/fist angular alignment before full curve authoring.

## Implemented safeguards and limits

- Actual forearm/armor triangle checks supplement grip and weapon/body checks.
- Calibrated positive elbow hinges and original finger locals remain protected.
- The older full-action profile allows below 16 degrees actual wrist bend. The
  analytic diagnostics have a separate, explicitly recorded profile; they do not
  change the shared idle rig. None of these artist profiles is medical ROM.
- Shaft/channel orientation is now checked separately from palm socket distance.
- Downward/forward hand travel, actual torso change and upper-arm sweep are
  separately measured; these reject the high-hand pseudo-strike.
- Shoulder-girdle authoring always starts from the unchanged clavicle basis each
  frame. Its bounded delta assertion catches accidental repeated accumulation.
- Numerical elbow guides must include the saved rig's positional envelope;
  positive flexion alone does not stop a shoulder from taking an awkward branch.

The newer `arm_reference_probe.py` is a separate endpoint experiment, generated
by `make_arm_reference_probe.py`. It guides both whole arm chains from the
original KayKit chop, with an explicit reflected/side-swapped comparison for
the Lord's opposite lead-hand order. It adds contact fitting rather than treating
source bone positions as palm sockets. The original source clip has different
hand spacing and proportions, so this is an adaptation, not a fidelity pass.
UAL2 `Sword_Heavy_Combo` was re-auditioned under the reference cases and again
rejected as a donor: it is one-handed.

This disposable probe tests a separate attack wrist profile: local flexion/
extension up to 40 degrees, side deviation still 15, sampled actual bend below
40. Original source fists/entry and the shared idle controller files are
unchanged. The older 15-degree R15 full-action profile remains the default.
Do not silently promote the endpoint profile into production or claim it is
clinically calibrated. The original KayKit hand-bone/forearm proxy reaches
about 33–52 degrees around its lowered phase; that is stylized bone evidence,
not a measurement of a human wrist. [Ryu et al.'s primary wrist study](https://pubmed.ncbi.nlm.nih.gov/1861019/)
distinguishes flexion/extension from radial/ulnar deviation and reports functional
motion exceeding the idle profile; it does not validate our axes or a weapon
action. Actual naturalness still requires equipped multi-angle review.

The search proxy now separates forearm clearance from upper-arm attachment.
Requiring attached upper-arm capsules to clear the entire torso bounding box
was an overconstraint. Do not use that box to certify shoulder skin or declare
an entire arm clear; retain the independent actual forearm/armor test and inspect
shoulder skin, sleeves and cuffs separately.

The rounded armor proxy is conservative, including apparent overlap in the
accepted source. It is a search diagnostic, not proof of containment or natural
anatomy. Surface intersections do not detect all containment. Shoulder skin,
cuffs, sleeves, cloak, skirt and boots still require equipped visual review.
The cape currently follows the chest rigidly; no cloth rebake is claimed.

## Sources and current recipe

The original CC0 KayKit Knight `2H_Melee_Attack_Chop` was inspected across its
full action and provides limited torso dip/turn context. Its cartoon proportions,
sword and step do not exactly match this Lord's mace/backstep. Original clip
evidence is under `../../../reference_workflow/renderer/output/kaykit_twohand_chop/`.
R13 and R14 are checkpoints,
not independent human motion references.

`prepare.py`, `exact_entry.py`, `refresh_body.py`, then `refine_arc.py` create the
isolated body/targets from R13. `shoulder_body.py` creates the separate shoulder
girdle body; `refresh_shoulder.py` calibrates its reopened parent matrices.
`make_endpoint_probe.py` and `endpoint_fit.py` test a follow-through before full
authoring. Re-run `endpoint_contacts.py` and inspect actual endpoint renders.
`fit_arm_driven.py`, `build.py`, `bind_mount.py`, `verify.py`, `contact_audit.py`
and the render/package scripts are the full-action route, but the currently
saved full R15 is a rejected trial: do not mistake file existence for completion.
`seed_scripts.py` is historical scaffolding; rerunning it would overwrite edits.

## Actual-skin and reach diagnostics in this correction

`exact_skin_endpoint.py` fits the evaluated weighted forearm vertices and triangle
centroids against the equipped torso hull. Its saved endpoint has zero selected
forearm/torso crossings, but the five saved equipped views in `exact_skin_review/`
still show high hands. **That endpoint is rejected as a downstroke.** A contact
pass alone did not fix the requested action. The shoulder-branch and source-seed
endpoint tests also do not establish a corrected complete action.

`source_entry_audit.py` independently reopens the body checkpoint and compares
actual palms with the protected overhead hand matrices. Palm differences are
under 0.001 mm. It also measures the source's unequal shaft/channel angles:
approximately 7.59 degrees left and 4.03 right. The action verifier now compares
channel alignment against each source hand with a two-degree allowance; its
previous arbitrary absolute six-degree cutoff rejected the preserved source.
This change does not approve any later grip or replace equipped visual review.

The sequential world-guide tests are negative evidence:
`rejected_continuation_high_windup.json` fails at frame 17 for forearm intersections;
`rejected_continuation_world_arc.json` fails at frame 14 for lost palm/angular fit.
The body-relative guide is a distinct experiment: it carries the hand path and
mace plane with the actual trunk. `body_relative_continuation_report.json` still
fails at frame 16 for forearm intersections and excessive grip separation.
None of these partial sequences is a completed or reviewable replacement strike.

`analytic_chain_probe.py` computes the two-link elbow circle from fixed native
segment lengths. It independently exposes unreachable wrist targets instead of
stretching a limb or relying on the old fit's convergence. It verifies its native
shoulder/elbow calibration against computed joint positions within 1 mm. The
fixed-hand-orientation endpoint produced no acceptable candidates. The separate
`analytic_free_grip_probe.py` auditions axial hand turn around the cylindrical
haft, preserving actual palm/channel contact rather than rigidly welding a palm
orientation to the weapon. This is an endpoint diagnostic only. A full motion,
original entry, all intermediate contact/grip/profile checks and equipped visual
review are still required before promotion.

These isolated diagnostics may test broader shoulder Euler branches, retaining
fixed joint locations/scales and positive calibrated elbow hinges. They are not
a clinically calibrated shoulder profile, and do not change the shared idle rig
or authorize relaxed production limits. Original R13 and the installed game
are untouched.

## Analytic endpoint and motion tests — current evidence

`ulnar_axis_probe.py` uses the existing wrist frame's directional distinction:
local Z +30/-15 degrees, local X +/-40, fixed local Y. Its endpoint auditions
retain measured actual wrist bend below 40 degrees, positive elbow hinges,
native segment lengths, original fists and zero selected forearm/chest surface
crossings. This isolated profile is not a certified anatomical calibration and
is not installed into the shared controller. `analytic_chain_probe.py` now ranks
already valid poses by lowest actual wrist bend, rather than nearly equal
orientation residuals. The chosen endpoint bends the left wrist about 27.11
degrees and right about 14.94, with palm target errors about 0.0005 and 1.679 mm.

Actual saved equipped endpoint renders are in `analytic_free_grip_review/`, with
their scene hash in `receipt.json`. The endpoint leans and turns the trunk,
travels the shoulders forward and points the mace forward/down. **It is still a
single pose, not an accepted animation. The independent audit subsequently
found 132 left metal-bracer/chest intersections, despite zero selected arm-skin
intersections. This endpoint is rejected for equipped clearance.** Its preserved
scene is `Rejected_Bracer_Endpoint_ONLY.blend`. The first endpoint-only action has no
verified original entry; do not play its two-key interpolation as a corrected
strike. Original R13 remains protected.

`analytic_motion_probe.py` authors a separate sequence from an explicit original
entry. Its targets travel with the inspected whole-body prior; fixed two-link
reach, continuous elbow-pole selection and axial grip freedom replace the old
14-joint fit. The first negative-roll path stopped at frame 18 and is preserved
in `rejected_negative_roll_motion.json` and its named rejected scene. The
positive-roll path also failed and is retained as negative evidence. An authoring loop, even if
completed, must pass `analytic_motion_verify.py` on the reopened scene at 89 half
frames, followed by actual equipped multi-angle motion inspection. Original
finger locals, geometry/UV/weights, materials and source actions are checked.
No complete recovery or game export is claimed by these tests.

The apparent shoulder-limit bug during diagnostic swing trials was a script
error: a broad text replacement changed both the weapon angle and shoulder
bounds. Corrected, explicitly parameterized trials reproduce the expected
shoulder/elbow positions with modern, legacy and muted constraint modes. No
Blender constraint defect was established. Future wrappers must assert unique
replacement markers or use explicit configuration, and independently inspect
the actual constraints saved in the scene.

`bracer_visibility_probe.json` reproduces a second evaluation issue: hiding a
bracer while changing the pose returned mesh vertices differing from visible
posed evaluation by 0.403 m left / 0.597 m right. Old hidden-bracer searches are
invalid contact evidence. Collision-tested parts now stay enabled, and final
checks reopen the scene in its original production visibility state.

The current `analytic_motion_probe.py` also uses `surface_axes.py`: measure the
post-skin palm channel from two transformed points, accounting for retained hand
scale and the piecewise stature map. The forward direction helper expects a
pre-map point; older calls passing a mapped palm chose the wrong side of its neck
transition. Keep the historical reports as failed diagnostics, not a baseline
for the new physical-axis check. Both source and candidate use the same fresh
post-map measurement. The current motion uses the endpoint's isolated actual
wrist ceiling below 40 degrees, strongly scoring smaller bends; it does not
change shared idle limits. Native segment lengths, positive elbow hinges,
fingers, palm closure, skin and metal-bracer contacts remain separate checks.

## Later timing experiments — no accepted replacement

`Rejected_Midstroke_No_Dip.blend` preserves the trial that stopped at frame 25.
Its last keyed valid sample, frame 24, was rendered directly in five angles in
`rejected_midstroke_review/`. Visual inspection rejects the coordination: the
trunk is already bent while the hands and mace remain raised. Its contact pass
does not establish a downstroke. The stronger 35-degree shoulder-girdle test is
an isolated artistic hypothesis, not a production or clinical joint limit.

`late_body.py` separately retimes existing body poses so the deeper bend starts
later. `coordinated_motion.py` also brings the mace through its vertical position
earlier, lowers the hand path and preserves the requested upper-hand slide.
The saved trial still stops at frame 23; its report is
`coordinated_motion_report.json`. It is rejected, not a replacement animation.

`early_shoulder_body.py` tests an earlier shoulder reach and upper-body turn,
with the forward bend remaining later. It has its own scene, fresh calibration,
motion report and action; the delayed-body experiment is not overwritten.
`early_shoulder_motion.py` is an isolated audition. Its completion and saved
playback checks must be read from its report, never inferred from these notes.

The motion author now saves rejected trials on their last authored valid frame,
rather than the last unkeyed solver failure. The report retains the failed sample
and states `last_authored_valid_frame`. This change applies to subsequent trials;
older rejected scenes may still open at their failed frame.

Remaining acceptance requirements: a complete downstroke, reopened half-frame
grip/contact/hinge checks, actual multi-angle motion inspection, natural shoulder
and elbow posture, and the full recovery. Original geometry, materials, fists and
R13 remain protected. No game deployment or universally safe rig is claimed.

## Saved playback regression: pose passes did not establish motion

The earlier-shoulder test passes through frame 35 but rejects extra hand descent
at frame 36. Its actual last valid pose was inspected in five views in
`early_shoulder_endpoint_review/`. `settle_followthrough.py` creates a separate
full segment that retains f35 native arm angles during the body's existing
settling and follows both chest rotation and translation with the mace.

That saved scene is **not an accepted correction**. Independent playback at 89
half-frame poses found 19 failures: temporary palm gaps (largest about 52 mm),
two abrupt elbow changes, and seven bracer/chest triangle pairs at frame 29.5.
`settled_motion_verification.json` is the authority for this rejection. Its actual
stills show a better coordinated whole-body path but do not prove continuous
grips or natural intermediate poses. No finished GIF or export is warranted.

`dense_motion.py` tests solving all 89 half-frame targets directly, with the same
grip, wrist, positive-hinge and equipped-clearance criteria. Quarter-frame saved
playback must then pass `dense_verify.py` at 177 poses, with a joint-step ceiling
scaled to that smaller interval. Denser keys are a hypothesis, not a guarantee
that the solver chooses a natural, temporally continuous arm branch.

Full motion rendering now requires the matching saved-scene between-frame
verification to pass. Failed stills may be rendered for diagnosis. This gate does
not replace visual inspection, full outfit checks or author approval, and does
not mean the rig has universally calibrated human motion limits.

## Current result — failed WIP for diagnosis, 2026-10-04

The most complete draft is `Lord_R15_Refined_Downstroke.blend`, SHA256
`6783062753af53e70e49c1b1654c383b2eb8298b37a1c2ce9ba196ab8d9373de`.
It contains a downstroke/backstep segment at frames 0–88, 30 fps. It adds trunk
bend/turn and shoulder travel, preserving the approved R13 entry, original
fists, source meshes, weights, materials and actions. **It is not a corrected,
accepted or game-ready animation. Recovery has not been authored.**

The dense 89-key experiment failed quarter-frame playback checks. Doubling its
duration reduced measured joint speeds but retained three small grip gaps.
Correcting those gaps produced the current draft: the 353-pose reopened audit
records two right-arm jumps at frame 31 (13.235 degrees upper arm, 13.229 lower
arm per quarter frame). `refined_motion_verification.json` is explicitly failed.
Passing sampled palm/lower-arm/bracer checks does not cancel that failure.

`upper_arm_audit.json` additionally measures actual upper-arm clothing/chest
surface intersections, with nonempty triangle selections. These exist at entry
and increase during motion: distal pairs left 44→64 maximum, right 21→37.
The proximal shoulder attachment is excluded from those distal counts. This is
a sampled surface-intersection diagnostic, not a containment certificate or a
finished classification of cloth versus armor fitting. Do not claim whole-arm
clearance, and do not cut the approved garment to hide the diagnostic.

`world_motion.py` tested moving the body beneath independent world-space weapon
targets. It failed the actual grip/wrist checks at frame 14; the report and last
valid scene are retained as a rejected hypothesis, not a successful method.

`diagnostic_render.py` and `diagnostic_package.py` produce a separate explicitly
labeled **failed WIP** in `diagnostic_review/`: three actual camera views, every
native frame, presented at 50% speed with contact sheets and hashed receipts.
This diagnostic does not pass or bypass the finished-motion verification gate.
No source artwork has been painted over, no finger deformation was introduced,
and no game assets have been deployed.

Next correction must address continuous arm branches and actual upper-arm
fitting together with the body path. A convincing complete action, equipped
multi-angle review, return to ready and author approval remain required.

Storage note: C: became full while packaging the diagnostic GIF. Only the two
regenerable private checkpoint scenes were moved to
`D:\CodexArtBackups\byzantine-lord-strike-r15\` (Dense Motion Probe and World
Target Downstroke); both destination hashes were checked against the originals.
Their final trial scenes and reports remain here. Approved scenes were not
moved. Copy a checkpoint back here if resuming a script that expects it locally.
