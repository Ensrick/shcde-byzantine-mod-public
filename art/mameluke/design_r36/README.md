# R36 desaturated brass and charcoal-black armor, both trims

Four additional author-requested variants complement R35's two deep ruddy
red variants. All originate independently from the approved warm R33 gold
or R34 silver scenes, preserving every earlier checkpoint.

Run the committed standalone `build.py`, `verify.py`, `render.py` sequentially
using the headless Blender wrapper. `prepare_recipe.py` documents derivation
of those sibling scripts from R35; regeneration is optional. Then bundled
Python `compose.py` composes all six new designs and creates a verified
backup. Large scenes/reviews/archives live on D:, with receipts in Git.
No source assets, images or texture bitmaps are modified.

Brass armor is desaturated, distinct from brighter gilt ornament:
linear low (.105,.09,.059), high (.18,.156,.108), relief (.14,.121,.081).
Charcoal uses low (.012,.013,.014), high (.026,.029,.033), relief
(.019,.021,.024). Named R35-derived helper `red_relief`/historical node
labels are generic finish functions here: each uses that loop's MID color,
not the R35 red. These values color rider/horse plates, the helmet's regular
metal and alternate crown rays, original limb steel and shield plate.
Gold/silver trim and eagle motifs inherit their original finish.
Metal roughness, normals, wear and specular detail remain unchanged.

**Further process hardening:** brass plate albedo resembles original gold
to R34's color classifier. Its silver selector now uses original semantic
plate-region masks to exclude tinted armor while explicitly restoring the
R15 gold-binding region. For the torso, guard = max(1-original plate mask,
original gold-binding mask). For limbs use the exact new nongold steel
selection in place of the torso plate mask. Multiply the existing silver
selection by this guard. This protects actual studs/gilt bindings while
preventing a brassy plate from turning silver because of its hue.

All four reopened scenes must pass geometry/UV/skin/normal, rig/rest/pose,
fit/transform/visibility, original packed-image and original shader checks.
Existing crown/eagle/trouser semantic masks stay byte-exact. Copied material
changes are bounded to base metal albedo and the silver selection guard.
Cloth, team colors and yellow/ivory embroidery remain unchanged. These are
static art variants awaiting review; no game spawning/export changes.
