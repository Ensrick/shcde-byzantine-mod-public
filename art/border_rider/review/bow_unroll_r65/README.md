# Border Rider R65 — recurves bend through to one drawn arc

Author, 2026-10-03: “The concave parts of the bow must stretch to be convex so
it bows.” R64 still retained stiff S-shaped recurved ends; its bow shape is
superseded for this correction. R64 arrowhead is preserved, not newly approved.
R63's shown arm/shield correction remains the accepted body-motion checkpoint.

Equipment-only contract: straighten and reverse the outer limbs' curvature with
the draw. Preserve the exact 32 R63 body poses, original fists, horse, shield,
grip/bindings, source geometry/materials/UVs, R64 arrowhead and shot timing.
The string must remain fixed in length and attached to the actual moved tips.
No game launch, sprite export or deployment. The author accepted the shown bow
profile on 2026-10-03: “Yes, I think that will work!” The accompanying request
to smooth the drawing arm is a separate pending R66 review, not approval of all
body motion, aiming directions or installation.

`bow_unroll_r65.py` copies the private native bow for display. It blends the
braced source's changing tangent angles into one continuous drawn arc as the
approved draw-hand target retreats. The scalar curvature load is still solved
against fixed string length; each original centerline segment keeps its length.
Full draw must have no positive/reverse turn in the outer 35% of either limb.
This tests the missing geometric relationship; string-length checks alone did
not detect R64's visible failure. Actual vertices/nocks/belly contacts use the
same mapping. The grip stays fixed and sections/UVs follow the curve.

This is a constrained art profile, not a force/material simulation. Human-authored
geometry remains formidabelt's Recurve Bow with the local cavalry conversion;
Quaternius supplies the body/fist source. R64 is failure/preservation evidence,
not a successful physical benchmark. The previously researched [working-recurve
description](https://www.ocf.berkeley.edu/~archery/wp-content/uploads/docs/recurve-fundamentals.pdf)
(pp. 4–6, 9–10) explains straightening and changing curvature under draw; it is
modern equipment reference, not validation of this exact historical bow.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/render_bow_unroll_r65.py -Tag br_r65_review -TimeoutSec 1200
```

Run `compose_bow_unroll_r65.py` with the bundled Python/Pillow afterwards.
The complete recipe depends on unchanged R64 helpers (arrowhead, fixed-string
solver, native source centerline/section transport) and the R63 pose records.
Critical six-pose native review was inspected before the full render. The
comparison uses the hashed actual R64/R65 equipment images at the same camera
and full-draw pose, retaining the same pointed arrowhead in both halves.

## Complete review result

Fresh full replay completed: 32 native poses, four complete close camera
sequences, 32 GAME_PPM full-mount frames, six isolated equipment frames and one
legacy diagnostic (167 PNGs). All four 32-phase sheets, full-draw side view and
the exact R64/R65 equipment comparison were opened and inspected. The outer
curves now unwind and become a continuous drawn arc; release returns to the
original braced recurves. Recovery does not pull the released string again.
Frame-sequence inspection is not claimed as real-time GIF playback.

`review_receipt.json` records the actual source hashes, native frames and checks:

- Exact approved R63 body-bone matrix difference: zero across all 32 phases.
- Original rigid-fist coordinate difference below 2.14 micrometres. Six protected
  body/hand/horse/shield geometry/UV fingerprints and node materials unchanged.
- Original bow data unchanged; grip/bindings fixed. Centerline arc-length error
  below 6e-16 m. R64 arrowhead helper/source preserved; shaft/fletching vertices
  independently checked unchanged against the original arrow.
- String length 1.047629779 m; largest absolute error 4.05e-8 m.
- Full draw: both outer reverse-turn measurements exactly zero degrees (versus
  about 54.74 degrees braced). Tip travel 16.50 cm; maximum section rotation
  against source 80.16 degrees. This differs from scalar load angle 74.17 degrees.
- All 32 sampled shield surface-pair checks clear against bow, string, arrow,
  upper garment and horse. This is not continuous collision certification.
- Original 39-entry shooting table, 50 ms per update, 1.95-second GIFs retained.

The real GAME_PPM renders use 57.37 px/m; they are review images, not a deployed
atlas. One stationary horse/relative-aim action is covered, viewed from four
cameras; other aim/gait combinations and mantle integration remain separate.
Author acceptance and game export/installation are pending. Source binary meshes
and per-frame native caches remain private/local; no licensed native mesh is
committed. R64 comparator receipt keys use Windows separators; compositor
normalizes separators for its lookup while verifying the actual image hash.
