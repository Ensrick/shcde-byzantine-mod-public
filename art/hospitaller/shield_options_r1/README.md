# Downloaded Shield Options R1

Local source previews for X-ORDERS-03 after the author rejected the current
hand/guard fitting and requested a better shield from Downloads. No shield
selected, repainted, equipped, exported or installed. Original source geometry
and UVs are preserved; display height is normalized only for shape comparison.

| Option | Actual source | Provenance |
|---|---|---|
| A, heater | Heater shield,688 vertices/670 polygons, Medieval+shields.blend | User Download; source page/creator/license unresolved. Local evaluation only |
| B, rounded kite | Circle,5918 vertices/5655 polygons, kite-shield.zip | mypPi; Sketchfab bbf1b93fed3549c99ec673cf07578f77, CC BY4.0 |
| C, angular kite | Main_Low, Diff_Low, Belts_Low, Rivets_Low.001,2597 vertices | sheffrator; Sketchfab c7edeed324fa46c6b9997bbec36e2b03, CC BY4.0 |

B/C already have source credits and release-registry records. Archive UIDs were
recovered from Downloads origin metadata without copying signed URL queries;
primary Sketchfab API creator/license were rechecked2026-10-08. A is explicitly
unverified, not assumed CC0 or release-safe. No raw model/texture binaries in Git.

A retains its original Blender shader; matching missing texture paths are
reconnected to the independent textures.rar Shields1 maps. B's original named
PBR maps are relinked without repaint. C supplies AO/normal but no color map;
its neutral AO source proof is not a final Crusader finish. All views use the
atlas Cycles lighting directions/Standard transform, scaled to the isolated
one-unit display. Each actual source front, back/handles, profile and oblique
view was inspected, along with the final Downloads comparison. Front/back is
verified by the source boss/face versus pad and enarmes, not a filename alone.

B's pad and crossed straps are a promising forearm mount for a new fitting;
that is an inference from inspected geometry, NOT a mounted/foot contact pass.
Shape, cross/team repaint, clean rim/boss decisions and equipped full-motion
review require the next author choice and fitting. Mounted R20 variants and
their scoped approvals remain untouched.

prepare.py safely extracts archives into a NEW private root; inventory_blender.py
records original object/world bounds. render.py retains world matrices before
removing unrelated FBX parents and compares the resulting source bounds to the
inventory. Every used image is validated and packed before rendering. compose.py
checks nonblank alpha and refuses an existing published filename. Source hashes,
material disclosures and final media hashes are in manifest.json.

Failed source review A (lazy image assertion), B (lost FBX root transform) and C
(one lazy-image warning) are retained. Final review D and the `_Review.png` page
are the deliverable. The early non-Review Downloads sheet is rejected, not an
alternative source selection. No author approval or distribution claim.
