# Cataphract shield appearance set

**Current corrected-rider review (2026-10-04):** use `CURRENT_REVIEW.json` and `current_review_catalog.json`. Nine teardrop appearances are accepted (including white flower/border and crescent/star; blank and scalloped teardrop star excluded). R40 adds the seven Sentinel small round styles to the R36 rider, with R28 white floral/diamond ink and deeper team fields. Do not import the older R26/R28 riders. See `../review/current_round_r40/README.md` for reproduction and mask requirements. This recent-review catalog covers these two shape families; the original long-kite libraries below remain preserved. No production/runtime changes or installation have occurred.

The author requested these designs as **new Cataphract variants** on 2026-10-03:

| Design key | Fixed paint | Team-coloured background | Boss |
| --- | --- | --- | --- |
| `chevrons_white` | Broad white chevrons | Yes | Retained |
| `chevrons_gold` | Broad golden-yellow chevrons | Yes | Retained |
| `diagonal_white` | Broad straight diagonal stripes | Yes | Retained |
| `diagonal_gold` | Broad golden-yellow straight stripes | Yes | Retained |
| `chi_rho_gold` | Existing Hoplite Chi-Rho | Yes | Removed |
| `cross_bs_gold` | Existing Hoplite four-B cross | Yes | Removed |
| `four_discs_gold` | Existing Hoplite four-disc cross | Yes | Removed |

Two geometry sets are prepared: the existing long kite and the new rounded,
almond-like kite from `Downloads/kite-shield.zip`. The latter is the already
verified mypPi model prepared for Vanguard, fitted uniformly to the Cataphract's
existing 1.0046 m local shield height (1.30 m carried size). Its native padded
strap attachment stays at the old arm-pad anchor. Shape is a separate proposed
appearance choice; it does not change troop stats, weapon or armour tier.

The author also requested the **Sentinel small round shield and all seven of
its approved art styles**, 2026-10-03. `sentinel_round_sources.json` freezes the
exact approved source scenes and hashes from the Sentinel R15 registry:
Chi-Rho, flower/border, crescent/star, four-B cross, four-disc cross, scalloped
star and diamond ring. Run `register_sentinel_round.py` with bundled Python to
verify/refresh that inventory. Preserve those appearances, team assignments,
grain and small round shape; Sentinel sources remain read-only. These seven
sources are queued for Cataphract mounting/action review, **not yet isolated
Cataphract libraries**. The fourteen prepared kite libraries stay unchanged.

`catalog.json` records fourteen isolated gear libraries, exact source scene hashes,
checks and review/export/install status. `_work/` contains the generated libraries
and stays ignored: downloaded 3D model geometry does not enter Git. Each library
contains an attachment anchor, board, paint, materials and packed maps. No horse,
rider or skeleton is embedded. `load.py` attaches one library to an existing
rigid shield carrier and applies the existing team tint convention. Masking and
paint are authored in 3D; no sprite pixels are manually painted.

## Rebuild and verify

From the repository root, use headless Blender via
`art/varangian/gear/run_blender.ps1`, one process at a time:

1. Build/verify R18 (`candidates/shield_broad_r18`), R19
   (`shield_emblems_r19`), R20 (`shield_no_boss_r20`) and R21
   (`shield_almond_r21`) in that order if their ignored scenes are missing.
   Then build R22 (`candidates/shield_cross_center_r22/build.py`) for the two
   four-B crosses. The other ten designs retain their original sources.
   Build R23 (`shield_cross_border_r23`) to extend their cross arms to the face
   borders, then R24 (`shield_four_discs_r24`) to add the missing disc design.
2. Run `art/cataphract/shields/package.py`, tag `cat_shield_package`.
3. Run `art/cataphract/shields/verify_package.py`, tag `cat_shield_package_verify`.
4. Run `art/cataphract/shields/verify_mask.py`, tag `cat_shield_mask_verify`.

For a bounded cross-only update, run R22 `finalize.py` after `build.py` and
`render.py`; it reloads the saved scenes, updates only the two cross libraries
and verifies all twelve libraries. `package.py -- --keys
long_kite/cross_bs_gold almond_kite/cross_bs_gold` is the underlying incremental
export. Unselected catalog entries and library bytes must remain identical.

