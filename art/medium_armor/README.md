# Medium armor: chest source and native Armorer extraction

**Native GUI installed:** Armorer Heavy/Medium controls now use GUI R3 in
`ByzantineArmorerUI` 0.1.0. Seven installed files verified; live UI QA pending.
Selection is saved per workshop. Medium production is still unavailable and
the panel says so. See `../../runtime/economy/ARMORER_NATIVE_UI.md`.

**Current approved GUI asset:** `gui/medium_armor_normal.png` and
`gui/medium_armor_hover.png`, frozen from R3 after "Excellent, use that".
Use `gui/manifest.json` for source hashes and `gui/MediumArmor.Resources.xaml`
for resource keys. Torso and matching shoulders only; no cropping. Rack R4
and carry R3 static appearance are also approved. Integration and complete
carry animation assembly remain separate; the sections below retain history.

Latest author direction, 2026-10-02: use only the Viking lamellar chest used
by the Varangian. Keep it simple. Extract the game's Armorer and carry
animations and research how to replace the carried armor and add the good.
The earlier procedural icon in `art/lamellar/candidate` is rejected for this
task. Medium armor remains one resource covering scale mail and lamellar.

## Review

- **Latest requested native previews:** [workbench cycle](./_native/preview_targets/01_workshop_cycle.gif),
  [Heavy armor shield-carry walk](./_native/preview_targets/02_heavy_armor_carry.gif),
  [leather armor rack stock stages](./_native/preview_targets/03_leather_armor_rack.gif).
  [All three on one local page](./_native/preview_targets/index.html).
- [Chest-only front, three-quarter, back and inventory sizes](review/chest_review.png).
- [Native finished-armor carry, all eight directions](./_native/finished_armor_carry.gif).
- [Native iron carry, all eight directions](./_native/iron_carry.gif).
- [Native empty-hand/tool walk](./_native/empty_walk.gif).
- [Native workshop animation frames](./_native/workshop_survey.png).
- [Implementation research and feasibility](../../runtime/economy/MEDIUM_ARMOR_RESEARCH_2026-10-02.md).

These are a chest geometry review and extracted native animations. The chest
has **not** yet been composited into a carry sequence, author-approved or
installed. No game process was launched. Carry GIFs show the original good.

## Chest provenance and changes

