# Mameluke scale-mail metal finishes and close-ups — R89

User direction: match the established metal colors with gold/silver trim and
show neck/shoulder close-ups. R88 is the unchanged fitting source. This is a
material-only candidate; potential neck/shoulder fit issues are still open.

Five inherited finishes: R8 warm dark metal, R32 blue-grey, R37 darker ruddy red,
R36 muted brass and charcoal. R41 supplies the exact gold/silver trim palettes.
`palettes.py` records these values and the sources; it does not generate textures.
The Nordwar metal maps limit plate coloration; the authored leather remains
unchanged. Source albedo wear modulates the palette, with existing normal,
roughness and metallic maps retained. Original warm metallic ornament texels are
classified before plate tinting so ruddy/brassy plate cannot become silver trim.
Original helmet crown alternation, eagle face masks and hilt-only metal mask
are retained. Horse edging, hilt/scabbard/rings and bow-case lip use R41 trim.
This does not invent new gold boundaries over the scale coat's leather straps.

One packed native contains all ten material sets with fake-user retention and
a registry in `scene['Mameluke_R89_registry']`. Its default is darker ruddy/gold.
To switch an entire set in a headless Blender script:

```python
import json, palettes
registry=json.loads(bpy.context.scene['Mameluke_R89_registry'])
palettes.apply(registry, 'blue_grey_silver')
```

Run `run.ps1 -Stage build -Tag UNIQUE`, then `-Stage render -Tag UNIQUE`.
After actual render completion, run bundled Python `compose.py`. R88's source
hash is guarded. All source meshes/UVs/weights, rigs/pose, original action curves,
object attachments/visibility and original materials are checked after save and
reopen; all ten binding sets are checked. Failed attempts remain in INCIDENT.md.

Review uses actual native Cycles CPU24 and hoplite-b sprite lights: ten mounted
palette proofs, six head/neck/shoulder diagnostic directions and a matched R88
material-only comparison. Head/neck fitting and shoulder geometry are unchanged,
not repaired by the materials. This is not all-action clearance, all-team/loadout
gallery, sprite export, deployment or live acceptance.

Fantasy scaled armor by nordwar: CC BY 4.0,
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Inherited horse/head/helmet/equipment assets retain their separate provenance.
Author review remains pending. No game, Steam, desktop or shared-unit changes.
