# Border Rider R6: resting right arm and padded armor

Author request: move the resting right arm clear of the body and make the body
armor non-shiny and more like padded armor; leave the helmet alone. Brown padded
fabric is the stated working assumption, pending the author's appearance review.

Baseline: textured R4 original procedural riding hold, with the accepted R5
shorter, lower, thigh-aligned right-hip quiver. R2's rejected bow-arm solution is
not imported. No production input is saved and no game sprite is installed.

## Arm correction

`idle_padded_r6.move_arm` clones each existing full-body idle pose. Its right-hand
target moves 60 mm outward and 25 mm forward in the actor frame. The old elbow
direction supplies the bend plane, with a 90 mm outward bias on that pole vector.
This is a solver input, not a claim that the actual elbow moves exactly 90 mm.
Both arm segments are solved together, retaining the hand's original world
orientation. All 20 right-hand descendant local matrices and all other bones are
asserted unchanged on every sample. No finger posing or left-arm correction.

The first hand-only displacement left forearm contact with the torso. The scoped
probe localizes intersecting triangle pairs by original material role, rather
than declaring the overall collision count a verdict. The selected correction
also opens the elbow outward. Matched front, true right, front-right and
back-right images expose the complete arm. Numerical wrist checks remain limited
diagnostics, not anatomical certification.

## Material correction

Only the original `Warrior_Mail` and `Warrior_Bracer` shader graphs are changed:
brown fabric, zero metalness, roughness 0.88 and low specular response. Fine grain
and shallow diagonal padding detail are procedural UV-based shader effects;
geometry and original UVs are unchanged. The chainmail base color, chain-ring
normal and chain-ring AO are disconnected, since recoloring or retaining the
ring AO made the result read as brown chainmail. Actual folds retain Cycles
lighting and cast shadows. Original leather shoulders, harness, team-colored
tunic, pants, boots, head, hood and beard remain as in R4.

The helmet and every non-armor shader are fingerprinted before/after and required
to match. Original source maps remain intact. No raster painting, AI image
generation, texture overwriting or manual sprite masks are involved.

## Reproduce and review

Run these from the repository root with headless Blender 4.4:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/idle_padded_r6.py -Tag border_idle_padded_r6
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/idle_padded_loop_r6.py -Tag border_idle_padded_r6_loop
python art/border_rider/candidates/shared_mount/compose_idle_padded_r6.py
```

Output: `art/border_rider/review/idle_padded_r6/`. The manifest records source hashes,
texture provenance, per-phase checks, preservation results and limitations.
`before_after.jpg` and `four_angles.jpg` are arrangements of actual renders.
`idle.gif` uses the existing 71-entry carrier table at 150 ms per entry (10.65 s),
not a newly inferred animation speed. The loop renders all 32 samples from two
cameras, including phases not used by that native carrier table.

## Check scope and remaining work

The right-arm selection uses all triangles whose vertices have >55% right-arm
skin influence. Body triangles have <10% total arm influence. The forearm check
additionally selects the original bracer faces. Selections must be nonempty.
Blended shoulder seams are explicitly outside that classification; garment-layer
contacts remain and the total intersection count is not expected to be zero.
The visible hands check uses evaluated masked geometry, not stale source indices.
Triangle crossings do not prove absence of containment or continuous collision.
Quiver/hand contact is checked separately across all sampled phases.

Completed review run: 32 phases rendered from two cameras. Maximum selected
right-forearm/body triangle pairs fell from 172 to **0**; quiver/visible-hand pairs
remain **0**. Wrist target error is below 0.001 mm and the limited wrist swing
diagnostic peaks at 12.81 degrees. Original finger-local poses remain intact.
The broader sleeve/shoulder/body selection still reports up to 190 triangle
pairs and visible hands/body contacts remain; those raw results are retained in
the manifest, not reclassified as a whole-body clearance pass. Four matched
static angles and eight motion keyframes were visually inspected. Author review
of the actual idle GIF and appearance is still pending.

The shield is hidden in these arm diagnostic renders, as in R3–R5; its eventual
forearm fitting remains unfinished. This review does not certify shooting,
retrieval, gait, melee, death or the remaining kit. Author review pending.

Repeatable lesson: preserve an accepted grip's orientation and finger-local
matrices, then correct a body clash with a bounded hand target **and** an elbow
bend direction. Inspect the entire chain in orthogonal views. Classify collision
pairs by anatomy/material and retain the raw results; a low aggregate score is
not evidence of a natural pose. Padding replacement must also remove chain-ring
normal/AO detail instead of merely tinting the metal albedo.
