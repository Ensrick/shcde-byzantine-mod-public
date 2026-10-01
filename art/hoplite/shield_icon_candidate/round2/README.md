# Hoplite downloaded gold Chi-Rho - round 2, 2026-10-01

Author supplies `Downloads/Red_Chi_Rho_sign.png`, asks not to stretch it, then
specifies a gold sign with the rest of the shield maintaining team color.
The original 2000x2000 PNG is packed byte-for-byte in `hoplite_chi_rho.blend`:
SHA256 `63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1`.
User-provided source; original publisher/license not established in this round.

Plain approved source is `../../buckle_metal_candidate/hoplite_buckle_metal.blend`
(commit `3b2dada`, SHA256 in manifest). Only material slot 0 on
`Byzantine_Left_Forearm_Shield` changes: 384 paint faces, 432 vertices. The
unchanged source's nonempty selection proof is reused with its hash in the receipt.
The new shader keys the original red background using linear green thresholds
0.025 to 0.055, preserving source gold colors and the existing team field texture.
The 0.7x0.7 m source canvas provides 2857.142857 source pixels per metre on both
physical shield axes. The original UV affine map is compensated, retaining the
sign's proportions rather than expanding it to the oval shield. No source raster
was redrawn or altered. The iron boss remains over the intersection.

Fresh source/candidate scene audit: shield geometry, UVs, weights, modifiers,
mounts, other shield slots, all other objects, rig and finger channels exact.
Protected material graphs exact; replaced paint graph is excluded, and its
unreferenced original is omitted by Blender saving. The immutable source retains
it. Run/walk/rest source action hashes exact. No geometry or animation changes,
so no new collision test is needed. Uniform scale relative error is 5.28e-8.

Local `render_clip.py` runs the actual Cycles atlas path, preserves sleeve/helmet
lighting and neutralizes only the team field. The same image key excludes gold
from mask R, gated by the shield object property; shield G and spear B retained.
Eventual production rendering must use/promote this local mask hook. Shared
renderers, production sprites, runtime and installation have not changed.

Review: matched plain/red/blue close view, full figure front/quarter/side/back,
eight native facings and native shield with 4x nearest enlargement. All media
inspected; native emblem readable on front-facing shields. 53,879 interior
nonteam shield pixels differ by at most 1 RGB level across red/blue; 145,527
team field pixels change with mean maximum-channel delta 140.29. Nonteam pixels
include boss/rim as well as gold, so this is not an emblem-only numerical test.
Visual inspection separately checks the glyph and its mask. Appearance awaits
author review; previous model/motion approvals remain in force.

Reproduce with Blender 4.4 headless, two threads, Hidden/BelowNormal: open the
manifest's plain source with `--python build.py`, then fresh `audit.py`; run
`render.ps1 -Mode before`, `detail`, `turn`, `native`; run `package.py` with
bundled Python/Pillow. Paths should be repo-relative as in `render.ps1`.
Receipt records base/config/action/helper/frame/output hashes. Earlier ivory
round 1 remains immutable history; parent `patterns.json` now selects round 2.

Author approval: "Good work, this will do", 2026-10-01, source/review `a67a16e`.
Gold Chi-Rho appearance accepted; later flower/crescent variants are separate.
