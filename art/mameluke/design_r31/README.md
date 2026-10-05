# R31 — subdued ivory and woven trouser cloth

Author requested darker white on the pants and the same cloth texture.
Input is frozen R30, including its more inward/forearm-centered shield.
Only a copied active combined shader is assigned to the armor/clothes object.
The existing verified trouser-face mask keeps edits off torso/armor and boots.

Important: R21 swapped the fixed gold/white constants. The actual white motifs
now come from **`Muted yellow trouser yarn R20`**, despite that stale node name.
Builder asserts its actual .72/.68/.58 constant before changing its linked tint.
The newly named fixed ivory input is .70 times that original color, then
multiplied by the packed R27 AI weave remapped .70–.98. Gold and team albedos,
the user-supplied ornamental pattern and export team mask remain unchanged.

The first broad comparison looked subtle. `identify.py` uses unsaved magenta
constant and whole-trouser BSDF probes to verify the actual visible white
motifs and the correct face region instead of guessing another shader.
Both proofs are in review; only one active material output, tags 1/2 assigned
to slot 0, and original pattern branch links are recorded in identification.
`review_receipt.py` hashes these original renders and measures a fixed bright
ivory crop: mean display RGB is ~.789 of the baseline (about 21% darker).
No pixels of the generated texture, pattern or preview are painted/recolored.

Reuse the exact packed `AI_Woven_Cloth_R27`, not a newly generated variant.
Local object coordinates/80 mm box tile match the sash/turban setup. White
motifs gain albedo weave; all trouser fabric gains matte woven roughness
(.80–.94) and yarn bump (.32 strength/.00045 m), layered over the original
normal. Only the trouser BSDF's specular level and sheen are reduced (.09/0).
Every inherited non-trouser node/link remains exact. Its original material
is retained with a fake user rather than purged when unbound.

Run `build.py`, `verify.py`, `render.py` sequentially through the existing
headless Blender wrapper, then bundled Python `compose.py`, `backup.py`.
Verify independently reopens source/candidate and checks 115 original
mesh/UV/skin/normal fingerprints, all rigs/rests/poses/transforms, original
material graphs, original trouser face tags and bounded copied shader changes.
The existing AI bitmap is packed unchanged with SHA verification; provenance
and full original prompt remain in `design_r27/texture_receipt.json`.

Matched Cycles16 close-ups, full mounted view, rear cloth and blue-team proof
are on D: with the scene/backup; exact paths/hashes in manifest/receipts.
Static appearance awaits author review. No geometry/pose edits, game launch,
new animations, sprite export or deployment in this round.

Author review: `render_all_sides.py` renders the unchanged packed R31 scene
from eight angles with the full horse visible. Run through the same headless
wrapper, then bundled Python `compose_all_sides.py` to make two labeled boards
and a CRC-verified preview ZIP on D:. `all_sides_receipt.json` records paths,
hashes and the immutable source scene hash. This review adds no model changes.
