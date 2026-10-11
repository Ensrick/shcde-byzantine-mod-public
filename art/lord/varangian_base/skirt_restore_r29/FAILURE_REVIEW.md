# R28 skirt failure: restore before collision fitting

Author verdict: “It looks like you completely removed the skirt's ability to
move with the legs and shrunk it and ruined it”. R28 at commit a0d67a7eb8 and
native SHA256 35b0a6e40f7654421dc0a25f0ce8a64c43057545aae4b40c2905287f6e3d09cc
is rejected for skirt shape/movement. Its scene, receipts and Downloads previews
are retained, not overwritten. No game installation occurred.

## Reproduced cause

R28 skirt.py inset the upper skirt by 30%, shortened the upper height by 45%,
and transferred weights to spine_01 over raw height 0.66–0.73 m. The skirt is
0.581–0.990 m high: that transferred most visible panels to the waist, not just
a hidden attachment seam. refine.py then capped remaining thigh weight at 15%
on 876 vertices. Those two operations substantially suppressed the leg motion.
The preservation check excluded skirt coordinates/weights and therefore did
not protect the requested shape and articulation. Zero waist intersections was
an inappropriate standalone objective for a layered garment; it rewarded making
the skirt narrower and less articulated. The agent's visual review missed that
regression. This was a self-review failure, not independent verification.

## Requirements

| Requirement | Gate |
|---|---|
| Original skirt size, shape, opening, trim | Exact original raw geometry/topology/UV/material comparison |
| Original leg-following | Exact source skin restoration, then complete same-camera walk comparison |
| Separate tucked carry | Keep R28 arms/hands/mace unchanged, not assumed author-approved |
| Fix moving belt collision | Only a demonstrably hidden mounting region may be rebound; preserve visible panel motion and silhouette. No global shrink or thigh cap |
| Preserve all other source parts/actions | Narrow edits, native source guards and saved-scene review |
| Author review before export | Complete native moving previews; no game or desktop control |

## Immediate recovery

restore.py reopens the protected pre-R28 native source, records its complete skirt
geometry and weights, then restores them exactly into the separate R28 carry
scene. It makes the visible data single-user to preserve hidden collider clones.
No scale, inset, vertical compression or leg-weight cap remains. This restoration
does not claim the original belt collision is fixed. Any subsequent correction
must keep the restored visible skirt silhouette and motion as protected behavior.

The blanket triangle-overlap count must not be minimized by shrinking clothing.
Layered concealed mounting surfaces can interpenetrate while their visible edges
remain correct. Identify actual escaping faces/vertices and distinguish hidden
assembly overlaps from visible clipping before choosing a targeted repair.
