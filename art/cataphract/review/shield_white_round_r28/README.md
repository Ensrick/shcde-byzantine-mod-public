# Cataphract white floral and diamond motifs — R28

Author: "for the diamond and floral shield variants, we should do white on team
color." This is a Cataphract-only palette change to the mounted R26 round shields.
Sentinel sources, other shield styles, rider/horse geometry and pose remain untouched.

The copied pattern material's `Fixed_pattern_over_team_field` keeps its original
alpha factor and team-field input. Only the fixed RGB ink input changes: original
texture color → luminance → gain, clamped to 0–1. Floral gain is 1.65 and diamond
gain is 1.45, compensating for their different original gold palettes. The gold motifs become neutral
white, while the floral motif's dark contour lines remain dark. Original packed
textures, UVs, pattern layout, roughness and normal maps are unchanged.

The original `Pattern_team_eligibility` and `Sprite_Team_Mask_*` graphs retain
their exact links and alpha source, so the white art stays outside the team field.
This verifies the shader graph, not the native sprite mask/export implementation.

`manifest.json` freezes the two candidate scenes and R26 sources.
`saved_checks.json` records original mesh/UV, pose/rig, object state, other-material
and mask-graph preservation. `media_receipt.json` binds red mounted/detail and
blue shield-only proof images to their exact scenes. Review sheets only compose
real headless Blender renders; no post-painted unit or shield pixels.

## Reproduce

From repository root, Blender 4.4 with two CPU threads at BelowNormal:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_white_round_r28/build.py -Tag cat_white_r28_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_white_round_r28/render.py -Tag cat_white_r28_render
python art/cataphract/candidates/shield_white_round_r28/compose.py
python art/cataphract/candidates/shield_white_round_r28/finalize.py
```

Lighting/camera use the same production `hoplite-b` and Standard renderer settings
as R26. Candidate white ink awaits author visual review. No source Sentinel update,
atlas export, game launch or installation. Complete-action fitting, native team
mask export and runtime shield selection remain separate work.
