# Border Rider R135: bow case against the saddle

**Proposed source correction; author review pending. No sprite export or install.**

Author report: “The bow and it's sheath are both floating off to the side, not
secured to the horse, it's easy to see from the front”. R134 is preserved. Its
longer lance remains unchanged, as does the approved R133 riding motion.

The complete case and cased bow move 22cm inward and 16cm aft in the first
horse-local reference pose. That offset follows the existing captured gait.
Two 32mm-wide leather straps fasten to actual evaluated saddle and case surfaces.
The original bow shape, case shell, textures and other equipment are preserved.

- [Front and case-side before/after](bow_mount_before_after_r135.jpg)
- [Close attachment views](bow_mount_close_r135.jpg)
- [Six full-horse views](bow_mount_angles_r135.jpg)
- [Complete riding cycle](bow_mount_riding_r135.mp4)
- [Incident and verification limits](INCIDENT.md)

## Reproduction

Use headless Blender 4.4 from the repository root with
`art/varangian/gear/run_blender.ps1 -Script <script> -Tag <unique log tag>`.
Private sources and renders reside in ignored `_work`; this review does not
bundle them. `fit_receipt.json` binds their exact hashes.

1. `inventory.py` identifies the actual visible captured assembly, rather than
   assuming the dormant native rig drives the review.
2. `probe.py` measures the original physical gap and tests inward/aft placements.
3. `build.py` makes the fitted A copy, preserving original motion and all other
   meshes; this is an intermediate copy, not the final candidate.
4. `capture_fittings.py` captures the four small fittings at the same 24 phases
   as the visible case, reproduces its absolute shape-key interpolation, and
   reads the existing case's exact `eval_time` through a driver variable. This
   replaces the mismatched equipment-root interpolation in the review copy.
5. `verify.py` reopens the bound final scene and checks real strap endpoints and
   rider/cape clearance through 49 whole/half-frame poses, including the join.
6. `render.py` renders all 24 phases in front, quarter and game views, four phases
   in the remaining side/back views, and three close views. `compose.py` verifies
   input hashes, composes unedited render pixels and fully decodes the video.

The fitting capture preserves source motion curves and every other visible
surface at all 49 checked poses. It preserves fitting world geometry at the
whole source phases; half-frame interpolation is deliberately unified with the
case. It does not modify the rider, fingers, horse, shield, lance or cloth.

Review the attachment from the front, both sides and through the complete loop.
This round covers one complete spear-riding assembly. After source acceptance,
propagate the fit to the other action/variant sources and run their full bank,
mask, facing and native timing checks before export and installation. No current
source numerical pass establishes the appearance of an installed game version.

`root_continuity.py` and `display_clock_audit.json` retain the rejected B
interpolation experiment for investigation only; they are not promotion inputs.

## Process improvement

Following a horse transform is insufficient evidence of a physical attachment.
Check both the case-to-horse gap and actual strap endpoints against evaluated
surfaces. For mixed captured meshes and rigid fittings, test half frames and the
cycle seam. Reuse the captured source's exact display clock and interpolation;
do not guess a hold, quaternion correction or continuous native-rig clock.

No downloaded assets or licenses are introduced. Existing Mameluk-style case,
source bow, horse, tack and materials are reused.
