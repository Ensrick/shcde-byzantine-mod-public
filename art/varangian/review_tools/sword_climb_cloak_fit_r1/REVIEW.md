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

## Selected fitting candidate and regression evidence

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

## Completed native visual and contact review

Selected R25 reopened native checks have zero equipment, back-shield and cloth
intersection rows across all145 integer frames. Root-normalized rendered shell
endpoint residuals: shoulder wrap1.402micrometres, back mantle0.1641mm; base-point
position/velocity residuals under0.25micrometre, within unchanged2mm gates.
Original74 meshes,56 materials,33 decoded image snapshots, rest/skin/action data,
all65 native bone tracks and40 fingers are preserved. Two unpacked/generated
petals image pixel snapshots are unsupported and explicitly listed in the asset
report. The shield's additional20mm rigid clearance is the recorded amendment.

All435 native400px game/quarter/side frames inspected in18 ordered banks,
with additional individual game0/1/2/4/138/142/143/144 and side0/1/2/142/143/144
inspection around the repaired seam. All20 native600px outfit/hilt views inspected.
The body visibly ascends0.519615m with30-degree lean; four limbs cycle, the sword
stays sheathed, shield stays mounted, collar/clasp remains seated and no gross
garment detachment, obvious seam-frame jump or ground shadow was observed.
Angular shoulder folds and irregular hem remain for author appearance judgment.
Only the labeled rear-cloak still hides the shield in memory; source/render clips
retain it. Outfit stills omit the preview ladder; native motion views retain it.

Native constant30fps videos are packaged from145 ordered samples per view; their
exact container timing/sample/hash results are in `r25/video_checks.json`.
`r25/visual_review.json` records every inspected bank and native-image hash.
This is self-inspection, not independent review, continuous playback certification,
author approval or live game acceptance. BVH checks do not certify containment,
penetration depth, self-contact or subframes. Hand-head ladder distances do not
certify palm/rung grip or joint limits. Camera bounds and native images were
inspected; the preview ladder intentionally extends past frame, and no separate
automated alpha-bounds claim is made. Raw R10 physics and all failed revision
evidence remain preserved. No source approval is revoked, no sprite export,
runtime edit, installation, game launch or desktop interaction occurred.

## Author verdict, October 9

3D-APPROVED: "Ok, good. What's next?" applies to the selected R25 fitted cloak, left-hip sheathed sword and four-limb ladder climb shown in the final multi-angle review. Scene SHA-256 `8052b68d13b91d7fc0a7ea13d27dfcc733c557531d4cbf01d036d8f6681ca8a8`. See `AUTHOR_APPROVAL_2026-10-09.json` for exact clip hashes. Historical pending-review receipts remain unchanged. Freeze this selected scene; sprite export, installation and in-game acceptance remain pending. No approval of other actions or loadouts is implied.
