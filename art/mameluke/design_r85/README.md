# R85: separate Mameluke scale-mail torso

Author: “Before game integration, we have to make a Scale Mail variant.”
The shown R84 representative saber gallop is approved separately by exact native
and media hashes. Gallery work now depends on reviewing this added armor design.

This candidate starts from the approved R74 equipped relaxed saber scene. It
changes the chest and back cuirass material to overlapping scale-mail relief.
The actual Nordwar scale-armor albedo and normal maps are mapped into the two
verified original torso UV islands, with the scale metal tinted to the existing
ruddy armor palette. Roughness comes from the donor map. Original gold ornament
keeps its original perimeter shader. Internal lamellar lacing is replaced with
the scale field. The collar, shoulders, sleeves, limbs, cloth, helmet,
shield, horse and all equipment keep their current appearance and geometry.

This is a material variant on the original fitted, skinned shell. Individual
scales are represented by PBR texture relief, with no displacement or separate
plate geometry. It preserves the silhouette and current attachment/skinning,
without claiming a newly modeled scale-edge silhouette.

`start.py` pins the current source and scoped approval and claims the work.
`inventory.py` reads the actual visible assembly and shader path. `identify.py`
calibrates chest/back UV fields, collar exclusion and the donor map hashes.
`build.py` creates a separate packed native file and reopens it. It compares
original meshes, UVs, weights, shape keys, every original shader/action and five
complete equipped geometry/pose samples. Only selected face material indices
and one copied material slot are allowed to differ; all other source state is
protected. Geometry checks are preservation evidence, not a new contact audit.
`render.py` creates before/after images at the same native frame, cameras,
Cycles sprite lights and resolution, from all eight facings plus close front
and back. Private detailed bow is substituted in memory for review only.

The first material candidate lost the torso perimeter gold because its derived
mask sampled the raw texture. Actual gold bindings are generated later in the
original R15 shader on the active **OBJECT material override**, not the mesh's
underlying DATA slot. Its exact native, recipes, receipts and review frames are
retained in `failed_trim_review/` and the owned C: output directory. Do not use
that first native for delivery. `corrected_scene_receipt.json` identifies the
current separate **R85b** packed native file.

`correct_trim.py` restores the original shader over calibrated front/back
perimeter bands, leaving the new scales in the interior. It verifies exact
geometry/UVs/weights/shape keys, all preceding shaders/actions and five actual
rig/attachment phases before and after save/reopen. Its isolated **actual Cycles**
UV-plane mask regression reproduces the lost border on the failed branch and
checks six border/interior locations on the corrected branch. This proves mask
routing at those samples, separately from full native visual acceptance.
`render_corrected.py` rerenders all ten corrected scale views and reuses the
unchanged ten native lamellar comparison views, with original helper/light hashes
checked. `compose_corrected.py` produces the final current before/after images.
`finish.py` is run only after those complete images have been opened and inspected.

Repeatable lessons: inventory **material_slots** to resolve OBJECT overrides,
then follow the effective original shader graph rather than the raw albedo.
Compare rigid-prop object states at the recorded animation phase; the untouched
source itself fails a frame1-vs-frame73 bitwise comparator. Both failures and
causal RED/GREEN receipts remain separate from the pending author verdict.

Donor: **Fantasy scaled armor**, by **nordwar**, **CC BY 4.0**.
Source page: https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Original downloaded archive SHA256:
`d499a08ae5880425db511ee70a8376cdf3eddfa01dc404e61d28fb4060491975`.
Local original license metadata is recorded in `asset_review_r2/source_pages.json`.
Adaptation: original scale fields remapped and tinted onto the fitted rider;
body/skeleton and current unit assembly are separately sourced in earlier receipts.
Keep attribution with any distributed derivative. The live Sketchfab page returned
403 during this review; this receipt uses the preserved original source metadata.

Author visual verdict pending. Only one representative armor/trim/team/loadout
is compared here; the full variant/team/horse/loadout gallery and the Mameluke
mounted-bow independent aim/gait/layer audit remain open. No sprite export,
runtime changes, game launch, desktop control or installation.
