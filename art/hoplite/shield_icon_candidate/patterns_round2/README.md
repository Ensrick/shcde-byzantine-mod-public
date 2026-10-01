# Hoplite tetragrammatic and four-disc crosses - 2026-10-01

Author accepts the preceding flower/border and crescent/star with "excellent"
(`e173da6`), then requests the tetragrammatic cross in `images4.jpg` and the cross
with four disks on the Icon Bearer's standard. Gold Chi-Rho, flower/border and
crescent/star stay frozen and approved. These two new appearances await review.

Tetragrammatic source: unmodified user Downloads/images4.jpg (447x447); exact
hash in `edit_contract.json`. Its cross and four outward-facing B-shaped marks
are traced into editable polygon rows using the gold-color criterion from the
Icon Bearer R38 workflow, sampled at individual source pixels for the curves.
Each run is at most 8 pixels long. Red circular field/white background omitted.
Scale is 0.46/244 metres per source pixel, identical on physical X and Z.
The original publisher/license is not established here; JPEG serves as reference
data only and is neither modified nor packed into the model. No historical
authenticity claim is made in this material round.

Four-disc source: the exact existing `_emblem` function in `art/icon_bearer/ib_common.py`,
isolated via AST to avoid importing or modifying the other unit. Its gold cross
is 150 units wide with 420-unit reach, and four 28-gon discs have radius 105 at
(+/-245,+/-245). The existing `art/shared_gear/shield_icons/four_discs_cross.svg`
is the shared source design; function, module and SVG hashes are recorded.
The 0.56 m virtual banner field gives an approximately 0.448 m-wide uniform motif.
Current banner appearance was inspected in the R37 front render; source read-only.

Both use gold paint #e2b32c over the original team-colored field and boss. The
same original UV relation, X=1.23u-.3075 / Z=1.107v-.5535, maps physical vector
coordinates without stretching. `prepare.py` exports SVG and 1024px RGBA artwork
from the same polygons, using 4x supersampling. No new borders are introduced.

Plain source is the approved `3b2dada` model, SHA256
f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132.
Only `Byzantine_Left_Forearm_Shield` material slot 0 changes: 384 paint faces,
432 vertices. Saved scenes/manifest in `tetragrammatic_cross/` and
`four_discs_cross/`. Fresh reopened checks preserve shield geometry/UVs/weights/
modifiers/mounts and other slots, other objects/material graphs, rig/fingers and
run/walk/rest hashes. Replaced original unused paint shader is omitted on save;
the immutable source retains it. Packed paint-image bytes exact. No geometry or
motion edit, so no new collision test is needed. Existing model/motion approvals
remain in force.

Private Cycles atlas wrapper uses current lighting and sleeve/helmet flags, rest
phase 22, and excludes gold from team mask R using exact artwork alpha. Shield G
and spear B retained. This mask hook must be promoted/used in later production
rendering. No shared renderer, atlas, runtime, installation or game launch edits.

Review includes same-pose plain/approved Chi-Rho/cross comparison, red/blue close
and full-body views, four angles, all eight native facings and native shield
1x/4x proof. Pixel statistics in `pixel_check.json` cover interior nonteam shield
(paint/boss/rim together), not isolated lettering; actual glyphs/masks inspected
visually and recorded in review `inspection.json`. Small B forms are bounded by
the supplied low-resolution reference and normal native sprite sampling.

Reproduce: bundled Python `prepare.py`; Blender 4.4 headless `build.py`, `audit.py`;
`render.ps1 -Pattern tetragrammatic_cross/four_discs_cross -Mode detail/turn/native`;
bundled Python `package.py`. Blender Hidden/BelowNormal, two threads. Build supports
`-- --pattern tetragrammatic_cross` for a local refinement while preserving the
other scene. Recipe/source-action/render/frame/output hashes recorded in receipt.
The accepted same-source plain/Chi-Rho comparison images are reused with hashes.
