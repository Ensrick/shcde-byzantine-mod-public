# Cataphract R12 — leather joining edges

Author accepts the displayed R11 resting skirt fit, then requests a leather seam
at the horse's front center and a tail-width rear opening from the tail base down
to the hem. This is a **static 3D review candidate**, not a deployed sprite input.

Source: `review/rider_skirt_fit_r11/_work/cataphract_rider_skirt_fit_r11.blend`,
SHA-256 `498f51fd1b3e48757075344e5126870f71f6e98d43fcbc84f49678baa2e303e2`.
The source remains untouched. The human-authored Kenchoo horse anatomy and native
rig, and the Nordwar Varangian outfit texture, are the reference assets; their
provenance is recorded in the previous Cataphract/Varangian asset notes. Earlier
AI fitting checkpoints preserve decisions, rather than establish a quality benchmark.

## Changes

- A pair of fitted brown leather edges meets at the front center, from the lower
  breast armor to its hem. Total width is 33.2 mm with a 1.2 mm central crease.
  This uses the actual front armor surface, rather than a straight floating strip.
- The existing rear armor already had a parting. Two leather edges finish that
  opening, following its curved upper edge down to the lower binding. The lower
  clear opening is 100 mm wide, compared with the visible tail's approximately
  85.9 mm maximum width. No new steel cut or rear armor removal was needed.
- Both new meshes reuse `Cataphract_R10_Rider_Matching_Hem_Leather`. No texture,
  team shader, original skin weight, horse/rider pose or original mesh is edited.

`probe.py` identifies the actual connected tail surface, native tail bones,
armor boundaries and active evaluated topology. Native Tail1's head is at
Z 1.283 m; the separate visible hair component reaches Z 1.207 m. They are distinct
measurements, not interchangeable tail-root selectors. The top of the finished
parting is about Z 1.384 m and its hem about Z .570 m.

## Attachment and repeatable lessons

The front seam uses a saved native Surface Deform binding to the front armor.
For the rear, a first Surface Deform binding to the open hind armor failed the
eight-facing check: the new strip shifted by 31.0 mm after a rigid view rotation.
The inherited hind armor also changed by as much as 15.6 mm in that diagnostic;
the horse collider remained stable within .000723 mm. This does not establish
the underlying cause, and the inherited armor was not rewritten in this pass.

The final rear edges use the native horse armature. Each new point gets blended
weights from the four nearest posed original armor controls. Because the source
uses linear skinning with preserve-volume off, its fitted position can be inverted
back into rest coordinates. The recipe checks this against Blender's actual
evaluated Armature modifier: maximum calibration error is .000134 mm. It refuses
the preserve-volume alternative rather than silently applying a linear inverse.

Two safeguards matter here:

1. Do not derive a strip's crosswise direction from triangle-center averages at
   a haunch-to-curtain transition. That produced an abrupt fold. Define the width
   on the horse's transverse axis, then fit the outside portion to the actual
   armor surface and keep the small inside lip over the opening.
2. Test native attachments after rigid view rotations, and measure the target
   and collider separately when a failure occurs. A successful bind operator and
   a good source-pose picture do not prove the attachment is stable.

`binding_probe.py` is the diagnostic recipe. Its output is ephemeral, since it
depends on which candidate it opens. The rejected first scene/render remain in
the ignored `_work` and `frames` folders; these notes record the observed failure.

## Checks and limits

`saved_checks.json` reopens the saved source/candidate and reports:

- All 73 original meshes, 2 rigs, 66 materials and original object/modifier states
  match exactly. All 34 render-visible original meshes have zero evaluated drift
  in the saved source pose. The .241040 m saddle gap and R11 rider fit are preserved.
- New strips have no tested triangle crossings with the horse, original front/
  rear/neck armor, rider outfit, separate limb armor or cloak at saved rest.
- The rear binding has 165 triangle-pair contacts with the existing leather hem,
  confined below Z .601 m at the joined lower corners. These are intentional
  joined-binding contacts, not a claim that the whole model is collision-free.
- The new strips retain their horse-local shape through eight rigid viewing
  facings, with maximum drift .000267 mm. This checks the new attachments;
  their triangle crossings with the horse and original front/rear armor are also
  zero in every tested facing. It does not certify the inherited hind armor's
  entire evaluation in every direction.

Gait, attacks, tail swing, gold/lance variants, cloth rebaking and per-frame
clearance are **not** checked in this static correction. Neither binding method
has been validated through new animation clips here. Those motion checks remain
required before a final sprite export. Author review of R12 is pending.

## Reproduce

Run these sequentially from the repository root with Blender 4.4 installed and
the source R11 scene available:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/rider_skirt_fit_r11/_work/cataphract_rider_skirt_fit_r11.blend -Script art/cataphract/candidates/center_seams_r12/probe.py -Tag cat_r12_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/rider_skirt_fit_r11/_work/cataphract_rider_skirt_fit_r11.blend -Script art/cataphract/candidates/center_seams_r12/build.py -Tag cat_r12_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/center_seams_r12/verify.py -Tag cat_r12_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/center_seams_r12/render.py -Tag cat_r12_review
python art/cataphract/candidates/center_seams_r12/compose.py
```

Use the bundled Python if necessary. `render.py --draft` renders the two candidate
close-ups first. `--remaining` reuses them only when their recorded scene hash
matches the final candidate, then renders the matched source views and the
remaining angles. Cycles uses production `hoplite-b` lights. Source/after camera
positions are matched. Rear diagnostics hide only the cloak for that render;
the complete mounted views restore it. No saved visibility is changed.
Main matched pairs use 20 samples at 850 square, quarter close-ups 12 samples at
720 square, and the complete mounted views 8 samples at 540 by 640.

The ignored scene and raw arrays/frames stay local; recipe scripts, manifests,
checks and composed JPGs are tracked. The render receipts bind previews to the
scene hash. The author should review the close-ups and full views before moving
this candidate into animation/export inputs.
