# Helmet-matched buckle finish - 2026-10-01

Author approves the delivered waist correction with "Perfect", then requests
that the buckle material match the helmet. Approved source: commit `efb1599`,
`../skirt_buckle_candidate/hoplite_skirt_buckle.blend`; exact SHA in the contract
and manifest. The 25% narrower rounded buckle and absent mail slit liner remain.

Only buckle material slot 0 changes, covering all 86 faces / 88 vertices. Replace
plain pewter with the helmet's existing, unchanged `helmet_metal.json` recipe:
ambientCG Metal009 CC0 maps, metallic 0.9, roughness target mean 0.30 with the
same variation/clamp, box mapping 4 tiles per meter and displacement bump.
The material has its own name so the render-time helmet helper can rebuild its
helmet material without clearing the buckle slot. Shader nodes, operations,
links, image hashes/colorspaces, mapping and viewport values match exactly.
The three used maps are packed in the saved candidate; all four source map
hashes and the unchanged helmet preset hash are recorded. Existing texture
attribution is in `CREDITS.md` and the helmet preset; no new external asset.

Fresh reopened source/candidate audit: all buckle geometry, transform, UVs and
weights exact; other model/rig pose, rest bones, UVs, modifiers and material
inputs/packed textures exact. Source action hashes match. No new geometry,
joint or motion edits, team-region changes, full atlas or install.

Review: `../review/buckle_metal_2026-10-01/`. Same pose/camera/lighting before and
after; four-angle diagnostic turnaround with shield hidden, close helmet/buckle
finish detail, actual native-size equipped material proof at 1x/4x, and equipped
16-phase 900 ms runs from close and game cameras. Atlas-path Cycles, current
sleeve recipe, metal helmet, saved beard and red team tint. All packaged PNGs
and encoded run phase sheets inspected. Buckle highlights vary with its surface
orientation under the lights even with the same shader. Material appearance
verdict pending; earlier geometry and animation approvals retained.

Blender 4.4 headless, two threads, BelowNormal. Build from the frozen source using
`build.py`; reopen with `audit.py`; `render.ps1` selection/fit/run/game/native/
native_before and `package.py` reproduce the review. Input/output/recipe hashes
and inspection receipt identify the exact files reviewed.
