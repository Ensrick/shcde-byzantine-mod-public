# Sentinel deeper team colors R65

Author: "As I suspected it's too bright. Deepen the colors till the match the
vanilla units a bit better. Black should be more charcoal than grey".
State: PROPOSED; brightness correction to R64, author review pending.

The native palette is preserved. The source albedo changes in the Blender
material graph: a 0.72 linear multiply in the selected cloth branch, and shield
field albedo 0.16 instead of 0.67, before fixed artwork is mixed in. This keeps
white/gold motifs, leather, skin, steel and non-team cloth on their existing
material branches. No final-image brightness grade or runtime palette edit.

`materials.py` is an explicit once-only delta for the original source. At export,
apply it **after** existing team-neutralization and shield-pattern setup, since
those helpers can rebuild material nodes. It raises if run on an existing depth
candidate. The approved seven patterns remain selected by the R64 registry;
only their field depth changes here. The R63 motif colors remain approved.

The reference consists of eight extracted vanilla Archer facings and their
original masks in the sibling ranger-sprite-prototype vanilla-style audit.
Its mean strongly masked fabric brightness is compared with matched current
Sentinel Cycles frames using an encoded RGB luma proxy. Different geometry,
shading, and cloth/paint are not claimed to be artistically identical.

`render.py` retains the R62/R64 scene, lights, cameras, R39 idle and R61 belt axe,
renders 15 neutral/mask pairs, and saves one complete native review assembly.
`build_native.py` saves and reopens the assembly with named component comparisons;
`verify_native.py` can check the saved receipt again. Checks cover mesh/UV/weights,
face indices, transforms, rest/pose bones, full action keys and packed artwork.
The assembly is a current appearance checkpoint; export still takes each motion
from its exact approved action source and applies this material recipe.

`compose.py` uses the unchanged native Gamma-space TeamColour equation for all
eight colors and seven shields (120 proofs). `compare.py` checks matched masks
and silhouettes against R64, measures the vanilla reference, and creates a
before/after plus a height-normalized sprite-size comparison.
Fourteen mask renders are byte-identical to R64; one interior pixel in the
diamond close view differs by one byte. All silhouettes are byte-identical.
Fixed-paint source images remain exact; small rendered pixel changes outside
the tint mask may come from changed indirect light and are measured explicitly.

Blender can discard imported objects and stored actions with no users on save.
This checkpoint gives them fake users before recording protection, retaining
all legacy data as well as the current assembly. They remain unused by export.

Reproduce: Blender 4.4 headless `-b -t 2 --python-exit-code 1 --python render.py --`;
the same with `build_native.py` (then optionally `verify_native.py`);
Python/Pillow/NumPy `compose.py`, `compare.py`.
Media/native review: `D:/CodexArtReviews/sentinel_team_depth_r65/`.
No motion, geometry, sprites, installation or live-game acceptance changes.
