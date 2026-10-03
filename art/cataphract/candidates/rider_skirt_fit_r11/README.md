# Cataphract R11 — rider skirt/thigh fit

Author request: "The legs are clipping through the skirt of the outfit, we need
to allow the skirt to lift a bit more to accommodate the legs or flatten the
poofy leg pants a bit."

This is an isolated **mounted-rest 3D candidate**, not an installed look or an
approved animation input. Source: frozen R10 scene, SHA-256
`0dc075a657c5680f3157c8b5231f853c5fc49629261eef697f84f98b7905cf80`.
The R10 file is untouched. Source human-authored outfit provenance and maps are
in the Varangian donor and the Cataphract R1/R2 notes; those originals remain
the shape/material benchmark. R10 is a preservation checkpoint, not proof that
the inherited outfit or motions are correct.

## What actually changed

Only coordinates in a private copy of `Cataphract_Varangian_Torso_R1` change.
That object contains both the skirt and trousers; the separate bracer/greave
mesh does not contain the poofy upper legs. `regions.py` identifies connected
surfaces on the visible evaluated source, with front and true-side color-ID
renders before fitting:

- Components 2/3: left/right trousers, 314/250 vertices. Side identification
  follows the actual native `thigh_l/r` bones, not the camera's left/right.
- Components 0/1: front/back outer outfit, 484/415 vertices, including the red
  padded lower skirt. Component 9 is the separate brown inner skirt, 166 vertices.
- 481 skirt controls below rest-local Z .955 m can move; the fitting influence
  fades out below the belt. All other torso controls remain fixed.

Upper-thigh trouser cross-sections narrow by **at most 15%**, tapering to zero
at the waistband and knee. This is a radial garment edit around the native rest
thigh axes; no anatomical bone, joint, hand or finger is moved. The lower skirt
lifts locally by up to 20 mm near the thighs and fits outside their real posed
surface. The outer padded skirt uses a 14 mm vertex clearance target, the inner
lining 4 mm. These are agent-chosen fitting parameters, not author-approved
measurements or a guaranteed triangle/animation clearance.

`model.py` calibrates the complete native linear skinning transform against the
actual evaluated mesh (maximum error .000330 mm), then converts the local fitted
surface back into mesh coordinates. This calibration requires the current
single Armature modifier with preserve-volume **off**; it refuses other stacks.
It preserves UVs, topology, skin weights, material slots and the existing rig.
The final maximum evaluated clothing displacement is **24.737 mm**.

## Reproduce headlessly

From the repository root, using Blender 4.4 and the existing hidden runner:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/leather_tack_r10/_work/cataphract_leather_tack_r10.blend -Script art/cataphract/candidates/rider_skirt_fit_r11/probe.py -Tag cat_r11_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/leather_tack_r10/_work/cataphract_leather_tack_r10.blend -Script art/cataphract/candidates/rider_skirt_fit_r11/regions.py -Tag cat_r11_regions
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/leather_tack_r10/_work/cataphract_leather_tack_r10.blend -Script art/cataphract/candidates/rider_skirt_fit_r11/build.py -Tag cat_r11_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_skirt_fit_r11/verify.py -Tag cat_r11_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_skirt_fit_r11/seam_probe.py -Tag cat_r11_seam_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_skirt_fit_r11/render.py -Tag cat_r11_review
python art/cataphract/candidates/rider_skirt_fit_r11/compose.py
```

Use the bundled Python interpreter if `python` is unavailable. Run one of these
Blender jobs at a time. `render.py --draft` produces two matched close-up pairs;
`--remaining` reuses those already-final pairs and renders the remaining views.
Use that optimization only after a final draft from the **current scene hash**.
Raw frames, the scene, and array diagnostics are ignored in Git; the recipes,
review JPGs and receipts are tracked. Scene source files must be available locally.

## Checks and current limits

`saved_checks.json` reopens source/candidate and checks the actual skinned surfaces:

- Skirt/trouser triangle crossings below the belt: **181 -> 0** at saved rest.
  Whole-source crossings are 306 -> 118; remaining pairs involve upper inner-wrap
  triangles outside the measured hem subset. They are not declared collision-free.
- 72 unrelated meshes, 2 rigs, 66 original materials, target topology/UVs/weights
  and material assignments exactly match the source. All original team shaders
  remain unchanged; no mask is painted onto rendered sprites.
- 3,259 protected target vertices, 2,375 waist/upper vertices and 523 knee/lower
  vertices remain fixed. Unchanged visible meshes have zero evaluated drift.
- Tested local skirt/upper-thigh contacts with saddle/blanket/horse decrease;
  contacts with cloak, gloves and separate limb armor remain zero in that region.
  The inherited saddle and horse contacts are **not** certified as solved.
- Eight rigid viewing rotations preserve the fitted local surface within
  .000296 mm. Those are viewing facings, not eight tested animation clips.

Full mounted views retain every item. Separate left/rear diagnostic close-ups
hide the shield and cloak **only in the render** to expose the fit; they are
labeled. Their saved state and geometry do not change. All renders use Cycles
and production `hoplite-b` lights, with fixed before/after cameras.

No gait, attack, cloth rebake, lance loadout or gold-loadout deformation is
validated by these static checks. Review and later motion checks are required
before sprite export. Author verdict is pending; no game launch or deployment.

## Repeatable fitting lesson

Narrowing trousers alone reduced intersections but required excessive thinning
to approach clearance (`experiment.json` records the 15–55% trials). The chosen
fit combines modest bulk reduction with local garment lifting/projection.
The first projection put both skirt layers onto the same clearance envelope:
it cleared the pants but exposed a brown lining patch through the red cloth.
Separate outer/inner clearances corrected the patch. `seam_probe.py` identifies
the actual ray-hit component at the complaint pixels; those rays now reach
outer component 0 rather than lining component 9. Inspect garment layers as well
as leg clearance. This is a tested local method for this linear-skinned rest
assembly, not a general cloth simulation or automatic fit guarantee.
