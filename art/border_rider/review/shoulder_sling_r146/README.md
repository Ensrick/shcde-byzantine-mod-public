# R146 — Border Rider shoulder-slung lance

2026-10-10. Separate native 3D preview, author review pending. No sprite export,
installation, game launch, desktop control or runtime/audio changes.

Author: “Ok, try the sling behind his shoulder. Make sure it moves naturally and
doesn't clip through the horse while he shoots. Show me a preview from a few angles.”

## Scope

The full 2.76m R143 lance is retained. A pair of leather shaft loops and two
over-shoulder ribbons suspend it behind the rider. The actual captured chest
animation carries the suspension; a periodic critically damped angular response
adds restrained lag, without random jitter. The shaft stays rigid. Original
shooting poses, fists, arm lengths, horse, cloak, bow, shield, saddle case,
textures/materials/UVs and animation curves are protected. The old stowed pole
and its strap are camera-hidden only in separate candidates; their original
mesh/key/material data remains intact.

This is a reconstructed fastening and damped animation, **not cloth/rigid-body
simulation or an experimentally validated historical mechanism**. R145's sources
support back/shoulder carrying with leather thongs; they do not specify this
precise fitting. See ../lance_carry_research_r145/README.md. R144's static saddle
carry remains rejected; R135 bow-case and R143 shown balance approvals survive.

## Identification and process correction

The horse faces **-Y**. The rider also faces -Y in the standing_aim_0/frame691
reference, then turns into the shot. Do not assume horse-forward is +Y or use
an accessory's frame as an anatomical socket. The early guess and the later
“reference torso +X” hypothesis were wrong; neither is an accepted fitting.

The authoritative carrier here is `BR_R89_Chest_Clasp`: its 182 captured vertices
were generated from `rig.matrix_world @ pose.m['spine_03']` in
`candidates/shared_mount/mantle_motion_r89.py`. Corresponding vertices recover
the chest transform to sub-micrometre residual across the 16 source clips. The
original bones in these frozen files are static and cannot be used as live
attachment coordinates. The padded torso material also includes moving regions;
fitting all of it as a rigid chest gave 0.11–0.32m residual and was rejected.

The final recipe uses +Y for the reference body's rear, -X for its right side,
and actually wraps ribbons over that shoulder and behind the cloak. Whole-frame
motion uses a rigid transform. Half-frame socket measurements use the captured
affine interpolation of the same host; this measures the frozen display's
interpolated geometry without changing or stretching the actual rider.

## Evidence and coverage

Read `review_manifest.json` for the final state, exact scene/media/recipe hashes,
saved-scene checks, inspected motion phases and limitations. The source bank is
the frozen `../../game_ready_r138/inputs.json`, with R136 equipped copies. Four
complete forward/rear standing/moving candidates are built for this first review.
The bounded shaft search includes all 16 standing/moving aim sources at 25
matched phases each. That coarse search alone is not a complete bank acceptance.

The saved equipped audit reopens all four candidates, checks original mesh and
action fingerprints, the actual chest clock, rigid-shaft interpolation and
socket roots, and tests every new hardware part against 25 independently timed
horse poses at 241 whole/half rider phases per clip. It also tests the shaft
against every actually visible original mesh, including bow, shield and cloak.
Finite surface-overlap tests do not prove arbitrary timing, physical contact
forces or natural motion. Native rendered review and the author's verdict remain
separate; no numerical pass closes U-BOR-01 or the failed R138 game incident.

The final R146F audit passes 964 whole/half rider phases and 120,500 independent
hardware/horse pairings. Complete native review loops cover standing_aim_0 and
moving_aim_4. The other two saved candidates are audited but still need complete
visual review; the other twelve equipped shooting sources have not been built.
The inspected decoded sheets include recovery and the cycle return. The lance
changes angle substantially with rearward shots, and the two support ribbons
are visible from the closer side/rear views. Their appearance and motion await
the author's judgement.

Failed trial A, outward trial B and bounded-yaw trial C are frozen with reports
and hashes. A's shaft and B's lower ribbon crossed independent horse timing;
C also missed an arm crossing between coarse phases and put the shaft in front
of the torso. They were never exported/installed. The rear-lean and non-rigid
torso-frame probes likewise stopped instead of changing accepted anatomy or
weakening the horse/body collision gate. See the failure directories and the
final diagnostics manifest for their exact evidence.

## Native review media

`standing_aim_0_shoulder_sling.gif` and `moving_aim_4_shoulder_sling.gif` show the
whole four-second source cycle from front, side and rear quarter. Three-angle
stills, actual GIF decoded phase sheets, matching-source before/after stills
and 30-degree game-elevation loops are included. All views use the production
Cycles `hoplite-b` light rig and existing materials, with 16 samples. Layout adds
only a grey background and labels; character pixels are not painted or AI edited.
The preview cadence is 15fps from the native 30fps motion, with no retiming,
extra end hold or duplicate endpoint. Exact GIF duration is four seconds.

## Reproduce headlessly

Use `art/varangian/gear/run_blender.ps1` with a unique log tag and the installed
Blender4.4 runtime; never open the game or desktop. Python/Pillow compose native
frames only. Scripts refuse existing scene destinations and mismatched render
caches. To rerun, use a separate copy of the case/output directory so frozen
candidate files and failed evidence are retained.

1. `inspect_source.py` and `calibrate.py` inventory/cache unchanged source geometry.
   `calibration.json`'s old strap-fit poses are diagnostic history, not final
   anatomy. `body_frame.py` recovers the actual chest frame separately.
2. Run `probe_carry.py` with `R146_PROBE_SET=measured`. The selected option is
   `measured_chosen_fitting.json`; do not substitute an earlier trial's option.
3. Run `build_sling.py` with `R146_TRIAL=R146F` and
   `R146_OPTION=final_chosen_fitting.json`. This adds 60mm right/back clearance
   over the closest coarse passing option after an actual rear recovery contact.
   `rigid_lance.py` builds a pure Blender geometry-node attachment on a two-point
   upper-clock guide. Its normalized orientation prevents the 3.4mm shaft
   flattening seen with world-coordinate shape interpolation. No Python driver
   namespace is needed; UVs/materials and canonical mesh topology survive.
   Reopen with `audit_saved.py`; do not mistake a coarse fit for this saved gate.
4. Run `render_preview.py` with `R146_PROOF=1`, inspect the native proof views,
   then run without that flag for complete loops. Run it again with
   `R146_GAME_ANGLE=1`; `render_before.py` renders the unchanged source comparison.
5. Use bundled Python for `compose_review.py` and `compose_extra.py`. Inspect the
   actual encoded GIF phase sheets and all complete views before author delivery.
6. `finalize_case.py` verifies saved scene/source/media bindings and writes the
   review manifest plus bounded diagnostic log tails. Keep the exact source
   review and export/installation state separate in the shared delivery records.

All-angle equipped propagation, native sprite upper/lower ownership/compositing,
six horse coats/seven round patterns, final assignment and installed author QA
remain open. These four review candidates do not establish those later stages.
