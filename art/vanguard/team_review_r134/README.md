# R134: slightly darker Vanguard team regions

Author: "A bit bright, reduce the brightness a bit."
Candidate source-material adjustment; author review pending, no export/install.
R133 before images and source remain unchanged.

`materials.py` copies the existing team materials and applies a 0.80 **linear**
base-color gain to their actual team regions. This is roughly a 10% displayed
brightness reduction before lighting, not a 20% output-pixel darkening. The
cloth and shield's colored leather are affected. Fixed painted symbols/borders
are excluded by the existing 3D paint-region node. The original team-mask
strengths, saturation relationships, grain, UVs, roughness, metallic and normal
maps remain. No manual sprite mask or image painting is used.

The renderer reuses exact R133 source, R131 sheath clearance, R132 flower paint,
Cycles lighting, cameras and samples. It changes only copied 3D material base
color. Original materials, body geometry, rigs and source bytes are checked;
mask slots round-trip with original polygon indices. The neutral render and
actual 3D mask pass feed the same native RGB tint formula and four extracted
palette colors used in R133. The main sheet pairs retained baseline and new
Blender-derived previews; the other sheet includes sprite-camera 1x/2x pixels.

This is a saved-rest brightness review, not full-action mask/variant export or
proof of the currently installed game. Adoption into the final export remains
pending author appearance review. Other appearance recipes are not overwritten.

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/team_review_r134/render.py -- --out C:/CodexArtReviews/vanguard-r134
python art/vanguard/team_review_r134/compose.py C:/CodexArtReviews/vanguard-r134
```
