# R36 fixed native cape: saved review checkpoint

The author's neck/shoulder correction remains under review. This checkpoint
adds only a new cape to exact approved R34. Body, fists, carry walk, purple
cloth, gold fittings, original actions and hidden garment assets are protected.
No sprites or installation are authorized by this review. Headless Blender only.

## Actual saved result

`native_bilinear_fixed_v1/Lord_R36_Cloaked_Walk.blend`, under the external
R36 artifact root, SHA256
`fb749b778d48cf8c948c6b1c5685f78acd9d6e4d88e246431b157098a6faef7f`.
Source R34 SHA256
`5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4`.
The capped solve actually recorded 799 native frames, 0 through 798. Its latest
complete 121-sample walking window is native 600 through 720, replayed at
saved scene 240 through 360. No missing samples or closing poses were invented.

The physical cloth is 60 by 73 vertices, with 4,248 quads and 8,496 explicitly
oriented base triangles. Fixed triangulation precedes both the native Cloth
modifier and the replay's 2 mm Solidify shell. Every native sample records
and verifies the same oriented connectivity. Original eight attachment
coordinates are unchanged, with an explicit finer-grid index mapping.

## Finished focused checks

The independent saved-scene audit completed in 285.547 seconds:

- All 121 original visible actor and complete rig phases match exact R34.
- All 121 integer and 120 half-frame replay evaluations match the recorded
  cloth; maximum position error is 0.000124 mm. All eight attachment targets
  match the original spine binding, with maximum native pin error 0.000004 mm.
- Fixed oriented connectivity matches at all 241 replay samples.
- The actual 2 mm shell, including both sheets and its rim (8,760 vertices;
  17,516 triangles), has **zero exact crossing pairs** with all 34 equipped
  collision targets at **all 121 integer walking phases**. No target, sheet,
  neckline region or pinned region is exempted.

Focused receipt: external
`attachment_review/bilinear_fixed_saved_v1/audit.json`, SHA256
`86e86d4d38e604ce95cadd150b74625206e2ae3ed1b54784f392bef31d17a1e0`.
Actual per-phase contact rows SHA256
`f07d82e57651d2780b7a029e1560887ceedfda23932af1b5f3a7b87bdb5d3ff2`.
This contact check does not certify arbitrary subframe clearance, cloth-self
clearance, other Lord actions, appearance or author acceptance.

## Visual and loop status

The complete four-angle walking MP4 is now in
`C:/Users/danjo/Downloads/Lord_Cloak_Walk_R36_Fixed/all_angles_walk.mp4`
(960 by 1,152; 60 frames at 30 fps; two seconds; 1,016,602 bytes). Four component
MP4s and five stills, including a blue cloak, are available in the same folder.
Every component decoded frame and overview quadrant passes the frozen transport
pixel guard; these numerical checks establish intact transport, not natural drape.

Root personally inspected all 240 actual decoded component frames via twelve
contact sheets, all five stills, the three matched diagnostics and overview
frames 0, 30 and 59. Contact-sheet display was downscaled by the image viewer;
complete frame coverage is not microscopic full-resolution clearance proof.
No missing torso/material or gross face snag is visible in those images. The
cape hangs down the back and its folds change through the cycle. A broad
shoulder shelf, fairly flat central upper back and a small projecting clasp lip
remain visible; the lip becomes more upright late in the cycle. Natural drape
and acceptance remain the author's decision. [PROPOSED_REVIEW.json](PROPOSED_REVIEW.json)
binds the final candidate, receipts and video hashes without rewriting earlier
transport receipts that historically say visual review was pending.

**Loop remains OPEN:** actual end-to-start displacement is 169.464 mm maximum,
32.075 mm RMS. The native solver did not converge to a repeating cloth cycle
within its 20 minute limit. Fixed topology resolves the measured crossing
regression; it does not fix this separate temporal reset. This checkpoint must
not replace the current approved source/export or be described as game-ready.

The candidate-only complete original static comparison **passed** in 120.203
seconds against the previously captured R34 authority. Both complete typed
digests match: original geometry, mesh/rig bindings, rest/pose rigs, all 188
actions, all 71 materials, nine original shape inventories, attributes, UVs,
modifier controls, object controls, animation bindings and captured scene/
collection controls. Four new garment IDs were explicitly isolated only in
disposable memory; the native scene was reopened unchanged afterward. No
source recapture or native save. This certifies the frozen collector schemas,
not every possible Blender field. See `attachment_review/STATIC_PREPARATION.md`
for their precise boundaries.

Static receipt: external
`attachment_review/bilinear_fixed_static_v1/STATIC_AUDIT.json`, SHA256
`c5edaab742935f7b698cc6b77d1d9854c07e359026b0ec80c7541430410583db`.

## Reusable correction

Dense18's free panels changed their diagonal on saved reevaluation. Measured
actual surfaces cleared with the fitted diagonal and crossed with the later
diagonal. The new pipeline compares *oriented connectivity*, rather than
triangle order, at input consumption, each native step and saved integer/half
replay. Negative fixtures reject reversed winding, the opposite diagonal and
missing triangles. A harmless triangle ordering change is accepted. Keep the
failed consumer-order receipt and old raw/native trials; do not rewrite them
to claim a pass. See `attachment_review/DENSE18_CAUSAL_FINDINGS.md` and the
fixed helper/audit freeze records for the reproducible RED/GREEN evidence.
