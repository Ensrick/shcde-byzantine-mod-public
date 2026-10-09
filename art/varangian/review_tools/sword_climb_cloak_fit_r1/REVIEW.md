# Varangian sheathed sword, four-limb climb and cloak fitting

Author request October9: show the sword/sheath from multiple angles and fit the
cloak. Starting source is immutable sheathed R2
`d430cde92cb60218938021b870567385336baabb29ee29af2d6667d272e430eb`.
This batch changes new cloak meshes only, plus the measured20mm additional
rigid back-shield clearance recorded in DESIGN. Sword, sheath, belt suspension,
all65 original bone tracks,40 fingers, original assets/materials and previously
approved scenes stay protected. Runtime, sprites, installation and game testing
are outside this batch. Author review remains pending.

## Failed-change self-audit

Observed baseline R2: inherited cloth does not fit the current four-limb action.
Fresh native R10 retained raw second-cycle gravity output without post fitting;
the visible shoulders bunch, every native frame has torso/wrap and wrap/mantle
intersections, and endpoint jumps are111/129mm. Its strict rigid-mail proxy
coverage check fails by18.7micrometres. These failures are preserved with native
scenes, raw samples, receipts, logs and helper snapshots. Earlier R1..R9 failed
inputs/caches/contacts are also retained, not silently overwritten.

R11 is explicitly **constrained display deformation**, not untouched physical
cloth output. Its clean original garment input is skinned to nearby actual
armor/coif/sleeve receivers; original actors are unchanged. Convex envelopes
constrain against current torso, head/coif, shield and separate arm segments.
The original nearest-normal-only containment attempt falsely projected points
up to81cm and is preserved. Corrected convex-plane containment uses a20cm bound.
Further correction separates armor sleeve segments rather than filling the
space under bent arms. Actual visible-arm source indices are recovered around
the original Mask, with a2micrometre correspondence gate. Non-bone mask groups
are excluded from skin weights. The final source/file and results must be
recorded after inspection; a solver or numeric pass is not appearance approval.

## Required final evidence

- Reopened native candidate and SHA; original asset/material/image/rig/action
  preservation, every native bone/gear mount, shield clearance amendment.
- All145 actual displayed body/gear/cloak/ladder/floor contact frames, original
  masked-foot configuration, no ground shadow,30-degree lean and visible ascent.
- Endpoint position and velocity; no numeric tolerance relaxed for presentation.
- Complete native game/quarter/side400px frames,18 ordered banks self-inspected;
  constant30fps145-sample videos, with native dependencies and hashes.
- Front, both sides, rear and quarter outfit views plus three sheath close-ups.
  A rear cloak diagnostic hides only the shield in memory and is labeled.

Surface BVH checks do not establish containment, seam tension, garment material
physics or half-frame collision freedom. Fitted display constraints are not an
independent realism reference. The guard is an immutable appearance checkpoint,
not evidence that previous AI cloth work succeeded. No independent review or
author approval is inferred. Final actual coverage belongs in the batch's
`visual_review.json` and final-result paragraph here.
