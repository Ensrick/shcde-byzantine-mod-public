# Original Warrior texture intake, R4

Author downloaded `Textures(1).rar` on 2026-09-30. It contains the correct
Warrior and Weapon atlases at 512, 1K, 2K and 4K. The older lowercase
`textures.rar` currently in Downloads contains a different set of shield maps;
filenames alone do not establish that an archive contains the right textures.
Earlier claims that source maps were never downloaded described the prepared
outfit's flat placeholders, not a verified history of all author downloads.

Original Warrior archive: 293,954,171 bytes, SHA-256
`5dd60a208332abb131c9863926c8a8debdb8dc0c5d6e3bd66f0c81fdc34a763a`.
Source/author/license are unchanged from `border_rider_warrior/NOTES.md`.
Keep original maps under the ignored third-party `_source` directory; do not
commit or redistribute raw textures, models or a blend containing them.

## Repeatable preparation

1. List the downloaded archive to verify `Textures/Warrior/4K/` is present.
2. Extract it into `art/border_rider_warrior/_source/textures/` using native
   `tar -xf <archive> -C <folder>` or a compatible archive program.
3. Run `textured_hold_r4.py` using the uniform-scale base through the existing
   hidden `art/varangian/gear/run_blender.ps1` runner.
4. Run `compose_textured_hold.py` using Python with Pillow for labeled sheets.

`warrior_textures_r4.py` is an opt-in render-process hook. It never rewrites the
prepared outfit, shared model, rig, production shader or installed atlas.
The prepared Warrior retained its original `UVMap`, so the missing MTL is not
required for this single-atlas setup. File presence, UV loop count, map hashes,
dimensions and color spaces are reported in the review manifest.

- `WarriorbaseColor.png`: sRGB albedo.
- `WarriorNORMAL.png`: Non-Color tangent-space normal, Blender/OpenGL convention.
- `WarriorbaseRMAO.png`: Non-Color packed R=roughness, G=metallic, B=AO.
  This interpretation agrees with the metal-versus-cloth regions in the packed
  map. No separate original author shader was provided to confirm normal Y
  orientation independently. Review shading before shipping.

All 16 outfit material roles use the original atlas and UVs. Source red cloth
on the existing team-tunic material is recolored in the 3D shader: R > 3G and
R > 4B selects red dye, and its R channel preserves fold modulation. Original
gold patterns and hems remain original color. Red/blue proof views confirm that
both tints change the cloth without changing the gold trim. The separate beard
material retains the requested black tint while gaining source texture detail.
The visible hands remain the original shared-rig hands; they do not use the
Warrior's omitted open-hand UVs.

**Future atlas dependency:** the legacy material-only mask would color the
gold trim too. Export must evaluate the same per-UV cloth mask in the 3D ID pass;
that production mask integration is still pending. Do not paint sprite masks
manually or call this review export-ready.

## Review coverage

R3 restored procedural mounted hold, idle phase 1 only, on the shared Kenchoo
horse. Shield hidden for this diagnostic; no arm fitting in this round.
Four whole-unit Cycles views and matched before/after, back and red/blue closeups.
The geometry/UV/pose/attachment fingerprint is identical before and after shader
application and blue tint. Original source files are hash-checked unchanged.
Arm anatomy, shield carry, full motion and game-size/readability still need
author review. No sprite export or installation. Reports and images live in
`art/border_rider/review/textured_hold_r4/`.
