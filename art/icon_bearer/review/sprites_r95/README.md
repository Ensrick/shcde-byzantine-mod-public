# Icon Bearer sprite export R95 (ISSUES.md I-04)

One frozen sprite export of every Icon Bearer action approved in 3D on the current outfit
([checklist](../../ANIMATION_CHECKLIST.md)). Status: **superseded by the R96 team-colour rebuild, which is INSTALLED 2026-10-07 01:47 (art only,
game closed; backup runtime/units/backups/20261007-014726-unit-art). Author in-game check pending.**

- Renderer: `runtime/preview/tools/render_identity_sprites.py` with the unit module
  `runtime/preview/tools/unit_icon_bearer_final.py` (the shared Hoplite sprite camera, scale, pivot and lights;
  Cycles GPU at the config's 64 samples). Each approved scene is opened read only and checked against its approved
  SHA-256; the scenes stay on D: and are reached through the junction `art/icon_bearer/final_scenes`
  (local `.git/info/exclude` entry).
- Facings: every rendered mesh is frozen per sample (evaluated mesh, materials, world matrix) under the turntable,
  because the native cloth caches, the cape's frozen cache keys, the death items and the mantle fastenings are world
  space and would not turn with it.
- Team colour: the builders' team materials (cape wool, skirt, banner field, sleeves, plume, padded team cloth) in
  their neutral state for the beauty, red in the mask pass; packed at team-mask strength 0.94 (team_cloth_r35
  contract) with the new `build_identity.ps1 -TeamMaskStrength`. The eagle print's copies keep only the faces that
  show the eagle; otherwise the mask pass covered the banner's team field (first build, caught in the palette board).
- Slots on `body_bedouin_healer` (1600 frames, coverage complete): walk R86 (0-127 + x), heal state 7 filled with the
  R89 idle (384-639, no blessing art by the author's decision), idle R89 (640-895), arrow death R90d (896-1087),
  melee death R91 (1088-1279), disease death = R91 without blood (1280-1471, state 113), run R88 (1472-1599 + x).
- Not in this atlas: the thrust R94 and cut R85W have no healer slots (I-05).

Previews (offline, the game's TeamColour multiply, not an in-game capture): `icon_bearer_sprites_r95.gif` (each
animation in two facings, red, 2x pixels) and `icon_bearer_palettes_r95.png` (all eight player colours).
Build: `art/icon_bearer/review/tools/preview_sprites_r95.py`.

R96 (2026-10-07): the author found the team colours far too bright ("The Black has to be BLACK"); team cloth
darkened x0.374 and packed at mask 1.0 ([team_colours_r96](../team_colours_r96/README.md)), approved on the 3D and
sprite boards ("Yeah, I think that's good. Get him all set in-game."), then installed with install_unit_art.ps1.
