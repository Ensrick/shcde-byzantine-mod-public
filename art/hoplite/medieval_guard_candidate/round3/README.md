# Guard fitting and shield carry wrist, round 3

The author rejects round 2 for front/back arm clipping, a poorly fitted detached
moving torso, and a shield wrist that folds the fist inward. Requests broader
shoulders/chest while retaining a taper toward the belt. **Round 3 is a correction
proposal awaiting the author's visual verdict.**

Frozen source: `../round2/hoplite_guard_refit_r2.blend`, SHA-256
`6768dfbb41c78d4a872967d591fdf9f64f9f8ec465f5682a69ad2f2e4be66ae9`.
`edit_contract.json` identifies allowed/protected parts. Original human-authored
guard donor geometry, UVs, materials, archive inventory and source provenance are
in the parent folder. Creator/download-page/license recovery remains open.

The upper chest has a smooth additional width/depth flare above Z 1.01, reaching
14% / 12%. Belt coordinates and weights remain exact. The neckline is protected
by a separate taper. Top pauldrons move outward 22 mm and up 12 mm, with depth
expanded about their actual clavicle anchors. Lower articulated lames gain sleeve
clearance around the actual upper-arm axes. These dimensions are proposed fitting
choices, not approved specifications.

Round 2's single upper-spine transform kept the shell rigid but failed to track
the lower torso. R3 samples actual original torso triangles and transfers only
pelvis/spine influences. Each of 281 metal lamellae gets one constant weight
combination and stays individually rigid; the leather collar and straps articulate
continuously with the body. The retained cloth core returns to original dimensions
from R1's 80% shrink. The removed old shoulder pads stay removed.

The actual left bind is bent: wrist-to-average four knuckle-root direction differs
from forearm direction by 116.43 degrees. A calibrated shortest swing corrects
only `hand_l` in isolated walk/run JSON copies. Arm mesh, local fingers, upper arm,
elbow, forearm, forearm-parented shield, spear, gait channels and timing remain
exact. The intentional relaxed-rest wrist/fingers against the shield rim remain
unchanged, including keyed fingers and prop matrices in its source JSON.

Fresh saved-file audit covers 65 discrete poses: all 16 run/walk phases, cyclic
halfway poses, and rest 20. Maximum lamella-center gap-length drift relative to
the original torso surface in the run falls from 75.657 mm in rejected R2 to
2.040 mm in R3; walk 41.495 to 0.604 mm; rest 50.088 to 1.283 mm. This measures
attachment stability, not absolute garment fit. Each lamella's edges retain their
lengths within floating-point tolerance. Walk/run palm direction is aligned with
the forearm; rest retains its intentional approximately 20-degree bend.

The audit checks the **entire** armor against actual arm surfaces, classified by
real skin weights; R2's earlier check only covered shoulder components. Maximum
triangle-pair contacts before/after are run 1,133 / 692, walk 2,099 / 1,738, rest
2,752 / 2,846. These include concealed seams and forearms against the torso;
contacts remain and rest's diagnostic count increases. This is not a claim of
collision freedom or a complete all-action fit. Author inspection and subsequent
costume checks on the remaining actions stay open.

Source topology, UVs, material slots, source IDs, original skirt, R2 helmet, beard,
arms, fingers, all other bones and belt anchors are checked against the saved
checkpoint. Review uses Cycles, atlas lighting, approved sleeve recipe, helmet
material and team tint. Close diagnostics hide only the shield; game-camera loop
retains equipment. Encoded GIF frames are read back into all-phase sheets.

Build: open R2 in headless Blender 4.4 with `build.py`, reopen R3 with `audit.py`.
Two threads and BelowNormal priority. `run_review.ps1` renders fitting/action
proof; `package_review.py` checks input hashes before packaging. Original accepted
actions remain immutable; new carry wrist correction awaits review. No atlas or
game installation.

Subsequent equipped review: author calls this fit "better" but requests shield
clearance before approval. `shield_review/` checks the exact unchanged R3 model;
shield board contact persists at the lower left shoulder plates. Equipped media
is in `../../review/medieval_guard_round3_shield_2026-10-01/`. Clearance adjustment
remains open; this preview does not resolve that failure.
