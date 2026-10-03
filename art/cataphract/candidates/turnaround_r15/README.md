# Current Cataphract close turnaround — R15

Author: "That's nice, well done. It's been awhile, I need to see a preview of the
model close up from all angles." The latest shield/seam first look is accepted;
this request is to inspect the whole assembled model, not revise its geometry.

Read-only source: `review/front_split_r15/_work/cataphract_front_split_r15.blend`,
SHA-256 `6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba`,
recipe/review commit `07383fb5`. This is the steel/mace/bay-horse saved rest.
It contains the white chevrons and actual leather-lined front slit, preserving
the approved R13 horse shape and R11 rider skirt fit. No new physics, materials,
attachment or motion is created by this preview.

Eight full mounted views use a shared close scale and individual centers; four
rider and four horse detail views use tighter crops. Nothing is hidden. The
camera orbits the actual unchanged evaluated model, instead of rotating the
model and triggering the inherited modifier-facing drift described in R12.
These are orbital 3D review views, not a certification of sprite-facing output.

Cycles uses the production `hoplite-b` lights, 20 samples for full/rider views
and 12 for the corrected horse crops (the receipt records each). Existing materials
and the saved team tint are retained. Native engine sprites will be far smaller;
this set is intended to inspect anatomy, fittings, leather seams, armor texture
and equipment. No retouching or generated concept art is used.

The render receipt fingerprints all source meshes, rigs, materials and visible
actor states before/after, checks the source file hash, and hashes each output.
Composition checks those hashes again. Actual visual inspection is recorded
separately. These preservation checks do not certify anatomical quality, cached
cloth, or complete animation contact clearance.

Heavy horse-armor cloth simulation, deeper Hoplite-like team colors and other
loadouts remain separate pending work. The preview does not change sprites or
the game install. Source stays immutable for further author direction.

## Reproduce headlessly

Run Blender 4.4 once, then bundled Python, from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend -Script art/cataphract/candidates/turnaround_r15/render.py -Tag cat_r15_turnaround
python art/cataphract/candidates/turnaround_r15/compose.py
```

Individual PNGs are under ignored `review/turnaround_r15/frames/`; recipes,
receipts and the four readable JPG sheets are tracked. Larger PNGs remain
available locally for zooming into individual views.

The first horse-detail pass clipped head/hoof edges: landscape orthographic
scale spans the longer image dimension, and the original height-only fit was
too tight. A selective `-ScriptArgs '--horse-only'` rerender expands the bounds
through 1.86 m, corrects the aspect calculation and preserves the twelve full/
rider images byte-identical. Original cropped probes and their receipt remain
under ignored `frames/crop_probe/`. This fixes preview framing only.
