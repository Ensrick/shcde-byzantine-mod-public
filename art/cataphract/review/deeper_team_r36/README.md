# R36 — deeper Cataphract team colors

Author accepts R35 shield carry: "Good I think that works." New correction: "all the team color elements are too light ... They need to be deeper." R36 colors accepted: "Ok, good, lets see the designs on the new teardrop shield shape for cavalry." Design previews continue in R37.

Candidate: `_work/cataphract_deeper_team_r36.blend`

SHA-256: `df77f6b93bf516e29be479645c1c5e445f789d6d09f181d2e9f9e2c9cc2f54b4`

Source is the accepted R35 static carry scene, recorded with its hash in `receipt.json`. All geometry, rig pose, fist shape, equipment placement, UVs, weights and normals are preserved. This approval does not certify all animations or game behavior.

## Material change

Nine assigned team materials receive a 0.56 linear color multiplier: quilted rider padding, cloak, plume, horse bridle, saddle blanket and four team materials on the shield board. Multiply the existing textured color branch; do not replace albedo textures, normal maps, roughness or metallic controls. For shield materials, reduce the existing `tint` carrier instead of changing fixed artwork. The Chi Rho paint and all other non-team materials remain exact. Team eligibility flags and existing texture-node references are preserved.

The source shield has four board material slots; this count does not mean four different shields. Hidden library assets are untouched. Apply the same approved depth policy to other shield/loadout assemblies later, after their tint setup, rather than replacing their patterns or importing an older rider.

This darkens the underlying 3D team surface and retains its hue and texture detail. It does not manually paint sprite masks. No image generation or raster recoloring is used.

## Review and validation

- `comparison.png`: identical scene/frame/camera/lights, source red and deeper red.
- `red_blue.png`: deeper red and blue teams; tint changes for blue are review-only.
- `detail_back.png`: closer rider/shield and back view showing cloak and tack.
- `native_comparison.png`: actual 30-degree Cycles proofs at 57.37 px/m, 1x and nearest-neighbor 4x. These are static color proofs, not an exported game atlas.

`verified.json` independently reloads source and candidate: nine and only nine materials changed; all mesh/normal/UV/weight hashes, rig poses and object states are exact, along with texture-node references, team flags and non-color BSDF controls. This checks preservation, not full action contacts or actual game appearance. Team-depth author review is accepted; deployment remains pending.

## Reproduce and later export

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/deeper_team_r36/probe.py -Tag cat_team_r36_probe
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/deeper_team_r36/build.py -Tag cat_team_r36
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/deeper_team_r36/verify.py -Tag cat_team_r36_verify
python art/cataphract/candidates/deeper_team_r36/compose.py
```

Blender 4.4 headless; Pillow for sheet assembly. Do not launch the game or control the desktop.

The saved scene is a red-team review, as its R35 source was. For a neutral atlas pass, remove the review palette using the existing tint helpers and retain the 0.56 depth multiplier. Linked `R36_Team_Depth` nodes retain it for padding, bridle and blanket. Cloak's constant color must be set at the gain node's input, not the now-linked BSDF default. Plume diffuse and shield `tint.inputs[7]` are direct controls: apply the depth factor after any helper that overwrites those controls. Never bake the red/blue review palette into the neutral atlas. Verify neutral color plus native eligibility output before sprites. Existing sprite rendering/runtime recipes have not been updated or deployed in this review round.

## Process lesson

Separate team eligibility, underlying surface brightness and preview palette. A deeper color correction belongs in the model shader, while mask regions and fixed shield artwork stay intact. Compare identical cameras/lights and both team palettes, then check at sprite size.
