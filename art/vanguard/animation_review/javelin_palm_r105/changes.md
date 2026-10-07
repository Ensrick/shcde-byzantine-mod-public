# R105 — actual spare shaft placement in the original cupped hand

Baseline: rejected R104, review commit `22270387`, scene SHA256
`1fa08cc886aaac6be6c96f7f87b0d767b364479846c768991510945ae45a40d0`.
The author says one spare is not held and asks whether this was inherited.

Audit R85, R101, R102 and R104: each actual shaft-axis distance from the same
finger-bone palm proxy is approximately 42.4 / 42.2 mm; object-origin distances
are 12.7 / 12.7 mm. The older source already has the defect, visible in R85's
shield-back close-up. This does not establish every earlier historical version.

Change only rigid translations of `Vanguard_Javelin_Left_B` and `_C` in the
original left-hand frame. Their actual cylindrical grip-section mesh axes are
at local x +0.033 and -0.033, not x zero. Place them on either side of the cup,
34 mm apart along a direction perpendicular to both original axes. This keeps
the original splay without crossing rods below the fist. Both move about 52 mm.
No additional floor raise was necessary.

Protect every body action channel and handle, all 66 body-local poses, original
hands/fingers, arm/wrist orientation, shield forearm mount, right-hand javelin,
79 original mesh/UV/weight/material-slot hashes and weapon orientations. Reopen
both scenes independently for 313 half-frame samples. Saved checks pass with
zero body-local pose change, shaft-to-declared-target error under 0.00000016 m,
minimum equipment floor height 0.06628 m, no tested surface intersection frames.
Actual grasping-hand triangles and intentional shield-arm attachments are exempt;
this is not perfect grasp, containment, continuous collision or universal anatomy.

Six current-material same-camera close-ups compare the rejected and corrected
fit, including unoccluded and top views with the shield temporarily hidden for
diagnosis. The saved scene retains the shield. Four complete idle views are
prepared for author review using original sprite-config lighting. Source action
remains the complete R37 relaxed look-around with the restored R85 left-arm
assembly from R104; no new animation or joint edit.

State: PROPOSED; author review pending. Do not export/install. After approval,
reapply the spare translations to walking/sprinting and reduced-count kits and
recheck those complete actions; their motion approvals do not certify this grip.
