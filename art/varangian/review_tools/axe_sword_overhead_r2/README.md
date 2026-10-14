# Varangian axe using the actual approved sword overhead

3D-APPROVED displayed complete motion, 2026-10-14: "That's good, next?".
Exact scope: AUTHOR_APPROVAL_2026-10-14.json. Physical fitting remains open. R1 S was rejected:
"It looks terrible, let's see him use the same swing he does with the sword".
The rejected scene, helpers, logs and receipt remain frozen in their original case.

This candidate directly copies the approved sword R4 action and its identical
65-bone rest rig. Source frames25..73 at30fps are retained, a1.6-second cycle.
There is no new body fitting, arc construction, step or retiming. All97 reopened
half-frame body poses equal the actual source matrices exactly. Explicit exception:
the current approved normal local wrists/fingers are retained, with max matrix
error5.96e-8. Current outfit, mesh/UV/weights, rigid axe, fitted forearm shield and
shield hardware remain. Only the axe is rolled -8.376deg about its shaft.
The full native grasp remains positive/invariant across97 poses.

All147 native game/quarter/side poses were opened in15 chronological banks,
including source-guard recovery and closure. Eight front/side/quarter/equipped
and unobstructed arm proofs were inspected. See VISUAL_REVIEW.json and receipt.
The side view shows the high rear backswing and extended forward/downward chop.
This is agent self-review, not realtime playback or independent review.

Physical fitting remains open. The current cloak is kinematic, with no fresh Cloth
solve. Mixed elbow/garment crossings and shoulder-layer seams remain recorded.
Actual axe crossings occur only against the arm mesh in integer-frame observations;
contact locations are not fully classified. Other tested visible body/armor/helmet/
shield surfaces have no axe triangle crossings. Source boot/floor fit retains a
roughly9.8mm below-floor minimum; transition from the newer axe idle is not authored.
These observations do not justify altering the requested body motion in this pass.

The source rig has no native joint-limit constraints. This action is protected
by exact source replay, not a new anatomical solver. The current guarded idle rig
and all approved files remain unchanged. Future new motion authoring must use
the guarded rig. No automatic approval, sprite export, installation, runtime,
game or desktop changes. Sword9/9 and axe2/9 displayed motion approvals remain separate.

- [Game-angle video](../../review/axe_sword_overhead_r2/overhead_game.mp4)
- [Quarter-angle video](../../review/axe_sword_overhead_r2/overhead_quarter.mp4)
- [Side-angle video](../../review/axe_sword_overhead_r2/overhead_side.mp4)
- [Arm proof](../../review/axe_sword_overhead_r2/arm_proof.jpg)

Run the owned run_stage.py with Blender4.4/bundled Python, serial headless workers:
probe2,build,check2,render,fidelity_red2,encode. Run package.py after completed
render views, then record_visual.py,finish.py,record.py and record_board.py.
Successful source replay native checks are native_checks.json. Failed diagnostic
helpers/logs are preserved and explained in INCIDENT.md. No approved scene is rewritten.
