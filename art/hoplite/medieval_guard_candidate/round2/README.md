# Guard armor fitting, round 2

Author liked the first torso direction but requested shoulder clearance, shorter
helmet mail, the original skirt, a slightly larger cuirass and a stable fit during
the run. **Author rejected this fitting on 2026-10-01:** front/back arm clipping,
torso detachment and a bent shield wrist remain. Round 3 is the subsequent
correction proposal; this source checkpoint stays frozen. All original motion
data and their existing approvals remain intact.

Baseline is the frozen first fit, `../hoplite_guard_torso_r1.blend`; source and
candidate hashes are in `manifest.json`. `edit_contract.json` records the exact
scope. Original donor FBX/UVs/textures and archive provenance are unchanged;
creator/download-page/license recovery remains open.

Changes are fitting choices, not approved numeric specifications:

- Cuirass width/depth +7%, main-body height +2%. All 60,509 main cuirass vertices
  share one dual-quaternion transform (spine_02 .5 / spine_03 .5); the belt has
  its own uniform pelvis/spine_01 transform. Plates and chest straps no longer
  receive different rotations by their height.
- Top shoulder caps and hinges are rebuilt from the original donor and seated
  at the real clavicle endpoints, following those bones. Lower plates follow the
  upper arms, with room around the actual sleeves. Their radial fit uses a sleeve
  envelope sampled over all 16 walk and run poses plus relaxed rest. Source rivets
  are associated with their nearest original parent plate rather than X sign.
- The duplicated old underlayer's 452 replaced shoulder-pad faces are removed;
  the original actual arm/sleeve meshes are retained and checked for contacts.
- Donor skirt component 1 is removed. Original `Male_Peasant_Body` material 0 is
  exposed with a nondestructive mask, and its original front slit liner restored.
  Original skirt coordinates, topology, UVs and bone skinning are verified exact.
- Only the lower helmet mail moves: hem raised 40 mm, tapering to no change at
  helmet-local Z 1.620. 188 vertices change; crown, band, upper mail and all X/Y
  coordinates remain exact. This does not reset the accepted crown shape.

`probe.json` records the first fit as a known visible failure: maximum shoulder
triangle contacts with actual arms 974, underlayer 1,418 and beard 104 over 33
poses. The fresh round-2 audit reports respective maxima 259, 376 and 0. These
are diagnostic intersection pairs, not counts of visible defects or a universal
collision-free claim. Contacts remain at some overlapping inner garment/mail
and armor seams; checks do not prove continuous clearance in every action.

The rigid cuirass's maximum cross-landmark distance change over the same 33
poses is 0.000000226 m; maximum relative error on very short edges is 0.000391.
This checks shape preservation, not whether its placement looks convincing.
Saved source-object/finger-pose preservation, original skirt data and every
retained donor face UV/material/topology are independently verified on reopen.

An initial experiment projecting entire top caps around an arm-centered envelope
produced wing-like surfaces and was rejected visually. The final recipe rebuilds
the top caps from the genuine donor instead, with separate roof/lower-plate
articulation. `build.py` always starts from R1, so repeated trials do not stack.

Review in `../../review/medieval_guard_round2_2026-10-01/`: matched standing and
run-side comparisons, four-angle turnaround, full side/quarter/equipped run loops
at the approved 900 ms timing, and walk fitting samples. Encoded GIFs are read
back into all-phase contact sheets for inspection. Cycles/atlas lighting, approved
helmet material and the existing game team tint are used. Diagnostic close views
hide only the shield. No source animation edit, full sprite atlas or installation.

Build: headless Blender 4.4, two threads, BelowNormal priority, open R1 with
`build.py`; reopen the candidate with `audit.py`. `run_review.ps1` renders action
proof. The parent `run_preview.ps1` renders four-angle standing proof with an
explicit R2 base. `package_review.py` verifies every input base hash before packaging.
