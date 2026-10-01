# Hoplite upright star / team field - 2026-10-01

Author supplies `Screenshot 2026-10-01 174839.png` and requests a team-colored
version of its tilted shield. `prepare.py` recreates the visible eight-pointed
dark star, faceted arm tones, gold scallops and outer gold stripe as an upright
symmetric vector pattern in the shield's original physical X/Z frame. The
reference's perspective/tilt is not baked into the design. This is an inferred
reconstruction from a small screenshot, not exact recovery of hidden detail.
The original screenshot is unchanged, not packed; path/SHA256 in edit contract.
User-provided visual reference; original publisher/license not established here.

Color interpretation: dark star and gold stay fixed. The main field and the
reference's contrasting border band both follow team color; band is darker.
The field-tone image multiplies the original texture in linear space by 0.47
in the border annulus. It does not alter mask R. The overlay's alpha alone
excludes star/gold from tint, keeping field/band team-eligible. Shading therefore
survives both red and blue tint. Shade image packed as Non-Color and verified.
Existing iron boss remains over the center; original leather rim/back retained.

Only slot 0 of `Byzantine_Left_Forearm_Shield` changes (384 faces / 432 vertices).
Source is the approved plain model `3b2dada`, SHA256
f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132.
Scene/manifest: `scalloped_star/`. All five preceding shield scenes stay frozen;
this adds one variant. Source paint selection proof reused with exact hash.
Fresh saved-scene audit: shield geometry/UVs/weights/modifiers/mounts/other slots,
other objects/material graphs, rig/finger channels and run/walk/rest hashes exact.
Replaced unused paint graph excluded; immutable source retains it. No geometry
or motion change, so no new collision test needed. PNG artwork/shade bytes exact.

Original UV relation X=1.23u-.3075 / Z=1.107v-.5535 is preserved. SVG/1024px RGBA
overlay come from the same metre-based vectors, supersampled 4x. Gold scallop
profile inferred symmetrically around the existing oval board, not a board edit.
The separate linear field shade is also computed in this physical frame.

Review uses private actual Cycles atlas helpers, rest phase22, existing sleeve/
helmet flags and lighting. Neutralization restores the shaded team field before
fixed-color overlay; mask hook preserves shield G and spear B. This local hook
must be promoted/used for future production rendering. Shared renderers, final
atlases, runtime, installation and game launch untouched.

Proofs: matched plain/red/blue, close detail, full-body front/quarter/side/back,
all eight native facings and shield 1x/4x enlargement. Statistics in pixel_check
cover nonteam paint/boss/rim together and field/band, excluding antialias edges;
not an isolated star-only test. Visual findings in review inspection.json.
New appearance awaits author verdict; previous geometry/motion approvals retained.

Reproduce with bundled Python `prepare.py`, Blender 4.4 headless `build.py` then
`audit.py`, `render.ps1 -Mode detail/turn/native`, bundled Python `package.py`.
Two threads, Hidden/BelowNormal. Receipt hashes scenes, artwork, shade, helpers,
actions, frames and output proofs. Same-source immutable plain frame reused.
