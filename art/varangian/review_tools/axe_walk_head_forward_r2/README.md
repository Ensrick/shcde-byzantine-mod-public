# Axe walk R2: head forward, weapon-only turn

PROPOSED complete corrected walk; author verdict pending. R1 E was rejected:
"The orientation of the axe in his hand is wrong"; "Head of the axe shouldn't
be sticking out to the side". Historical8/9 axe and9/9 sword approvals retained.

![Game angle](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/axe_walk_game.mp4)

[Quarter](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/axe_walk_quarter.mp4),
[side](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/axe_walk_side.mp4),
[matched front](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/comparison_front.jpg),
[matched side](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/comparison_side.jpg),
[unobstructed right arm/grip diagnostic](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2/proofs/after_grip_diagnostic_000.png).

Source `_work/varangian/axe_walk_fit_r1/candidate_e.blend`, SHA256
0d84d87d27a5a3cc5b9f9f41bccc8205d349db7fd05c46b603e687932df58fa0.
Separate corrected `_work/varangian/axe_walk_head_forward_r2/candidate.blend`, SHA256
de061f2c15b6efd6b511e57161a008ce1186662922c30c9f55a02d9e4a9f3a29.

The displayed axe's existing animated quaternion spline and its handles are
multiplied by one constant -90degree localZ rotation. This turns the head forward
around the original shaft. No hand, wrist, arm or finger pose is changed; no new
dynamic roll, solver or motion source. Source Quaternius CC0 UAL2 Walk_Carry_Loop
timing and the liked R2 stride remain. Existing Cyril43 axe geometry/materials
stay unchanged. The walk mesh's cutting edge is local-Y; the hidden historical
Core axe has the opposite local edge sign. The initial read-only hidden-object
probe is preserved before selecting the displayed manifest object.

Reopened241 quarter-frame samples preserve all73 bone matrices,31 visible mesh
transforms outside the weapon, cloak key values and fixed grip origin exactly.
Actual shaft vector error is under0.00000054, expected full weapon matrix error
under0.00000209 from float spline reconstruction. All64 original mesh payloads
and173 original action payloads are unchanged; the corrected axe action is new.
121 half-frame actual axe/body/armor/cloak/head surface checks pass; only pure
right-fist contact with the shaft is intentional. The corrected edge's minimum
projected forward alignment is0.922, versus at most0.388 in rejected E, whose
edge points at least95.3percent laterally. Directional thresholds are scoped
style gates; they are not universal human joint limits.

Three complete30fps6second native clips repeat the original2second loop three
times. Each view includes61 native320x384 frames for closing-pose inspection;
the repeated videos omit the duplicated endpoint. Six matched equipped480px
proofs show front/quarter/side before and after, with two additional480px
unobstructed arm/grip diagnostics. Cycles and the current sprite camera/light/
material helper are used. Actual image inspection is recorded separately.

See DESIGN.md and FAILED_R1_E.json for the report, protected behavior and failed
checkpoint. The earlier checks wrongly treated preserving the source axe roll
as sufficient and had no forward-head acceptance gate. Failed R1 source and
receipts remain unchanged. The new native regression reproduces sideways head
direction before the correction, then checks the saved corrected full loop.

Same-agent frame inspection does not establish real-time playback or independent
review. Checks cover sampled triangle crossings, not universal containment or
continuous collision. Original in-place travel, sole/floor, baked-cloak crossfade
and kinematic cloth limitations remain. No new cloth simulation, sprites, export,
installation, game/desktop interaction or runtime change. Author approval pending.
Editable scenes, frozen recipes, source and failure evidence remain outside the
24hour disposable review root. Raw frames are removed after verified clips/banks;
only the latest two compact derived review sets are kept.
