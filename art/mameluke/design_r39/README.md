# R39 flat flank bow, exposed limb pointing rearward

Author rejected R38 bow/case orientation: flatten it against the horse's side
and point it backward, clear of shield and arm. Load the frozen checked R38
scene; rigidly move only bow, case, rolled rim and braced string together,
then refit the two case-suspension strap point sets. Quiver, scabbard, original
hands/joints/poses, armor/materials and all mesh coordinates stay untouched.

Horse forward is world -Y, rear +Y; native bow +Z is the exposed upper limb,
while its thin axis/plane normal is local +X. Set native +X to world +X,
making the broad face parallel to the left flank. Set native +Z to
(0, cos(25 degrees), sin(25 degrees)): rearward and 25 degrees above horizontal.
Actual case mouth/grip origin is (0.455, 0.02, 1.38) m. It sits below the
belt on the flank, with the exposed bow behind the rider rather than rising
into his left arm. Preserve the exact native bow/case relationship.

## Process correction

`gear_kit.frame()` defaults to primary Z and secondary **Y**. The older fitter
provided the flank normal vector without declaring its axis, so it assigned
local Y to that normal, turning the broad bow/case plane across the flank.
Changing height/offset could not correct that mistake. R39 explicitly uses
`primary_axis='Z', secondary_axis='X'`, and asserts local X's dot with world
X > 0.99999 BEFORE any clearance search. Never rely on default axes for
semantic prop frames. Check the native bow's exposed axis separately: its
world Y must exceed 0.90, to enforce the requested backward direction.
`contact_location_probe.json` preserves the actual incorrect matrix and
collision-location evidence; rejected search data is retained as failure
evidence, not a successful fitting.

Search only bounded flank placements, without anatomy/mesh changes. Use the
closest side offset in the preferred low flank position that clears actual
torso, shield and front/hind barding triangles. Independent `contacts.py`
reopens the saved candidate, injects the actual native bow and repeats this
static audit. Future complete actions still need their own fit checks.

## Reproduce

Use the existing hidden headless Blender wrapper for `build.py`, `verify.py`,
`contacts.py`, then `render.py`, sequentially. Run `compose.py` with bundled
Python for a side/rear contact sheet and verified private backup. Models and
reviews live on D:, exact paths/hashes in manifest/receipts. No desktop/game
launch or sprite deployment. R38 and every earlier checkpoint are preserved.

Native bow handling stays R38: private shared prepared BR cavalry mesh is
injected only at render/use time, with a procedural proxy in the saved scene.
Remove only newly imported bow blocks; preserve unrelated inherited tagged
gear. Read R38/shared recurve README for source paths and provenance. The
backup contains no native downloadable bow mesh.

Independent verification reopens both source and candidate. All mesh/UV/skin/
normal signatures, rigs/rest/pose/fingers, original material graphs/packed
images, visibility/parents/bindings and object set must match. Allow only
the four prop world transforms and six points of the two suspension straps;
all other curve data remains exact. Require identical frame for bow/case/
lip/string and the explicit normal/rearward-axis checks. No anatomy edits.
