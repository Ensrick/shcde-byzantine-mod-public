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

## Selected fitting candidate, full review in progress

R25: `review/sword_climb_cloak_fit_r1/r25/Varangian_Sword_Climb_Fitted_Cloak_R25.blend`,
SHA256 `8052b68d13b91d7fc0a7ea13d27dfcc733c557531d4cbf01d036d8f6681ca8a8`.
The garment uses resting guard frame0 rather than the crumpled swing seed.
A connected side-hem opening removes29 of720 back-panel quads around the
sheath, preserving the neckline, UVs and original point order. Local fitting
uses actual rendered mail/armor/shield triangles, avoiding convex empty-space
filling. This remains **fitted display deformation**, not untouched cloth physics.

R21's full-action regression found18 intersections reintroduced by post-fit loop
smoothing: mail/wrap and torso/mantle contacts at frames1..5 and139..143. Its
native scene, logs, contact reports and helper snapshots are preserved. R22's
fixed endpoint pose exceeded8.9cm and was stopped; R23 joint displacement crossed
the3cm trial bound; R24's smoothed neighbor required4.94cm and was stopped.
R25 restores pre-blend neighbor samples from R17 and fits them individually.
The four endpoint samples retain relative motion and share only correction
displacement, preserving closure algebraically. No smoothing follows fitting.
The4cm seam trial bound does not relax actual-contact or2mm loop acceptance.

Reopened targeted R25 regression covers all14 changed seam samples with the
same actual rendered-thickness/body/layer/floor checks: zero intersections.
Base-point loop position and velocity residuals are under0.25micrometre.
All20 native outfit/hilt stills inspected at0/72: hilt and guard exposed above
full leather sheath, left-hip suspension preserved, collar/clasp seated, shield
present except labeled rear-cloak diagnostic. Angular shoulder folds and the
irregular hem remain visible for author appearance judgment. Original asset
and complete native motion preservation gates pass. Full-action contact checks,
complete moving banks and their visual inspection remain required; targeted
regression is not a replacement. Author review remains pending.
