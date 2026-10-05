# R44 darker, less saturated armour team colour, 2026-10-05

Author on R43: "That's good actually, just make sure the team color gets
modified for the armor and is less saturated and darker." Then: "I want to see
ALL the team colors as we experiment with this."

Same render-time preview as R43 on the R42 gold scene, all eight game palettes.
Team cloth (sash, turban, torso and trouser ground, horse blanket, bridle) is
unchanged from R43: 0.76 mask strength, red matched to the existing cloth.
The eleven armour constants (rider lamellar, horse barding, limb plates,
helmet bands, shield field) now use their own tint, as a separate team-mask
strength and neutral value would in the sprite:

- mask strength 0.50 instead of 0.76: armour saturation about 0.40 instead of
  0.62 (sRGB HSV, rider plate light constant);
- neutral solved so red armour has 0.70 x the darker-ruddy luminance.

Brightness spread across teams narrows from 3.5x (R43) to 2x; yellow and
light blue armour drop to about 40% of their R43 brightness. Parameters live
in `../design_r43/team_tint.py` (`ARMOR_STRENGTH`, `ARMOR_DEPTH`).

Reproduce:

    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r44/render.py -Tag mameluke_r44_render
    py -3 art/mameluke/design_r44/compose.py

Board: `D:/CodexArt/shcde-mameluke-design/design_r44/team_colours_upper.jpg`.
No scene saved, nothing installed; R42 hash re-checked. Review pending.
