# R133: current Vanguard team-color brightness review

Author approves R132 flower/moon borders: "Great, that should do it."
The new request is to preview current team colors because they may be too bright.
This round changes no brightness, saturation, neutral textures or mask strengths.
The output is a source preview, not an installed atlas or live acceptance.

The renderer loads the hash-pinned R129 javelin rest, applies the R131 sheath
clearance and R132 flower border, then renders actual neutral color and 3D mask
passes. The frozen source already has R127 material setup: do not install that
adapter again, which would duplicate its tint nodes. Geometry, rigs, original
source bytes and polygon material indices are checked; mask slots round-trip.
The shield is boss-free and original grain/normal/roughness remain.

The close view uses Cycles, Standard/None and the sprite lighting hoplite-b.
The native view uses the actual fixed 30-degree sprite camera at 57.37 px/m;
the displayed small images are original pixels and exactly 2x nearest neighbors.
Mask output uses Raw/None. No hand-painted mask or sprite edits exist.

`compose.py` applies the game's output RGB formula to these two rendered inputs:
`mainRGB * ((1-maskR) + maskR * paletteRGB)`.
The extracted red, blue, yellow and green values come from the existing Archer
comparison in `art/hoplite/sprites/candidates/archer_colour/make_comparison.py`.
This differs from earlier approximate material tint renders; it predicts the
native color multiplication rather than coloring the shader before lighting.
It still is not proof of the currently installed atlas or all-action palettes.

The inspected sheet shows brighter sleeves than shield paint, particularly
yellow and green. The author chooses whether to change them. Current source
brightness is preserved and all game files remain unchanged.

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/team_review_r133/render.py -- --out C:/CodexArtReviews/vanguard-r133
python art/vanguard/team_review_r133/compose.py C:/CodexArtReviews/vanguard-r133
```

Four Blender outputs, source hash, material mask strengths, four palette entries,
brightness metrics and review-sheet hash are recorded in `receipt.json`.
