# R19 — disappearing jacket correction

Author feedback on R18: “Much better, but why am I seeing some textures
flickering? His torso disappears sometimes.” Preserve the complete attack,
original grip and approved costume materials while correcting the disappearing
surface. Headless only; no game export.

Protected source:
`D:/CodexArtBackups/lord-attack-r18/complete_diagonal/Lord_R18_Continuous_Attack_REVIEW.blend`
SHA256 `c1246ec1b2f87ac178fde8daa45b2542b50817d8c79c32cab2fbdedecc9538b0`.

Candidate:
`D:/CodexArtBackups/lord-attack-r18/flicker_r19/Lord_R19_Stable_Jacket_Attack_REVIEW.blend`
SHA256 `909a74bdb17b349d84ff1b3d64274a91532bf66b198d64b1323b4bdb82a4bb52`.

## Cause and correction

The imported chest armor stays enabled and has 1,474 evaluated vertices in every
sampled frame. The underlying `Male_Peasant_Body` jacket has a live R41 Boolean
that subtracts an animated chest-armor envelope. Its evaluated vertex count
drops abruptly from roughly 2,600 to 1,426–1,447 in several poses, including
frames 12, 27 and 36. A fresh render without persistent geometry caching and
with 32 samples reproduced the missing covering at frame 36. GIF decoding
matches the original PNGs closely; this particular disappearance is in the
rendered geometry.

R19 freezes the good frame-0 evaluated trim, inverse-binds that derived surface
to the original native skeleton, and reapplies the original stature transform
after skinning. It removes the live Boolean from this derived object's stack.
The original raw mesh remains as a protected datablock and the entire R18 file
is unchanged. All 83 other raw mesh objects, all 30 actions and the 83 rest bones
are checked unchanged. Materials and motion are not authored anew.

Some Boolean-created cut-edge vertices had no deform weights. Only those
vertices receive barycentrically interpolated weights from the nearest actual
pre-cut jacket triangle in the reference pose. Their measured source-surface
distances are below 0.00000013 m. The corrected reference surface matches R18
within 0.00000024 m. The corrected jacket's face/vertex counts are constant in
all 109 integer poses. Constant counts alone do not establish correct fitting.

`audit_stable_jacket.py` reopens both scenes: all 30 actions and all 109 integer
rig/weapon poses are identical; UVs are finite. Every noncoat body polygon is
matched once with a 2-micrometer maximum corner-distance requirement. The
measured maximum noncoat surface difference is 0.00000036 m. The raw
comparator retains 88,310 differences from the deliberate derived body mesh;
a separate scope check confirms all 83 other semantic mesh records, materials,
images and rest rig remain identical, with only the body mesh name changing in
the object hierarchy. The comparator is not weakened.

Coat/armor triangle crossings remain in the frozen trim, up to 524 pairs in the
integer audit. Stable topology fixes the intermittent loss, but this result
does not claim complete garment clearance. Inspect the visible fit through the
action and retain the remaining contacts as a separate limitation. The corrected
preview uses the original fixed cameras and production shaders. Denoising at
16 samples reduces the grain/shimmer of the earlier 8-sample review. These are
preview settings, not a change to the unit's material maps or colors.

The covered rear-waist skirt contacts and rigid cape transport from R18 remain
separate tasks. Author review is pending; this is not a game deployment.

## Reproduce

Use `run_review.ps1` with the protected R18 scene and `fix_jacket_flicker.py`
(mode `build`); then the R19 scene with `audit_stable_jacket.py` (`audit`) and
`render_stable_jacket.py` (`all`). Keep the hidden two-thread 900-second worker
limit. Rendering resumes only with matching scene/script/settings receipts.
Use `package_stable_jacket.py` with the configured Pillow runtime after the
complete frame set is present. Outputs and reports live in `flicker_r19` on D.

Review status and file hashes are recorded in `review/receipt.json` when the
package is complete; do not infer approval from a candidate file's existence.

## Finished review package

All five views are rendered through the complete 3.6-second cycle. The five
contact sheets and intermediate opposite-side frames 12/36/45/75 were inspected.
The torso/shoulder covering stays present in these sampled images, including the
formerly failing poses. This establishes the observed disappearance correction;
the measured coat/armor contacts are still recorded and not certified clear.

`review/attack_front_quarter_side.gif` and `review/attack_opposite_rear.gif` use
the actual renders at 1x speed, with one fixed palette per complete GIF. No
artificial holds or synthesized replacement imagery. Camera receipt matrices
are resolved after dependency evaluation by `check_stable_cameras.py`, using
the same fixed inputs as the renderer. The previous unevaluated bank is retained
in the receipt. `final_manifest.json` freezes the review evidence; author
approval is pending.
