# R7 — uniform helmet fit

Author correction: “The proportions MUST remain the same, simply shrink the
helmet to fit the head better, it's still too large.” R6's different width,
depth and height scales are rejected. Do not use R6 as a shape donor.

Build directly from the preserved original helmet in the frozen R5 scene.
The only permitted helmet fitting controls are uniform scale, rigid rotation
and translation. All three scale factors are 0.88; no vertices, textures,
materials, helmet parts or body/pose data are edited. The relative transform's
three singular values must match 0.88 within 1e-6, protecting original proportions
despite the head-frame rotation. The old source mesh remains in the scene hidden.

The helmet is seated at the measured brow/eye height and centered against the
actual scalp region in the Head bone frame. The head mesh's shoulder/neck
vertices and the helmet's flared mail skirt are not used as scalp/cap bounds.
These are chosen fitting parameters, subject to author review. A smaller 0.82
trial was rejected locally: the back of the head protruded through the shell
even after a rigid seating adjustment. Do not reuse that trial.
Final seating is 14 mm rearward of the measured scalp-center anchor and 18 mm
above the measured eye-center height; this removed the exposed rear skull in
the inspected rear/side renders. The final head/helmet triangle-pair count is
2,367 versus the original 2,624. This is not proof of zero contact, particularly
around the nasal guard and mail; full action clearance remains untested.

`build_review.py` runs headlessly through `art/varangian/gear/run_blender.ps1`.
It verifies the source hash, shared helmet mesh/UV/materials, all 113 original
world transforms and both rig poses, including save/reopen checks. `compose.py`
validates the media receipt and composes actual Cycles views. Before images
show the rejected R6 fit; after images show the uniform R7 candidate.
`verify_saved.py` independently checks uniform scale after reopening, verifies
the visible helmet shares the untouched source mesh and confirms comparison
proxies are absent from the saved candidate.

Editable result: `_work/Mameluke_Uniform_Helmet_R7.blend`. Static front, side,
rear and quarter review only; animation and game acceptance remain pending.
Triangle-pair contact counts are diagnostic, not a collision-free certificate.
Other queued Mameluke corrections are unchanged and remain pending.