Source: [Viking lamellar armor](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4)
by [nordwar](https://sketchfab.com/nordwar), CC BY 4.0; attribution also in
`CREDITS.md`. The immutable prepared source is
`art/varangian/gear/_source/prepared/varangian_armour.blend`.

`build_chest.py` keeps connected components 0 and 1 of
`Varangian_Armour_Torso`, trims the long lower flaps at waist height z=0.975,
and retains the original UVs and steel PBR maps. Limbs, shoulder pieces,
collar, belts and separate straps are omitted. There is no gold recolor and
no geometry from the rejected procedural icon. See `chest_receipt.json` for
source hash, exact selection and packed image inventory. The local candidate
scene is `local_blends/medium_chest_r1.blend`.

Reviewed in Cycles from front, back and three-quarter views; rendered at
512px and inspected at 100px and 50px. The cut produces an open chest shell;
its carry orientation, grip and edge cleanup are still an art task. This is
not a wearable character rig or a tested carry prop.

## Extracted files

`_native/manifest.json` retains source path ID, exact Unity rect, pivot,
pixels-per-unit, alpha bounds and PNG hash for every frame. Native pivots
must be retained even where they lie outside the image.

| Family | Slots | Files | Meaning |
| --- | --- | ---: | --- |
| `body_armourer` primary | 0–783 | 784 | Full native worker set |
| `body_armourer` alternate `x` | 0–383 | 384 | Walking and carry intermediate poses |
| `anim_armourer` | 0–15 | 16 | Worker and workbench animation |
| `carry_masks/*_m.png` | 128–255, primary and `x` | 256 | Corresponding native team/shader mask crops |

There are **1,184 native color PNGs**, plus **256 carry mask PNGs**. All 256
required finished-armor frames exist; mask dimensions match their color
frames. Native pixels and raw donor meshes stay in git-ignored local folders.
The mask atlas `body2Sprites_m` is also extracted for reference.

Walking families are 16 phases × 8 facings, each with an intermediate `x`:
empty/tool walk 0–127; finished armor 128–255; iron 256–383. Formula is
`slot = base + 8 * phase + facing`, with bases 0, 128 and 256.
Facing order is right-back, right, right-front, front, left-front, left,
left-back, back. The worker's carried finished good includes a large blue
heraldic shield; iron is the gray ingot/tray held in front.

The Armorer speed-table entry is 3 in the installed binary. Under default
40-update timing, no speed bonus and no extra path delay, four updates per
phase give a **1.6-second stride**, with `x` at the halfway point. GIFs use
50ms per image. This is a derived baseline, not a live timing measurement;
game speed and path modifiers can alter it. Sprite pivots are used for
alignment; the worker stays fixed in these inspection loops.

Workshop sprites have a building-relative origin. `workshop_survey.png`
centers their visible contents for viewing only. The initial coarse survey
cropped them outside its character-sized cells; it is not a useful workshop
preview. The source PNGs and metadata are intact.

## Author's storage visual choice and baseline GIFs

2026-10-02 follow-up: "we'll override the leather armor look in the armory."
The selected storage-art target is the native leather armor rack, rather than
designing a ninth visible rack. The author requested these original-art GIFs
before the replacement work. This records a visual target, not a decision to
merge Medium armor's economy with native leather.

`extract_armory.py` extracted 1,032 `tile_goods` and 184 `anim_goods` sprites
to `_native/armory`, with rects, pivots, alpha bounds and hashes. The leather
rack's visible series is `anim_goods 129` through `144`: 16 increasing stock
appearances in one view. The animation prefix does not mean these garments
move continuously. The GIF steps through those appearances for inspection;
stage labels are not claimed to equal the underlying stock quantities.

`preview_native_targets.py` creates three GIFs, all under 2 MB, using fixed
native-pivot alignment and full alpha bounds. The workbench cycles its 16
source poses at a clearly labeled 10 fps inspection speed; native dwell/order
and full production duration have not been mapped. The carry has all eight
directions and all 32 primary/intermediate poses per loop at the previously
derived 1.6-second baseline. The rack steps through all 16 appearances over
8.3 seconds. Source hashes, decoded durations and bounds were checked; four
timeline samples from workbench/rack and the carry direction sheet were
visually inspected. See `native_targets_receipt.json`.

No replacement pixels or installed assets are produced by these previews.
The workshop worker lifts and turns the breastplate in its final source
poses. The author's following decision leaves this workbench art unchanged.

## Sideways carry with shoulder pieces — R2

2026-10-02 author decision: keep the workbench cycle as-is. Its existing
chest-work/shield-carry inconsistency does not warrant redoing that animation.
First change the carried shield to the lamellar chest, add shoulder bits, and
render the garment on its side from all eight directions.

`build_carry_r2.py` adds the original donor's two shoulder caps to an exact
copy of the R1 chest, with original UVs and steel shaders. Three upright fit
views, eight sideways detail renders and eight native-size prop renders are
in `review/carry_r2/`. Chest mesh/UV and donor file hashes compare unchanged.
The new local blend is `local_blends/medium_chest_shoulders_r2.blend`.

`preview_carry_r2.py` makes the shoulder sheet, eight-view GIF and initial
all-eight-facing static carry fit under `_native/carry_r2/index.html`. Original
worker pixels and pivots are used with explicit hand/forearm foreground masks.
This is phase 0 only; full walking masks, prop motion and old shield shadow
replacement remain. No atlas or installed file changes. Author review pending.
The edit contract and actual check coverage are in `review/carry_r2/README.md`;
render inputs are in `carry_r2_receipt.json`.

## Reproduction

Use Blender 4.4 headlessly for `build_chest.py`. Use the established Python
3.12 environment for the remaining scripts:

1. `extract_armorer.py`: color PNGs and original metadata via UnityPy 1.25.3.
2. `extract_carry_masks.py`: same UnityPy crop/mesh path with the native mask.
3. `audit_native.py`: standard-library PE fingerprint and six hook signatures.
4. `prepare_review.py`: pivot-aligned GIFs, contact sheets and icon proofs.
5. `extract_armory.py`, then `preview_native_targets.py`: original workshop,
   shield-carry and leather rack GIFs for the latest author review.

`probe_chest.py` and `probe_mask.py` record source structure. The local
UnityPy dependency is in sibling `ranger-sprite-prototype/.deps`; under the
Codex sandbox that dependency requires approved read access. Extraction does
not need a running game, and none of these scripts writes installed assets.

## R3 follow-up — carried shine, depth and front arm

Author's R2 verdict: "Other than that, you're good!" General shoulder/sideways
look accepted, with three requested corrections: more shine while carried,
a little flattening, and direction 3 arm wrapping around rather than through
it. Preserve that accepted direction instead of reopening the outfit design.

R3 changes only the carry candidate: depth reduced to 70%, steel material
brightened with lower roughness, and the front projection seated 6px inward
with a complete native forearm/hand mask. Eight static views and a matched
front/side before-after are in `_native/carry_r3/index.html`. Isolated renders
and GIF: `review/carry_r3/`. R2 remains available. All 994 source mesh vertices
and UVs compare unchanged on fresh saved-scene replay; flattening is a carry
parent transform. R3 awaits visual review. Full walking and shield shadow
cleanup are still pending; no installed or workshop changes.

## Current approval and Armory rack R1 — 2026-10-02

Author: "Excellent! Now let's do the in-armory appearance on the rack."
**R3 carry static look is approved**, including shine, thinner depth and the
front arm fit. Full walking-frame work remains. Structured approval tracking
is in `approval_status.json`; earlier pending R3 entries are historical.

Rack R1 uses that approved armor upright on the existing native leather rack,
retaining the wooden frame and stone base. All 16 stock appearances are built:
eight near-side positions, then eight far-side positions. A clean base removes
the original single leather coat and repairs two obscured peg sections using
an exposed native peg. The lamellar retains its shoulder pieces, steel shader
and compact depth. Original geometry/UVs compare exactly on saved-scene replay.

Review: `_native/rack_r1/index.html`, `rack_fill_before_after.gif` and
`full_rack_before_after.png`. Recipes: `build_rack_r1.py`, `preview_rack_r1.py`.
The 16-frame 8.55-second GIF is a stepped stock-appearance preview, not a live
animation or verified mapping from those stages to resource quantities.
All 16 PNGs fit their common canvas and are distinct; source native hashes
remain unchanged. See `review/rack_r1/README.md` and `rack_r1_validation.json`.
Rack R1 awaits visual review. No atlas install, game launch or runtime changes.

## Rack R2 — clearer and longer

Author liked the rack generally, then requested clearer/sharpened armor and
its original skirt: "Just needs clarity and longer." Rack layout and shoulder
style are retained. R2 restores the uncut donor front/back panels and lower
lining, extending the original hem from z=0.975 to 0.66622 without stretching.

The blur came from setting the wrong Blender filter property: Cycles still
used `scene.cycles.filter_width=1.5`, despite the earlier `render.filter_size`
setting. The local rack candidate now explicitly uses Cycles width 0.45 and
128 samples, plus the existing alpha-preserving interior sharpening function.
Actual saved values and matched sampling comparisons were checked.

All 16 stock stages were rebuilt at the same positions on the same R1 repaired
native rack. Preview: `_native/rack_r2/index.html` and its before/after GIF.
Details: `review/rack_r2/README.md`. Fresh reload confirms 544 original upper
chest position/UV corners, both shoulder meshes and steel settings preserved.
The full visible garment has 1,432 vertices / 2,568 faces. R2 review pending;
carry R3 and installed game files remain unchanged.

## Current rack review: approved garment, far end still pending

The author accepted the R2 garment look, then explicitly withheld approval
of the other end of the rack sequence. Rack R3 corrects only the far row:
stock stages 9-16. First-eight R2 appearances are pixel-identical, and the
approved armor bitmap/model/material remain unchanged. The far garments
are lowered onto the native peg height; model-derived visibility masks
correct the peg overlap without adding new visible wood.

Review: `_native/rack_r3/index.html`, `rack_fill_before_after.gif`, and
`far_row_attachment_inspection.png`. All 16 stages checked; source assets
preserved. Details and actual coverage: `review/rack_r3/README.md` and
`rack_r3_validation.json`. Far-end approval remains pending. No installation.

## Rack R4 supersedes rejected R3 mounting

The author rejected R3: the posts appeared above the garments rather than
through them. R4 restores original R2 far-row height and corrects the post
mask to cover the full native wood width. Armor now occludes the inner post
section, with entry/exit at the arm openings. The accepted first eight stock
stages and garment appearance remain unchanged. All 16 stages were checked.
Review: `_native/rack_r4/index.html` and `post_through_armor_closeup.png`.
See `review/rack_r4/README.md` for actual check coverage. Far-end approval
remains pending; no game installation or other asset changes.

## Rack accepted; GUI R1 is the current review

The author accepted R4 and moved to GUI: "Great, that's all the art assets,
for in-game. Let's do the GUI next." The rack appearance review is complete.
GUI R1 uses the same approved armor for 100px normal/hover icons at the native
50px display size, Heavy/Medium production buttons and a ninth Armory stock
icon between Leather and Heavy. Review: `_native/gui_r1/index.html` and
`gui_first_look.png`. Browser interaction checks and the source contract are
recorded in `review/gui_r1/README.md`. GUI approval is pending. No install.

## Current GUI review: R2 torso and complete shoulders

The author liked the GUI direction and requested torso and shoulders only,
without cropping. R2 uses the existing approved chest-only piece and complete
shoulders. Both camera views retain 10% padding; full-canvas downsampling keeps
all garment pixels inside the normal/hover icons at 100px and 50px. GUI layout
is unchanged. Review: `_native/gui_r2/index.html`, `review/gui_r2/icon_views.png`
and `quarter_raw.png`. Checks and provenance: `review/gui_r2/README.md`.
R2 icon approval is pending. Rack R4 stays approved; no installation.

## Current GUI review: R3 matched shoulders

The author identified the loose image-right shoulder edge and requested symmetry.
R3 mirrors the tidier shoulder in the GUI model, preserving chest/materials and
the no-cropping constraint. The torso stays unchanged; both shoulders now share
the same shape. Front/quarter/side/back, matched before/after and native-size
states were inspected. Review: `review/gui_r3/before_after.png`, `turnaround.png`
and `_native/gui_r3/index.html`. R3 is approved by "Excellent, use that".
The selected icons are copied without rerendering into `gui/`, with source and
output hashes in `gui/manifest.json`. No installation has occurred.