R22 raises both cross intersections by 0.115 m and moves the original Hoplite
four-B glyphs into equal +/-0.108 m offsets in X and Z: square corners instead
of a tall tapered layout. Paint remains fixed gold and the board remains team
coloured. R23 supersedes the shortened ends with border-to-border cross arms;
existing grain,
boss masks, shader repair, fittings and mounted pose remain unchanged. See
`../review/shield_cross_center_r22/cross_before_after_r22.jpg` for matched
views. The raised centre and Bs were accepted; R23's border extensions await
visual review. R24 adds the Hoplite four-disc alternative with unchanged
58.8 mm radius discs and 84 mm cross width, positioned in a square around that
same raised centre. See `../review/shield_four_discs_r24/cross_bs_and_discs_r24.jpg`.
R25 supersedes R24's oversized discs/cross: disc diameter reduces 40% and the
cross narrows from 84 to 50 mm, retaining its reach to the face borders. The
author explicitly approves the B design, which remains unchanged. Build R25
(`shield_four_discs_r25`) and run its `finalize.py` to update only the two disc
libraries. All fourteen isolated libraries are checked; both B asset bytes
and the other twelve libraries remain unchanged. B approval is metadata only.
See `../review/shield_four_discs_r25/discs_before_after_r25.jpg`.

The loader checks hashes and refuses a library with actor dependencies. A
production render must freeze the chosen library, catalog and loader as inputs.
Use `tint_variant(objects, None)` for neutral beauty/team-mask passes. Paint
materials are non-team; only the board's team materials get palette colour.

For an isolated identity-renderer job, use `shields/team_mask.py:TeamMask` in
place of the stock mask class. The stock class replaces the entire Chi-Rho
shader with opaque black, losing its transparent red-key background and masking
the whole shield. The adapter preserves that transparent branch and substitutes
black emission only for the painted opaque BSDF. Other materials get the normal
flat red/black masks. It is opt-in; importing it does not patch shared recipes.
Include it in frozen inputs and verify actual masks before native packing.

Verified isolated mask proof: the stock Chi-Rho pass left only 3/0 team-red
pixels on the long/almond faces; the adapter preserves 4,634/3,871 pixels while
keeping the opaque glyph non-team. Opaque-chevron RGBA difference was exactly
zero. These are 128x192 equipment-mask proofs, not complete in-game sprites.

Packaging lesson: assign copied materials to both the mesh DATA slots and the
dormant OBJECT overrides before switching to DATA. Switching links alone left
an old material pointer whose coordinate node dragged the original actor into
the gear library. Native mask discovery also reads mesh DATA materials. The
successful package check requires exactly three gear objects, checks both slot
views, and tests repeated append when Blender suffixes names. Copy requested
library names into an immutable tuple: Blender replaces the destination list
entries with datablocks when loading finishes.

## Remaining game integration

This is prepared 3D equipment, **not installed sprite variants**.

- **C-SH-01:** R20 boss removal, R21 shield shape/fitting, R23 complete B design
  and R25 smaller four-disc design accepted. R24 sizing superseded. Fit the
  requested Sentinel round shield/all seven patterns on Cataphract next;
  Sentinel pattern approval does not establish mounted action clearance.
- **C-SH-02:** carry these assets into the final approved Cataphract assembly;
  review each complete action. Recompute shield collision outline, drop geometry
  and cloak-cache fingerprint for the almond board. An unchanged hand/rig hash
  or eight rigid facings does not establish movement/death clearance.
- **C-SH-03:** render all approved shield choices through the native atlas path,
  including both mace/lance families, four coats and steel/gold lamellar. Keep
  white/gold **paint** independent of steel/gold **armour**.
- **C-SH-04:** add a separate saved shield selection axis to the exact-tagged
  Cataphract runtime route. First pick random, consume the remaining pool once,
  then reshuffle. Preserve horse/weapon/lamellar cycles and old save compatibility.
  Current `CataphractVariantState` and `UnitSprites.ArtFor` have no shield axis.
- **C-SH-05:** install with the game closed and record backup/receipt. User QA:
  variant persistence across save/load, team colour, all facings and actions,
  plus stock Knight and other mod units unchanged. No live acceptance yet.

`ART_PROCESS.md` requires reviewed 3D actions before the final sprite export.
The present static shield previews are the equipment review step, not FINAL.

## Credits and changes

- **Existing long kite:** “Medieval mace, shield and helmet.” by **sheffrator**,
  [Sketchfab](https://sketchfab.com/3d-models/medieval-mace-shield-and-helmet-c7edeed324fa46c6b9997bbec36e2b03),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source credited in
  repository `CREDITS.md`. New changes: fitted Cataphract paint choices, preserved
  worn surface, masked emblem bosses and locally repaired their baked shadows.
- **Rounded kite:** “Kite Shield / Каплевидный Щит” by **mypPi**,
  [Sketchfab](https://sketchfab.com/3d-models/kite-shield-bbf1b93fed3549c99ec673cf07578f77),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Verified registry
  `tools/release/third_party_models.json:kite_shield` and `CREDITS.md` retain the
  original credit. New Cataphract changes: uniform fitting, team leather,
  reprojected paint, donor corner-normal interpolation and emblem boss removal.
- **Motifs:** exact existing Hoplite artwork, with original provenance inherited
  from R19. The downloaded Chi-Rho image's publication licence remains unresolved;
  these local review libraries do not establish release clearance for it.
