# Hoplite gear

## Helmet steel (`helmet_metal.py`, `helmet_metal.json`)

The Hoplite's helmet (`Byzantine_Fitted_Helmet`, slot 0 `helmet_iron`) as brushed steel from ambientCG's
"Metal 009" (CC0 1.0, CREDITS.md "Public domain (CC0 1.0) textures"). The set's 1K PNG maps live in the
ignored `_source/metal/Metal009_1K-PNG/` (download `https://ambientcg.com/get?file=Metal009_1K-PNG.zip`,
SHA-256 in the preset). Nothing is saved into any blend: `apply()` binds a new material to the helmet
object's slot (link OBJECT), so the mesh, its saved material and the mail slot stay as they are;
`restore()` puts the slot back.

- **Look:** metallic 0.9; the set's roughness map shifted so its mean is 0.30 (its own mean is 0.469),
  clamped to 0.15-0.60, so the brushing and scratches keep their variation and give a few single-pixel
  glints; the colour map as it is; surface detail from the set's displacement map through a Bump node.
- **Mapping:** box, from the helmet's own object axes at 4 tiles per metre. The mesh's loft UVs pinch
  36x at the dome's tip and are 3x denser in v than in u, and they streaked the grain into the point
  (`../review/helmet_metal_2026-09-29/helmet_metal_mapping_uv_vs_box.png`, B); `"mapping": {"mode":
  "uv"}` is still there for comparison.
- **Atlas renderer, behind a flag:** after the base is open and the team faces are marked, call
  `helmet_metal.apply_from_env()`, which applies the preset only when `HOPLITE_HELMET=metal` is set and
  otherwise returns None, so the installed look renders unchanged. Record the returned report in the
  manifest as `render_sprites.helmet_material_override` is recorded. `apply(overrides={...})` takes a
  sweep value (`{"metallic": 1.0}`, `{"roughness": {"target_mean": 0.35}}`).

## Review (`review_helmet_metal.py`, `compose_helmet_review.py`)

`review_helmet_metal.py` renders the atlas path's scene (the base blend, `render_sprites` camera, lights
and settings, idle phase 1 at 8 facings) with the current material, Sol's H-07 polished steel
(`helmet_material_override`: 0.90 / 0.30, colour x 4.2) and the preset, plus sweep variants, into
`_work/helmet_metal/`; `compose_helmet_review.py` counts blown pixels (any channel >= 250) and helmet luma
and writes the sheets and `metrics.json` into `../review/helmet_metal_<date>/`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 `
    --python art/hoplite/gear/review_helmet_metal.py -- --config art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json
py -3 art/hoplite/gear/compose_helmet_review.py
```
