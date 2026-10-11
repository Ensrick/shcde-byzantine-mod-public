# Mameluke scale armor color and shield correction (R95)

R94 was rejected by the author: “The color of the armor hasn't been updated at
all. His shield is now tilted inward.” R95 is a separate static candidate for
review. The accepted R93 head/neck is unchanged. R94 sources, galleries, logs,
receipts and backup remain available; their older successful checks do not
override the author's rejection. Nothing is installed.

## What changed

R94 only rebound the old R89 material library. On the scale materials, the
metallic reflectance image also controlled the blend between original silver
albedo and the selected finish. That retained about 17–30% of the original color
on the measured metal pixels, weakening the desired finish. R95 makes separate
color-region selection with a clamped smooth transition from 0.08 to 0.28 of
that same grayscale map. Above 0.28 the chosen finish has full coverage; at or
below 0.08 the original leather color is preserved. Original metal reflectance,
roughness, normals, worn detail, source texture bytes and UVs are unchanged.

Fifty derived materials cover the five existing finishes, each with gold and
silver trim. The finish families remain warm dark metal, blue-grey, dark ruddy
red, muted brass and charcoal. The complete scale outfit and boots match the
horse body/neck/head armor. The existing helmet, shield, ornament, edging and
trim-matched equipment materials are retained. The blade remains steel. Cloth,
team-color assignments and loadout are unchanged.

The shield inherited an additional inward tilt during the earlier R92 carrier
transfer, rather than during R94 recoloring. Its measured surface-normal
elevation rose from 13.49° in R89 to 46.63° in R93/R94. R95 restores the R89
attitude by rotating only the rigid shield about the current actual palm grip
socket. The arm, wrist, fist, center handle, shield mesh and UVs remain untouched.
Front, true side and quarter before/after views accompany the close-up.

## Reproduce from frozen sources

Use the private repository's previous recipes and recorded source files; all
native filenames/hashes are in `scene_receipt.json`. Headless Blender 4.4:

```powershell
./art/mameluke/design_r95/run.ps1 -Stage probe -Tag UNIQUE_PROBE
./art/mameluke/design_r95/run.ps1 -Stage build -Tag UNIQUE_BUILD
./art/mameluke/design_r95/run.ps1 -Stage check_contacts -Tag UNIQUE_CONTACTS
./art/mameluke/design_r95/run.ps1 -Stage coverage_check -Tag UNIQUE_COVERAGE
./art/mameluke/design_r95/run.ps1 -Stage preview -Tag UNIQUE_PROOF
./art/mameluke/design_r95/run.ps1 -Stage variants -Tag UNIQUE_VARIANTS
```

These scripts refuse to overwrite evidence. Repeating the build or renders
requires a new revision and output namespace, not just a new log tag. Use the
bundled Python to run `compose_proof.py`, then `compose.py` once the corresponding
render receipts exist. Only after opening all outputs record a self-review and
run `finish.py` for the private gallery and verified ZIP.

All ten material sets are packed in the saved native; switch them with the
existing `design_r89/palettes.apply(registry, key)` using the R95 registry,
for example `blue_grey_silver`. Do not load R94's old registry for this model.

## Evidence and limits

`build.py` verifies exact preservation before saving and again after reopening:
125 meshes, geometry/UVs/weights/shape keys, accepted head normals and pose,
three rest rigs and poses, 24 original actions, 269 original material graphs and
97 packed images. Exceptions are explicit derived material bindings and the
shield's rigid mount. No existing shader is edited in place.

`coverage_check.py` reads all pixels of the actual saved source metallic maps,
checks the former partial-color baseline against corrected full metal coverage,
and verifies all 50 color-factor replacements and every other graph edge. This
is unweighted image-space coverage, not UV-visible area, a visual verdict or a
motion test. Synthetic sample values in `scene_receipt.json` are explanatory;
they are not the actual source-image regression.

`shield_contact_check.json` compares actual baseline/candidate narrow-phase
triangle crossings against nearby visible rider and equipment surfaces. No new
crossings were found. The intended center handle is excluded. This does not
prove containment clearance or future action fit; appearance still needs the
author's verdict.

Eleven matched proof renders use the same saved frame, fixed cameras and
production hoplite-b lighting. Twenty further renders show all ten corrected
finish/trim sets in complete mounted and close-up views. Native transparent
pixels are composited on neutral grey RGB(75,78,82); only labels, layout and
gallery-grid resampling are added. There is no raster recoloring. Original
before/after cameras are identical. All delivered images must be opened before
reporting the gallery ready.

The existing private recurve bow is temporarily imported only for rendering,
then its original proxy is restored. It is not saved in the native or packaged
as source. The R95 ownership helper captures imported datablocks immediately
after import, before rendering adds the unrelated `Render Result`. Both actual
render jobs must complete cleanup successfully. The failed v1 and its logs are
preserved in `failure/` and `logs/`; see `INCIDENT.md`.

The original action bank remains retained on its old rig, not connected or
revalidated on this separate static scale carrier. Author color/shield approval,
motion adaptation and all-action clearance, all teams/coats/loadouts and mounted
bow banks, sprites and game integration remain open. No game, Steam, desktop or
shared Cataphract modification is part of this correction.

Nordwar's *Fantasy scaled armor* retains its CC BY 4.0 provenance:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Other assets retain the private repository's existing provenance. This package
is a private work backup, not a public redistribution release.
