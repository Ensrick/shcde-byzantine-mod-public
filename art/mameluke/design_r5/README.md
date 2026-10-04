# Mameluke R5 — diagonal belt removed front and back

Author: “Remove the belt over the back too.” This also completes the earlier
request to remove the shoulder belt. Frozen source is the R4 fitted sash scene,
SHA256 `c81f9fcfa950e7ef6666fc6e88e896bf713f01bbc293ac6889bfe9499ac2c71f`.

Reuse the verified R4 selection of connected parts 15–19, 26, 27 and 30:
419 vertices / 534 faces, including front/back strap, gold buttons and buckle.
The highlighted front/rear proof is retained in R4's private scratch folder.
Create a separate armor mesh copy and append a Mask modifier after existing
modifiers. Existing waist-belt mask remains; original geometry, UVs, materials,
fitted sash and bone poses remain unchanged. Preserve original armor hidden.

`build_review.py` saves and reopens the actual candidate, verifies the visible
face reduction and protected sash/rig, then renders front/rear before/after
under production Cycles lighting. Run with the existing headless Blender
wrapper, then compose the paired images with the bundled Pillow Python.

This is static visibility work; author review and animation coverage are
pending. No sprite export or deployment. Other requested hand/sabre, shield,
Nordwar limb parts, collar/finish and horse material corrections remain queued.
