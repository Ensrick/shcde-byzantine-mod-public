# R16: Donor Cross Cleanup

State: **PROPOSED**, static material review only. No install or animation export.
Source is R15's packed mounted candidate, commit `68d8bd80`, SHA-256
`51906e32868e06c847045e05319c804ad5c790efc860743a3caeaaba5f6c0261`.
R15's narrower seated skirt and lance carry remain proposed, not approved.
Purchased donor maps, arrays, scenes and renders remain in private scratch storage;
the manifest uses logical path bases, not personal paths or redistributed assets.

## Cause And Correction

The R4 neutral-colour recipe averages the donor albedo without removing its red
Templar print first. That print becomes a darker neutral cross; the later white
material makes it conspicuous. The packed normal map separately retains a stitched
outline. Roughness and metallic diagnostics showed no corresponding print and
are left unchanged. The intended configurable crosses are separate glyph textures
and must not be erased with the old donor paint.

`export_arrays.py` captures the exact float pixels of the donor, neutral albedo,
normal and cloth mask. `repair_maps.py` finds the nonempty donor chest-print
component (67,040 texels) at its recorded UV location. A 24-texel fringe covers
the old pigment/antialiasing; the diffuse repair selects 134,421 cloth texels.
The normal repair selects a narrow inside/outside boundary band, 43,283 texels.
It repairs the low-frequency field and restores nearby unprinted weave residual,
not a smooth cross-shaped strip. Alpha and every unselected array texel remain exact.

The local algorithm uses OpenCV 5.0.0 installed in private scratch, not in the
shared runtime. Three independent float32 channels use NS radius 3; the supported
single-channel float input and mask semantics are documented in
[OpenCV's inpaint reference](https://docs.opencv.org/4.13.0/d7/d8b/group__photo__inpaint.html).
This is deterministic image processing, not an image generator. The normal weave
reconstruction is a local trial, not a claim that the original embroidery can be
recovered exactly.

`build.py` copies all 27 rider materials (body, mantle and cape across nine choices).
Named `R16 reversible diffuse/normal` nodes blend the retained originals with packed
derived maps only through the repair mask times actual cloth coverage. Body layers
retain R14's actual-glove exclusion attribute. The new print/tint networks and all
roughness/metallic inputs are unchanged. Original material choices survive fresh
opening; `r16_rollback_bank` stores their bank. Reassigning that bank with the existing
selection helper restores the original look, or bypass either R16 mix layer locally.

## Verification And Review

- `verify.py` compares all 102 scene meshes, including coordinates, topology,
  material indices, weights, UVs and corner colours, plus object transforms and
  all rig pose/rest matrices. It checks original packed pixels, 27 unchanged
  print/tint, roughness and metallic networks, and all 108 appearance choices.
- `render.py` uses fixed production Cycles lights, Standard/None, zero exposure,
  CPU, 32 samples and seed 0. Matched source/candidate views include chest, mantle,
  front, side, back, three-quarter and native density. Bare-cloth diagnostics
  hide only the new glyph temporarily; they are not a selectable look.
  Full-model views fit the same visible geometry bounds before/after with 8 percent
  margin, and composition rejects alpha touching the frame edge. Earlier inherited
  framing clipped the pennant; those private render trials remain separate.
  Review sheets crop transparent borders only; fixed native 1x pixels are untouched.
- `compose.py` applies the game's native red/blue pixel formula. All 18 paired
  masks and beauty alpha channels must match the source exactly. Untouched 1x
  and nearest 4x proofs are separate from smooth-resized 3D review sheets.

No joints, contacts, strain, cloth motion or installed sprites are newly qualified.
R15's 45 protected upper mail/tunic junction contacts remain an inherited limitation.
Historical previews and existing foot atlases are not silently overwritten.
These derived maps/material layers are the proposed clean source for future exports;
the author must review it before any carrier atlas rebuild or deployment.
R12's provenance restrictions still apply: the purchased rider's redistribution
rights remain unresolved, the horse is Kenchoo CC BY-NC-SA and tack Naminoff CC BY.
No new asset was imported, and this is not release-cleared or an all-CC0 bank.

## Repeatable Lesson

Neutralization is not emblem removal. Inspect the donor albedo and normal separately,
and show unprinted white-cloth diagnostics before adding a new insignia. First local
trials used broad normal inpainting and then a narrow smooth fill; both retained a
cross-shaped texture discontinuity. Adding unprinted weave residual removed that
visible band in the reviewed candidate. Trial folders are retained, not overwritten.

## Reproduction

Scripts take source/scratch/output paths as arguments. Run headlessly in order:
`inspect.py`, `export_arrays.py`, `repair_maps.py`, `build.py`, `verify.py`,
`render.py` in `proof` and `styles` modes for both source and candidate,
then `compose.py` with the native palette and a local font. Fresh output directories
are required. The manifest records every actual input and author-facing media hash.
