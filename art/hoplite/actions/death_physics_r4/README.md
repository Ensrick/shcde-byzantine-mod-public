# Hoplite melee death R4: knees first

Author: "maybe falling to the knees a bit first" (2026-10-02).
Revise only the melee onset: a visible drop onto the knees before the soft
forward collapse, retaining the flat prone landing and limbs clear of the body.
R2 ranged is approved and protected. R3 melee is a correction checkpoint, not
approved. Preserve the original outfit/materials, fingers, rest bones and scales.
Review only; no sprites, runtime edits or installation.

Source model: `buckle_metal_candidate/hoplite_buckle_metal.blend`, SHA256
F17D6E84B4CA11E3836CD70D8B1ED469CD8E38CCB559BC8D7493B867CC3BE132.
Human reference: Quaternius Universal Animation Library 1, Fixing_Kneeling, CC0.
Inspect the knee-drop pose before rendering the full Cycles review. Numeric
sampling is not continuous mesh collision or anatomical certification.

The reference-led descent reaches both knees by source frame 18, with a brief
support beat before physics release at frame 24. The original one-knee reference
is adapted by gradually bringing the other leg alongside it. Small torso/neck
ranges keep the soft forward collapse. The knee limits gradually open during
the fall so the shins unfold; late art cleanup of the physics bake eases out
remaining waist curl and torso roll. Raw Bullet motion is retained separately.
The spear/shield release moves with the later collapse. R2 ranged and R3 review
sources stay unchanged; R3 remains a diagnostic checkpoint needing this correction.

Fresh saved-scene checks cover 449 quarter-frame samples and 24 native poses,
21 knee-support samples at frames 18–23, 292 contact-window and 269 settled
landmark samples. Both knee joints stay within 9.32 cm of the floor while the
head remains above 92.42 cm during the support beat. No checked elbow/wrist/knee/
ankle lies beneath the torso in the contact/settled windows. Final chest facing
is 4.77 degrees from horizontal, with 2.65 degrees waist flex. Minimum sampled
body floor clearance is 0.34 mm; native poses clear by 3.75 mm. Geometry,
materials, 65 rest bones, saved scales and 40 original finger rotations are
preserved. These measurements do not certify natural motion or full collision
freedom; review the multi-angle Cycles clip.

Reproduce headlessly in Blender 4.4: generate `reference_pose.json` with
`probe_reference.py -- forward`, then `build.py -- forward`,
`finalize.py -- forward`, `audit.py -- forward`, `material_audit.py`.
Set `HOPLITE_HELMET=metal`; run `render.py -- --kind forward --native --cpu`.
Render final `--still`, `--still --before`, `--still --diagnostic`, and the knee
beat using `--still --native --phase 9` with/without `--before`/`--diagnostic`.
Package and verify with the bundled Python (`package.py`, `record_review.py`).
Native timing is 24 phases at 75 ms, with a one-second corpse hold in the GIF.
The carrier death sequence is documented in `CARRIER_KNIGHT.md`/`CARRIER_PIKEMAN.md`.
R4 melee is pending author review; no sprites exported or installed.
