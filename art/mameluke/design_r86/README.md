# R86: complete Mameluke scale outfit, excluding the head

Author correction: “No, replace the entirety of the body armor with scale mail
outfit. The entire body minus the head.” R85b's torso-only result is rejected;
its native, recipe, images and Downloads archive are preserved. No installation
occurred. The earlier source action approvals remain separate and unchanged.

## Current candidate

`final_scene_receipt.json` identifies the separate R86c packed native.
It uses **the actual complete Fantasy scaled armor outfit by nordwar**, rather
than painting scales onto the old lamellar cuirass. Both authored meshes,
Torso and boots, provide the chest/back coat, scale sleeves, shoulder plates,
lower padded coat and side scale panels, trousers, forearm armor, greaves and
boots. The head/face/beard, helmet/turban, current original fists, sash, shield,
saber/bow/quiver/scabbard, horse and tack remain from the source scene.

The original lamellar body, separate original limb armor and old front mail
liner are reversibly hidden. Original mesh coordinates, UVs, weights, shape
keys, shader networks, actions and original rig/equipment poses are protected.
No original hand or finger is reposed or deformed. The added donor's glove
fingers are masked away so it cannot introduce a second hand over the original
grip. Donor crossing chest/back belts, waist belt and pouch are removed by
verified authored components; the current Mameluke sash remains.

Donor UVs and original worn PBR maps remain intact. This is one representative
full-outfit native design, **not the finished palette/team/loadout gallery**.
The original donor blue/steel scale finish is visible on this representative
outfit; matching all prior armor finishes/trims and team cloth variants remains
after the full outfit's author review. No claims of all-finish propagation.

## Fitting recipe and review

`probe.py` loads the entire original donor scene to capture its evaluated world
matrices, component topology/bounds and current native anatomical landmarks.
`donor_review.py` renders the original authored outfit, confirming front/back
by its chest straps, apron and boot toes. `build_v3.py` is the current recipe.
It maps garment shoulder/elbow/wrist/hip/knee/ankle frames into the existing rig
rest skeleton, with blended garment-only weights. Lower coat sections follow
the riding thighs. The existing body/joints/actions are never edited to fit it.

Original donor matrix values must come from the **complete evaluated original
scene**, pinned by its hash. Appending individual objects can leave original
parent transforms unevaluated. The first recipe used those wrong incoming
matrices and created a vastly oversized shell. Its exact native, three actual
failed renders, recipes/receipts/logs and bounds diagnostic are preserved locally
and in `failed_first_fit/`; it is not a valid candidate. See `INCIDENT.md`.

`audit_final.py` reproduces that actual native size failure RED, then checks the
corrected saved native GREEN, including finite UV/surfaces, normalized real
deform weights, active masks and packed donor maps. `build_v3.py` additionally
checks/reopens all protected original meshes/materials/actions and five actual
native rig/equipment phases. Its garment envelope checks expose giant imported
geometry rather than mistaking finite coordinates for a valid fit.

`render.py` makes eight full-mount facings plus four unobscured rider inspection
views with original sprite lights, in headless Cycles. Horse/tack visibility
changes only in memory for explicitly labeled inspection views. Detailed private
bow geometry is substituted in memory only and is not saved/packaged. `compose.py`
only arranges and scales actual render PNGs; it does not paint sprites.

Reproduce from the hash-pinned local source records using Blender 4.4 and the
bundled Python/Pillow runtime. Headless wrapper in the shared checkout:

```powershell
& ./art/varangian/gear/run_blender.ps1 -Script C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r86/build_v3.py -Tag mam_r86c_build
& ./art/varangian/gear/run_blender.ps1 -Script C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r86/audit_final.py -Tag mam_r86b_audit
& ./art/varangian/gear/run_blender.ps1 -Script C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r86/render.py -Tag mam_r86b_render -ScriptArgs final_scene_receipt.json
```

Recipes refuse to overwrite an existing native. `start.py` is the intake and
claim record, not a build step to repeat over reviewed evidence. The complete
original source asset and previous current native must be available at their
pinned paths; this review snapshot is not a standalone game/community package.

## Provenance and limits

Fantasy scaled armor: **nordwar**, **CC BY 4.0**:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276

Original archive SHA256:
`d499a08ae5880425db511ee70a8376cdf3eddfa01dc404e61d28fb4060491975`.
Prepared original donor SHA256:
`89cc5ee5c865e4ffea31da0ac04f12eb568bfed6c6cd08f20c8f088bd94802b1`.
The source license metadata is in `../asset_review_r2/source_pages.json`.
Adaptation: full source outfit fitted/skinned to the native Mameluke rider;
cross belts and donor glove fingers excluded. Retain attribution on derivatives.
Other inherited assets retain their separate existing provenance and limits.

Coverage: one representative saved mounted relaxed-idle outfit; five numeric
native phase samples and complete multi-angle static images. This does **not**
certify every combat/shooting/death/movement garment intersection or final team
mask/export. Complete action adaptation and the all-variant gallery remain open.
Author native verdict pending. No sprite export, runtime change, game/Steam launch,
desktop control or installation.

R86b component49..108 sleeve shortcut incorrectly included a lower hem triangle.
Actual camera ray picking identified component56/face2522, with original donor
negative-z coat-hem bounds. Current sleeve identification uses resolved arm
components57..60 and73..108; remaining skirt/belt/collar components retain
trunk/thigh placement. Failed native/media/receipts remain separate.
