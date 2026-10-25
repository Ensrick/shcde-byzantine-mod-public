# Axe walk R3:180degrees from R2

PROPOSED corrected complete walk; author review pending. Author rejected R2:
"180 from there, wrong way". This scene applies that exact180degree reversal
around the axe's existing shaft relative to displayed R2. Previous absolute
"forward" interpretation is superseded. No hand, wrist or body adjustment.

![Game angle](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3/axe_walk_game.mp4)

[Quarter](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3/axe_walk_quarter.mp4),
[matched front](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3/comparison_front.jpg),
[matched side](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3/comparison_side.jpg),
[right arm/grip diagnostic](C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3/proofs/after_grip_diagnostic_000.png).

Source `_work/varangian/axe_walk_head_forward_r2/candidate.blend`, SHA256
de061f2c15b6efd6b511e57161a008ce1186662922c30c9f55a02d9e4a9f3a29.
Separate selected `_work/varangian/axe_walk_roll_reverse_r3/candidate_b.blend`;
manifest.json/checks.json and REVIEW_RECEIPT.json pin its exact hash. Original
source and rejected receipts remain untouched.
Selected candidate SHA256:
3fbaab93d59c2c9b4fdf986e5aeab321d0dd15dfb7ba4b50c3f949bc18741d89.

The visible Varangian_SharedRest_OneHand_Axe quaternion curves and synchronized
Bezier handles are right-multiplied by a constant180degree localZ quaternion.
All original quaternion and other motion curves remain stored unchanged.
Unused original action is marked for retention before saving, so Blender keeps
that historical recipe. Only the new rigid weapon action drives the axe.
Fixed grip origin, shaft line, normal hands/fingers/wrists, complete gait,
fitted forearm shield and connected shoulder cloth remain source-equivalent.
Source human-authored Quaternius CC0 UAL2 Walk_Carry_Loop and original Cyril43
axe geometry/material provenance are inherited; no new donor or cloth solve.

The saved-scene checker compares241 quarter-frame full bone/object/cloth/weapon
samples and121 half-frame actual axe triangle contacts against named body,
armor, arm, cloak and head surfaces. Pure right-fist contact is intentional.
The unchanged R2 first fails the required180degree matrix delta; the selected
candidate must match that same delta without changing its grip or shaft line.
Asset mesh/UV/weights/shape payload, rest bones and original action curves are
compared separately. Direction dot products remain diagnostics; the superseded
absolute forward-sign gate no longer defines acceptance.
Saved checks pass: all73 bones,31 other visible mesh transforms and cloth values
match exactly over241 poses, with zero grip-origin movement. Expected180degree
weapon matrix error is below0.000000606, shaft-vector error below0.000000477.
All64 mesh payloads and174 original action payloads are retained.121 actual
surface/floor samples clear; unchanged R2 fails the required delta by1.9329.

Two complete30fps6second clips repeat the original2second action three times.
Game and quarter views each contain61 native320x384 frames including closure,
for122-frame inspection; duplicate closing frame is omitted from repeats.
Eight480px proofs include matched front/quarter/side before/after and two
unobstructed arm/grip diagnostics. Production Cycles camera/light/material setup
is retained, using four samples for full clips and six for proofs.
Actual opened images and any limits are recorded in VISUAL_REVIEW.json.

FAILED_R2.json freezes the author's rejection and prior scene/check/log hashes.
FAILED_ACTION_RETENTION.json preserves the initial pre-render candidate/check
failure: Blender dropped its unused R2 weapon action on save. The corrected
build retains that history with fake-user metadata and saves a different scene;
the unchanged full retained-action check remains required.

Sol self-audit under ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md: exact
failed baseline and reports frozen, current ordinary-language requirement
recovered, actual animated visible weapon selected, relative-delta regression
RED before correction and saved native checks required GREEN afterward. Fresh
complete clips and matched proofs are inspected before delivery. This is not
independent review or real-time playback. Original foot/floor, in-place travel,
baked-cloak crossfade and kinematic cloth limitations remain. Sampled triangle
checks do not certify continuous collision, universal containment or clinical
anatomy. Author approval pending; prior8/9 axe and9/9 sword approvals retained.
No sprite/export/install/runtime/game/desktop changes. Disposable intermediates
are removed after verification; latest two compact review sets retained.
