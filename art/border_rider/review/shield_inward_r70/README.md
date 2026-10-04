# Border Rider R70 — inward shield fitting

Author clarified on 2026-10-04 that the **upper edge** must tip toward the arm.
R70's face swivel did not satisfy that correction. Use the separate
`../shield_top_r71/README.md` review for the upper-edge fitting; preserve R70 as
its comparison checkpoint. Neither preview is author-approved or installed.

Author correction: “Tilt more inward.” This is a separate fitting over the R69
preview and unchanged R68 shooting poses. Author review is pending; no sprite
export or installation is part of this correction.

Selected review: **5 degrees farther inward**, with a **1.5 cm slide toward the
wrist**. All 256 sampled aim/phase slots have zero shield crossings. Larger
10/15-degree distal fittings failed the complete sweep and were not promoted.

The native Sentinel board, rim and rear handle stay intact. The fitting retains
R69's 8-degree forearm roll, then cants the rigid board assembly about its own
local Y axis through its measured centre. The negative sign is identified from
native front/rear comparisons: it swings the board inward across the forearm.
The bounded longitudinal adjustment slides the fitting along the forearm shaft.
Negative `proximal_m` means toward the wrist. It does not move the arm, detach
the wrist or deform the fingers.
The selected angle and slide are in `verification.json`; the legacy receipt key
`chosen_tilt_deg` stores `[signed_cant_degrees, proximal_slide_metres]`.

The previous angle, not the unmodified R68 shield, is the left-hand “Before”
image. Both sides use identical native poses, textures, lighting and cameras.
The upper-body close cameras intentionally crop the horse and carried spear;
the earlier R68 review contains the whole mounted unit.

## Checks and limits

Three distal fittings are checked over 32 phases × eight relative aim headings
with one stationary horse facing. Identical zero-turn poses reuse the same
measured geometry with a recorded marker. The first fitting with zero sampled
crossings against the bow, string, visible arrow, upper garment and horse is
selected. `contact_sweep.json` keeps rejected candidates too. The previous six
proximal/no-slide trials all failed and remain in `rejected_proximal_sweep.json`.
These are triangle
surface checks, not a general collision or anatomical certification.

Every rig basis matrix and the posed body digest are compared before/after each
fitting. Original source body, arm, horse and shield geometry, material signatures
and recorded dependencies are protected. The source fist error is inherited from
R68 and remains below 3 micrometres. This correction does not relax arm constraints
or change any palm targets, bow flex, arrow position or shooting timing.

The complete forward cycle, including retrieval and recovery, is rendered from
two close cameras. Full-draw comparisons and all eight aim stills supplement it.
Phase sheets show all native frames; the GIF uses the original 1.95-second table
without generated intermediate frames. Inspect these before author approval.
Only the complete forward action is rendered here: other directions have the
numeric phase sweep and full-draw stills. Their R68 turn/recovery timing remains a
separate unresolved draft. Moving shots, mantle integration, other shield patterns,
eight horse facings, export and installation remain outside this fitting review.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_inward_r70.py `
  -Tag br_r70_review -TimeoutSec 1800

& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/compose_shield_inward_r70.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/verify_shield_inward_r70.py
```

Replay `shield_inward_r70.apply(s, frame, signed_angle, proximal_metres)` only
after unchanged R68 pose and bow evaluation. Keep `s['mount']` unmodified:
R63 uses it to determine the forearm's outward anatomical orientation. Feeding
the new display cant into that solver would counter-rotate the arm. Each fitting
is derived from the original measured mount, so repeat runs never compound it.

The same human-authored rider, horse and Sentinel shield source assets and
provenance are inherited through R67/R68/R69. Private meshes/textures stay local.
Only small native review images, receipts, documentation and fitting code ship.
No duplicate large Blender scene is needed.

For this local fitting sweep the target BVHs are cached only within one unchanged
pose. Each candidate builds fresh shield-part BVHs. This computes the same
triangle-pair count as the legacy check; a deliberately intersecting positive
15-degree rest audition verifies equality and that the garment collision is
still detected. Rebuild targets after every body/weapon/horse pose change. This
optimization is limited to rigid gear edits; do not cache across motion frames.

## Local process lesson

Do not judge a mount from full draw alone. An additional 10–20 degrees about the
board's horizontal axis was clear of the garment at full draw but hit it at rest
and hit the horse. A positive 15-degree local-Y audition hit the resting garment;
the opposite audition showed the desired inward relationship but intersected
the horse at full draw. Slides toward the elbow increased those contacts, and
some larger fits also crossed the bow when aiming rear-left. These were rejected
probes, not approved recipes. Separate mounting axes from the forearm solver,
retain source anatomy, and check complete action phases before selecting a fit.
