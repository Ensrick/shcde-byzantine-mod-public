# Lord overhead preparation — R13, 2026-10-03

The author asked for the overhead strike, **starting with its overhead position**,
with the right hand sliding closer to the left. This candidate is one held pose
at frame 96, not a transition or complete strike. Author review is pending.

Selected scene: `raised/Lord_R13_Overhead_Preparation.blend`, SHA256
`a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
Source: `../skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend`, SHA256
`17848cfec1dc9e3b1254adf68ddd049dc021a1aeaf9177195862f239a0b9814e`.
The author accepted the shown R12 correction with “This is good”; that does not
approve this new pose, a full action or complete outfit clearance.

## Pose and preservation

Both complete arm chains fit the rigid mace's calibrated grip frames. The left
grip stays at shaft coordinate 0.70 m; the right moves from 1.20 to 0.93 m.
Nominal hand spacing is 230 mm (measured palm separation 228.84 mm), previously
500 mm. The shaft angles upward and back over the crown, with both grips above
the forehead. The R12 body/legs/stance and skirt binding are unchanged.

Original curled fingers, mesh/UV/skin data, materials, weapon size and all
16 original actions are preserved. A separate action,
`Lord_R13_Overhead_Preparation_raised`, holds this pose. Native calibrated
shoulder/elbow/forearm/wrist controls drive the arms; no finger posing or limb
translation/stretch is used. The original guard controller files are unchanged.

## Checks and remaining fit

`raised/verification.json` records fresh-reopen checks on 84 protected meshes,
83 material graphs and 16 actions, original non-arm joints and rigid transport
of both original fist shapes (maximum error below 0.00045 mm). Palm-target
errors are 0.178/0.024 mm; shaft/channel angular errors 1.437/0.202 degrees.
Both elbows retain their positive calibrated hinge; actual wrist bending is
about 7 degrees. The saved skirt still has zero trouser crossings.

The mace has zero triangle crossings against the tested chest, skirt, body,
trousers, cape and eight helmet parts. Both bracers clear the tested chest,
cape and helmet. **This is not a whole-outfit clearance pass:** the right donor
cuff has 3 triangle pairs against `Lord_Helmet_Sphere`; the left bound sleeve
has 42 against `Lord_Helmet_Cylinder.001`. Sleeve/chest and sleeve/cape contacts
also remain (left 130/194, right 97/332 pairs). Raised shoulders show unfinished
sleeve/cape fitting. These are triangle-pair counts, not penetration depths.
Finger-to-haft proximity checks do not certify an entirely intersection-free
grip. Continuous motion, equipment fitting and cape baking are not tested.

All seven actual rendered views were inspected: front, quarter, both sides,
back, hand close-up and an uncloaked arm diagnostic. `raised/render.json` records
camera matrices and pixel hashes. `overhead_review.png` arranges three unscaled
renders; it contains no generated imagery or painted correction.

## Reproduction and process lessons

Read [reference investigation](REFERENCE.md) before treating any source clip
as a donor. Run headlessly from the repository root with Blender 4.4:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/overhead_r13/prepare.py -Mode prepare -Tag lord-r13-prepare
python art/lord/animation_review/overhead_r13/fit.py raised
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/overhead_r13/build.py -Mode raised -Tag lord-r13-build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/overhead_r13/raised/Lord_R13_Overhead_Preparation.blend -Script art/lord/animation_review/overhead_r13/verify.py -Mode raised -Tag lord-r13-verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/overhead_r13/raised/Lord_R13_Overhead_Preparation.blend -Script art/lord/animation_review/overhead_r13/render.py -Mode raised -Tag lord-r13-render
python art/lord/animation_review/overhead_r13/compose.py
```

`controls.py` scopes an overhead profile to this candidate. Old idle outward-
elbow limits cannot simply certify an overhead pose. Positive hinge axes,
rest lengths and fixed translations/scales remain protected. The left elbow is
65 mm inside its shoulder-side plane but 232 mm in front of it; inspect the
actual uncloaked geometry. This is an authoring bound, not a clinical guarantee.

Two initial fits were rejected and retained as numeric evidence: an unreachable
nearly vertical shaft layout (`vertical_layout_rejected.json`), then the tilted
layout with idle-only outward-elbow bounds (`idle_outward_profile_rejected.json`).
After both failures, source geometry and the complete arm constraint profile
were re-inspected before changing bounded targets. Do not fix future failures
by twisting wrists, deforming fingers or silently weakening checks.

Next: author review of this held preparation; resolve raised outfit fit before
building a source-grounded full-body entry, hand slide, strike and recovery.
Nothing was installed, exported or changed in the source scene.
