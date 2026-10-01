# Border Rider R30 - first harness fitting

2026-10-01. Author review pending; no atlas, installation or desktop/game launch.

Request: use the cleaner `C:/Users/danjo/Downloads/images3.jpg` to add a simple
horse harness and reins. Author expects several careful fitting rounds. The
reference image is a supplied historical illustration, not a copied texture;
its source attribution is unknown. It is not redistributed here. The receipt
records its SHA-256. All new straps, hardware and shaders are procedural geometry.

## Protected baseline

R28 (`e07c610`) is the author's accepted rest-motion checkpoint. R29 (`2ca9e24`)
adds the requested torso/blanket material regions; its appearance review remains
pending. Preserve the horse, rider, original fist, arm pose, bow mount, riding
quiver, saddle, patterned blanket and idle timing. Shared source hashes and
original mesh/material fingerprints are in `horse_harness_r30_receipt.json`.
The private source assembly is built headlessly from the existing uniform-scale
candidate and licensed source assets; do not save or distribute that assembly.

## Implemented fitting controls

`horse_harness_r30.py` creates only `BR_R30_Fitted_Harness` and `BR_R30_Reins`.
The horse's evaluated 7,422-vertex surface supplies nearest triangles, smooth
normals and barycentric skin weights. Verify source/evaluated vertex counts
before transferring weights. Do not hold a temporary evaluated mesh across
another helper that calls `to_mesh_clear()` on the same evaluated object.

Named face roles (`R30_role`, with `r30_roles` names) distinguish brow/throatlatch,
noseband, cheek straps, breast collar, girth, rear crupper, brass buckles and bit
rings. Head straps are seeded in the actual Head bone frame. The head frame's
Y axis runs along the muzzle; seed cross-sections at .080 and .335 metres.
Body straps use recorded horse-rest coordinates, then project onto the real
surface. Smooth Catmull-Rom centerlines and projected rectangular cross-sections
create flat bands rather than round ropes. Widths: head 21-24 mm, body 38-41 mm;
thickness 4 mm with nominal 3-7 mm surface clearance. These are fitting choices,
not dimensions approved by the author or certified continuous clearances.

Inverse the blended linear skinning matrix for each generated vertex before
binding it to the existing horse rig. The new tack uses linear skinning; the
original horse's modifiers are untouched. Small brass loops/pins are geometry.
Leather is rough, finely textured, and presently follows team tint; brass stays
gold. Red/blue comparisons are supplied for review. No horse coat is recolored.

Two brown reins run from stored Head-local bit anchors to the existing free
right-palm socket, with endpoints 8 mm either side of that socket. The original
hand and fingers do not move. They use 49-sample sagged curves with lateral neck
guides and nearest-surface correction, rebuilt after each horse/rider pose.
This is **not a physics simulation**. The old empty `stage.kit['reins']` remains
empty, preserving the accepted R23/R28 pipeline; never repopulate it implicitly.
New reins need separate export integration only after review.

## Actual evidence and remaining work

Fresh headless run checked all 32 inherited idle samples: original left-fist
coordinates differ by at most 1.26 micrometres and evaluated saddle position by
at most .000363 mm, with zero measured seat-orientation error. Forty-two original
mesh position/topology/weight/UV fingerprints and 61 original material graphs
remain identical at the matched pose. Right-palm rein endpoints are 8 mm from
the existing socket. This measures attachment placement, not a natural grip.

Actual Cycles renders under sprite lights: matched before/after, five static
angles, red/blue head close-ups and 24 unique close idle phases. The contact sheet
was inspected across every phase, including enlarged phases 12 and 24; static
front, both sides, back and three-quarter were inspected. Straps visibly follow
the horse without a detached piece in these views. Thin dark reins lose clarity
against the neck and need closer routing/width review. Surface projection is not
a full collision solver. Tack/body contacts, rein/kit clearances, halfway phases,
stretch under walk/run/death, full eight-facings and physical dynamics remain
uncertified. No claim of game readiness or approval.

The loop uses the existing carrier's 71 entries at 150 ms each (10.65 seconds),
starting at its first moving entry for easier review. The camera is a close
diagnostic three-quarter, not the native sprite camera. GIF palette is shared
across all frames, with no individual recentering or pixel retouching.

Next: author fitting feedback, refine head straps and rein routing if needed,
then test actual horse/rider walk and run before wider animation work. All
other requested animation/equipment work remains in the shared tracker.

## Reproduction

From repository root in PowerShell, with private source assets available:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_harness_r30.py `
  -Tag border_rider_harness_r30
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' `
  art/border_rider/candidates/shared_mount/compose_harness_r30.py
```

Output: `art/border_rider/review/horse_harness_r30/`. Source hash mismatches stop
the renderer. Resolve them against the recorded baseline rather than removing
the checks. No production renderer imports this candidate yet.
