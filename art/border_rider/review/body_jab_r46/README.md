# Border Rider: outward elbow and body-driven second jab R46

**Author review pending. No sprite export or game installation.**

The author's correction to R45: "His elbow is twisted inward too far, we need
more motion, more use of the body." The R45 numerical passes did not establish
that its pose was convincing. R45 remains a preservation checkpoint and a
specific rejected example, not an approved animation.

## Edit contract

- **Native rig/model baseline:** verified R44 saved scene. Its original fist,
  live outfit binding and constrained arm foundation are retained.
- **Comparison action:** R45 second jab, frames 1–49. Its receipt contains the
  exact saved-scene hash; the rejected elbow is diagnosed independently in the
  same posed-chest frame as the new candidate.
- **Allowed:** right shoulder/elbow/forearm/wrist controls within unchanged
  native limits; a coordinated wind-up, turn, lean and recovery across
  `spine_01`, `spine_02`, `spine_03`. Equipment follows its existing native
  attachments. No original finger rotations or mesh/material edits.
- **Protected:** seat/pelvis, legs, horse/tack, fist shape, rigid palm/weapon
  fitting, shield fitting, geometry, shader/texture content, and first attack.
- **Visible target:** elbow faces outward from the torso rather than folding
  inward; the chest and shoulder contribute visibly to the reach and recovery.
  The jab remains low at the hip/belt, with the palm down.

## Motion and source

Human-authored source: Quaternius UAL1 Standard `Punch_Cross`, frames 0–10,
CC0. [Official pack](https://quaternius.com/packs/universalanimationlibrary.html).
Local file and exact content hash are in `build_receipt.json`; the source
license remains at `art/shared_humanoid/assets/LICENSE_AnimationLibrary.txt`.

The source's hand progression coordinates extension/recovery and chest motion.
The source chest delta is retained at 52% for the mounted adaptation, with a
small reverse wind-up (8° turn and 3° backward lean) and an additional 5°
forward lean at full reach. The resulting body rotation is spread 30/35/35%
over three connected spine joints, rather than applied only at one chest bone.
The hips and horse are anchored. These are authored adaptation choices, not
mounted-combat motion capture or a claim of historical fighting accuracy.

The arm is fitted to the low target corridor using the R44 native controls.
It uses the actual calibrated hinge, not guessed bone Euler axes. The elbow
guide includes both its lateral position and the orientation of the hinge
relative to the **posed chest**. Forearm pronation and wrist bend remain
separate, with the original cupped fingers fixed to the hand. The same rigid
shaft fitting and bone parenting are used as in R45.

## What the checks cover

The native joint/grip/geometry check is run at 97 integer/half-frame samples:
calibrated hinge plane, evaluated joint bounds, fixed bone lengths, unchanged
fist, socket transforms, palm-down orientation, wrist-skin/shaft intersections,
shaft intersections with visible horse/tack/live outfit/shield surfaces,
anchored pelvis/legs/horse, continuity and loop closure. As in R45, intentional
contact inside the cupped palm/fingers is not treated as a wrist exemption.

The correction-specific check additionally requires:

- elbow at least 40 mm outward in the chest frame;
- actual hinge within 30° of the outward guide projected perpendicular to the
  upper arm;
- spine channel translations/scales unchanged, with each local rotation offset
  within the limited authored profile;
- at least 120 mm of body-driven shoulder travel and a chest turn exceeding 25°.

These distances/angles are **art-direction bounds for this rig and attack**,
not universal physiological limits. They were selected to distinguish the
shown correction from the rejected R45. `rejected_r45_diagnostic.json` records
that R45 had only 2.7–7.1 mm of outward offset at rest/wind-up and a 52° inward
hinge-guide deviation at reach. The new guard must reject the old complaint
keys rather than treating the old broad hinge pass as approval.

Read actual coverage and results in `build_receipt.json` and `saved_checks.json`.
Sampling does not establish continuous collision freedom or certify all body
anatomy. Visual author review remains required. The isolated horse is stationary.

The completed build checked 97 joint/grip/clearance samples and 97 body/elbow
samples: minimum outward offset 59.4 mm, maximum hinge-guide deviation 25.03°,
178.5 mm of body-driven shoulder travel, and 32.17° of chest movement from the
ready pose. The spear grip's total forward travel is 559.3 mm. All 97 rejected
R45 samples fail the new pose-specific guide. Fresh-reopen results are recorded
separately, rather than copied from the build.

## Review package

- `border_rider_body_jab_two_views_r46.gif`: true side and close three-quarter.
- `border_rider_body_jab_full_horse_r46.gif`: full horse at native camera inclination,
  rotated in camera azimuth to show the flank.
- `elbow_body_before_after_r46.jpg`: matched front/side comparisons of R45 and R46.
- `body_jab_extra_angles_r46.jpg`: front/back and shield-hidden diagnostic views.
- `all_body_jab_phases_*_r46.jpg`: every displayed phase, including recovery.
- `build_receipt.json`, `saved_checks.json`, `media_receipt.json`: exact input,
  native candidate, recipe and review-media hashes.
- Native local candidate: `_work/Border_Rider_Body_Second_Jab_R46.blend`.

The action has 49 dense keys at 24 fps; 48 intervals form a two-second review
loop. GIFs sample every other frame, retain phase labels, and close at the same
start pose. Native carrier/contact timing remains a later step after approval.
The compositor adds backgrounds, labels and GIF timing to actual Cycles images;
it never edits anatomy or generates intermediate images.

## Reproduce

From the repository root:

```powershell
# Read-only diagnosis of the rejected R45 in the same anatomical frame.
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/low_jab_r45/_work/Border_Rider_Low_Second_Jab_R45.blend `
  -Script art/border_rider/candidates/shared_mount/diagnose_elbow_r46.py `
  -Tag br_r45_rejected_elbow

pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/arm_controls_r44/_work/Border_Rider_Arm_Controls_R44.blend `
  -Script art/border_rider/candidates/shared_mount/build_body_jab_r46.py `
  -ScriptArgs '--checks-only' -Tag br_body_jab_r46_build

pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend `
  -Script art/border_rider/candidates/shared_mount/verify_body_jab_r46.py `
  -Tag br_body_jab_r46_saved_review

python art/border_rider/candidates/shared_mount/compose_body_jab_r46.py
```

Use Blender 4.4 and Python with Pillow. The headless runner uses two Blender
threads below normal priority. No desktop control or game launch is needed.

## Process lesson from this correction

A valid native elbow hinge can still face the wrong way because its shoulder
parent is rotated. A fixed world-X elbow offset did not adequately protect R45.
Check both the elbow location and the calibrated hinge orientation in a posed
torso frame, across the complete action. Also measure actual shoulder-root
travel and spine motion: upper-arm rotation alone is not evidence that the body
contributes. Keep the rejected animation as a test fixture, inspect matched
front/side views, and preserve the original hand and weapon fitting.

The R46 fitter also uses bounded central finite differences. The old positive-only
clipped probe produced a zero derivative at an upper bound, potentially keeping
a shoulder or wrist stuck there. R46 takes its one-sided derivative *into* the
feasible region at a bound and accepts only decreasing line-search steps. The
small derivative regression check covers lower/upper limits and interior points;
the actual saved-pose checks still decide whether the resulting fit is acceptable.
Use threshold margins for the elbow guide rather than forcing an exact hinge
normal at every instant: an exact-normal objective can trade away hand direction
or shaft clearance. Palm orientation and the shaft's horse-side clearance remain
explicit fitting targets and are verified on actual evaluated geometry.
