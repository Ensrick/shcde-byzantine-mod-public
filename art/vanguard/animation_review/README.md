# Vanguard animation review

Review one motion at a time before any sprite export or installation. These are
private 3D candidates; nothing in this folder is installed in the game.

## Current review: sword-kit walk and relaxed idle

### Closer right arm and less inward sword

Latest candidate: `right_arm_carry_r1/vanguard_sword_side_r1.blend`.
Author accepted the R4 shield coverage detail, then requested that the right arm
sit closer to his side and the sword point less toward the center during walk
and idle. The proposed palm shift is 4.5 cm inward for walk, 2.5 cm for idle,
with a 1 cm lowering and 15-degree less inward blade yaw. The complete arm is
solved through its unchanged grip, with original fingers and left gear protected.
The idle assembles the current left carry with the original R8 breathing body.
Saved checks cover 65 walk and 33 idle samples; material fingerprints and original
source actions are unchanged. Numerical checks do not approve the stance.
See `right_arm_carry_r1/README.md` and the matched Cycles proofs. No installation.

### R4: shield farther toward the hand

Latest correction: `wrist_only/lowered_javelins/shield_coverage_r4/vanguard_walk_shield_hand.blend`.
Only the shield mount moves another 4 cm toward the hand with 2.5 cm outward
clearance for the sleeve. Body/fingers, sword, the preceding 16-degree clockwise
javelin pair, board angle/size and materials remain protected. Fresh-load
65-phase transform and board/arm/sleeve checks passed; actual contact and
coverage require the author's visual review. Matched Cycles stills precede the
walking proof. See the candidate README and audit for checks and their limits.
No export or deployment. The 4-cm-only R3 probe is rejected for sleeve penetration.

### Shared clockwise turn from the shield front

The author then requested another 10 degrees. The current review is
`wrist_only/lowered_javelins/shield_coverage_r2/javelin_angles_r2/clockwise/clockwise_plus_10/vanguard_walk_javelins_clockwise.blend`.
It adds exactly 10 degrees to the preceding 6-degree scene (16 degrees total).
Invoke `rotate_javelin_pair.py` with `--source` pointing to that preceding scene
and `--degrees 10`; an explicit angle does not silently fall back to a smaller
turn. Grip positions, relative shaft angle, prior height offset, body/fingers,
shield and sword remain protected. All 65 clearance/pose checks pass. The
preceding scene remains intact and neither scene has been installed.

The author accepted the relative javelin positions, then requested a little
clockwise rotation of both as viewed from the shield's front. Preceding candidate:
`wrist_only/lowered_javelins/shield_coverage_r2/javelin_angles_r2/clockwise/vanguard_walk_javelins_clockwise.blend`.

`rotate_javelin_pair.py` opens the preceding candidate and turns each shaft
6 degrees clockwise around the shield's outward normal, centred on its existing
grip. Their relative angular separation, lengths and the prior height offset
are retained. Body/finger poses, shield position/angle/size, sword and materials
are unchanged. All 65 half-frame samples pass shaft clearance, fixed-grip,
body-pose, shield and sword transform checks. No installation has occurred.

**Direction convention:** construct the viewing frame from the actual board:
up is the shield's up axis projected perpendicular to its outward normal;
screen-right is up cross outward-normal. `atan2(shaft dot right, shaft dot up)`
increases for clockwise motion viewed from the front. Confirm this signed
change in the saved audit; do not assume a global Blender axis is screen-right.

### R2: additional hand coverage and separate, more upright javelins

The author requested slightly more shield travel toward the hand, less diagonal
javelins, and distinct angles so both shafts can be seen. Current review:
`wrist_only/lowered_javelins/shield_coverage_r2/javelin_angles_r2/vanguard_walk_javelin_angles.blend`.

`fit_shield_coverage.py --extra-x 0.03` uses a separate R2 folder and increases
the total mount travel toward the fist from 10 to 13 cm. The total normal offset
is 2.5 cm, rather than 1 cm, to clear the torso. All body poses and the board's
angle, size, mesh and material remain untouched. This passes 65 sampled checks.

`tune_javelin_angles.py --distinct-tips` rotates equipment about each existing
grip anchor. B tilts 4 degrees nearer vertical and C 10 degrees nearer vertical;
both turn 10 degrees about world vertical. B also slides 6 cm upward through
the same grip, and its prop-local grip coordinate is recalculated. This places
one head slightly higher, so the tips read separately instead of merging.
Actual spearhead-centre separation is about 8.2 cm across the shield and 6.8 cm
in the front camera's horizontal axis. The source hand/arm pose, shield and
shaft lengths stay unchanged. Do not move the hand to clear a shaft collision.
This small height difference changes the exact top/bottom overhang balance;
the author must assess that tradeoff in the real renders.

**Tip identity check:** these two meshes embed opposite lateral offsets in their
vertex coordinates. Their object origins are not the spearhead centres. Measure
the actual cap vertices and their projections; an earlier origin-based distance
test falsely suggested that overlapping heads were separated. Check that both
props are visible and confirm the front-facing render, not just a numeric angle.
The candidate search checks all 65 half-frames, including the late stepping
leg phase which was missed by sparse coarse sampling in a rejected angle probe.
The chosen pair passes the grip-anchor and shaft/body/legs/feet/armor/helmet/
sword/shield clearance checks throughout the cycle.

Render and compose this final directory with the shared walk review scripts.
Review before installation; the deeper team-red change remains a separate task.

### Shield mount coverage correction

The author observed that the preserved mount was too near the elbow: after
straightening the wrist, the fist projected 8.2 cm past the shield silhouette.
This is an attachment-fit issue; never solve it by curling the wrist again.

Current candidate:
`wrist_only/lowered_javelins/shield_coverage/vanguard_walk_shield_coverage.blend`.
`fit_shield_coverage.py` translates only the shield's mount 10 cm along shield
local +X toward the fist and 1 cm along its outward normal for torso clearance.
It preserves every body bone world matrix, finger pose, sword/javelin world
matrix, mesh, texture, shield size and shield angle. The source remains intact.
This newly requested mount translation supersedes the earlier requirement to
freeze shield position; its angle and the arm pose remain protected.

Coverage uses evaluated deform-group vertices from `Male_Peasant_Arms` for the
mitten/skin, and the lowerarm-weighted vertices of `Byzantine_Padded_Sleeve_L`
for cloth. Do not use `Male_Peasant_Body` as a stand-in for hands: it has no
hand-weighted vertices. Finger local rotations remain unchanged. The selected
hand and forearm vertices must project within the board's convex silhouette
with a margin. This is coverage from the board normal, not visibility from
every camera direction; inspect the real multi-angle renders as well.

All 65 half-frame samples pass the coverage and protected-pose checks, plus
shield surface crossings against body, legs, lamellar coat/plates, helmet,
sword and spare javelins. This does not claim a perfect strap grip. The candidate
still awaits author review and is not installed. Team-red correction remains
pending separately.

Build with `fit_shield_coverage.py` opened on the preceding lowered-javelin scene;
then pass the new `shield_coverage` directory to `render_walk.py` and
`compose_walk.py`. Read the `shield_coverage` section of its `walk_audit.json`
for the exact offsets, scope, and per-frame proof.

### Current: isolated wrist correction, shield carry protected

The author rejected the combined follow-up below because it changed the shield
arm, board position and board angle. It must not be installed or used as a new
baseline. The original sword-kit walk remains the accepted gait reference.

`wrist_only/vanguard_walk_wrist_only.blend` is a separate, unapproved correction.
Only `hand_l` changes. At 65 half-frame samples, the shoulder, elbow, forearm,
other bone channels and shield world matrix match the original walk. The finger
poses and mesh stay untouched. The two carried shafts translate to the corrected
palm socket while retaining their original world angles; that translation needs
visual review. This candidate does not include the lowering or color changes.

The wrist-only intermediate subsequently failed the spare-shaft/leg clearance
check. Do not install that intermediate. The current complete review is
`wrist_only/lowered_javelins/vanguard_walk_lowered_javelins.blend`: it adds the
author's previously requested balanced top/bottom javelin overhang. Shaft B is
lowered 36.95 cm along its own axis and turned 8 degrees about its grip; shaft C
is lowered 37.40 cm and turned 4/16 degrees about its grip. Their lengths are
unchanged. These are equipment-only adjustments; the shield and all non-hand
body bone world matrices are still protected against the accepted original.

`check_wrist_only.py` reopens the saved scene and checks 65 half-frame samples.
It verifies the protected pose and shield, the anatomical left wrist, and both
shafts against body, legs, feet, lamellar coat/plates, helmet, sword and shield.
The complete lowered-spare candidate passes all 65 samples. Whole-model
collision coverage and universal anatomical validity are not claimed.

The team-red change is still pending separate review. This candidate retains
the original textures and materials, including their current pale-red preview.

Reproduce this isolated correction from the accepted walk:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/vanguard_walk_sword_r8_review.blend -Script art/vanguard/animation_review/wrist_only.py -Tag vanguard_wrist_only
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/wrist_only/vanguard_walk_wrist_only.blend -Script art/vanguard/animation_review/lower_spares.py -Tag vanguard_wrist_only_lower -ScriptArgs art/vanguard/animation_review/wrist_only/vanguard_walk_wrist_only.blend
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/wrist_only/lowered_javelins/vanguard_walk_lowered_javelins.blend -Script art/vanguard/animation_review/check_wrist_only.py -Tag vanguard_wrist_only_check -ScriptArgs art/vanguard/animation_review/wrist_only/lowered_javelins
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/wrist_only/lowered_javelins/vanguard_walk_lowered_javelins.blend -Script art/vanguard/animation_review/render_walk.py -Tag vanguard_wrist_only_render -ScriptArgs art/vanguard/animation_review/wrist_only/lowered_javelins
python art/vanguard/animation_review/compose_walk.py art/vanguard/animation_review/wrist_only/lowered_javelins
```

**Protected-pose rule:** a requested wrist correction must never silently become
a whole-arm solve. Shield world position and orientation are hard constraints.
Any requested equipment/color changes need separate reviewable candidates.

### Rejected historical follow-up: lowered spares, shield wrist, deeper red

The author accepted the walking motion, then requested balanced javelin
overhang, a correction to the curled shield wrist, and red that does not read
as pink. The combined candidate is
`shield_wrist/lowered_javelins/deeper_red/vanguard_walk_review.blend`.
Its `walk_audit.json` records the exact scene hash and checks. The original
walk and restored R8 model remain intact; this follow-up is rejected and not installed.

**Important anatomy correction:** the skeleton's left-hand bind points the
wrist-to-middle-knuckle line about 118 degrees away from the forearm. The
legacy `b2.wrist_bend(ctx, 'l')` reports zero for this bent bind. Never use
that number alone as proof of a natural wrist. `fix_shield_wrist.py` aligns
the true knuckle ray with the forearm, then solves the shoulder/elbow/forearm
around the carried shaft direction. The corrected anatomical wrist is within
two degrees through the walk. Finger rotations and all meshes are unchanged.
The shield stays parented to the forearm and the spares to the hand. An earlier
unrestricted hand orientation made the shafts too diagonal and was rejected.

`lower_spares.py` slides the shafts through their original grip centers and
permits small grip-centered turns for clearance. The final adjustments are
about 26 cm downward along each shaft, with an 8-degree pitch/turn on B and a
4-degree pitch on C. Their vertical overhang at the reference pose is about
23 cm both above and below the board. Their lengths are unchanged. Both
shafts clear the tested body, legs, feet, armor, helmet, shield and sword at all 65
half-frame samples. Recheck these mounts in every future action.

The corrected left palm is 8 cm farther forward, 2.5 cm outward and 1.5 cm
higher than the earlier grip. This moves the forearm-mounted board clear of
the stepping leg without changing the shield mesh or its mounting method.

`deepen_team_cloth.py` retains the native texture detail and roughness on
the team-colored cloth and shield surfaces. It lowers neutral texture
brightness by 8% and increases team tint from .76 to .94 to remove the white
mixture that was making red look pink. Brown cloth, metal and skin retain
their earlier materials. This is implemented in the 3D material textures,
not by painting rendered sprite masks.

**Export requirement:** the future Vanguard atlas must be packed with
`--team-mask-strength 0.94` and use these new neutral textures. The current
runtime/export setup still defaults to .76; changing preview sample textures
alone will not fix the installed game. Do not claim this review is deployed.

Historical commands for the rejected experiment (do not use for deployment):

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/vanguard_walk_sword_r8_review.blend -Script art/vanguard/animation_review/fix_shield_wrist.py -Tag vanguard_neutral_shield
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/shield_wrist/vanguard_walk_neutral_shield.blend -Script art/vanguard/animation_review/lower_spares.py -Tag vanguard_lower_spares_neutral -ScriptArgs art/vanguard/animation_review/shield_wrist/vanguard_walk_neutral_shield.blend
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/shield_wrist/lowered_javelins/vanguard_walk_lowered_javelins.blend -Script art/vanguard/animation_review/deepen_team_cloth.py -Tag vanguard_deeper_red -ScriptArgs art/vanguard/animation_review/shield_wrist/lowered_javelins/vanguard_walk_lowered_javelins.blend
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/shield_wrist/lowered_javelins/deeper_red/vanguard_walk_review.blend -Script art/vanguard/animation_review/check_walk.py -Tag vanguard_updated_walk_check -ScriptArgs art/vanguard/animation_review/shield_wrist/lowered_javelins/deeper_red
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/shield_wrist/lowered_javelins/deeper_red/vanguard_walk_review.blend -Script art/vanguard/animation_review/render_walk.py -Tag vanguard_updated_walk_render -ScriptArgs art/vanguard/animation_review/shield_wrist/lowered_javelins/deeper_red
python art/vanguard/animation_review/compose_walk.py art/vanguard/animation_review/shield_wrist/lowered_javelins/deeper_red
```

The combined candidate's render includes `shield_grip_01.png` and a diagnostic
`shield_grip_uncovered_01.png` with only the board hidden, so the actual wrist
and original fingers can be inspected. These diagnostic visibility changes
are not saved into the candidate.

`vanguard_walk_sword_r8_review.blend` uses the immutable restored R8 model,
including the old war helmet and padded coif. All geometry, materials and
attachment mounts are preserved. The motion source is `Vanguard_Walk_Sword`
from `Vanguard_Actions.blend`, which derives from the shared Hoplite
`Byzantine_Walk_Carry` (itself based on the CC0 Quaternius upright walk).
The shared legs, pelvis and spine play as a full-body clip; the corrected R8
carry arms and head replace the old gait's arm/head channels.

The resting sword clipped the forward-moving leg. A whole-arm solve moves the
palm 45 mm outward, 30 mm forward and 25 mm upward, keeping the wrist neutral,
the elbow hinge aligned and the original mitten fingers untouched. This is a
walk-specific carry, not a change to the reviewed relaxed idle. No model mesh
is warped or moved to hide a collision.

The review loops 32 unique phases in approximately 1.33 seconds (24 fps),
with frame 33 closing onto frame 1. This is review playback, **not a confirmed
game movement speed or engine timing**. The inherited sole interpolation goes
about 1.5 mm below the reference ground at its lowest half-frame; this is
recorded rather than described as a perfect grounding check.

- `walk_review.gif`: full loop, front, sword side and game angle.
- `walk_facings.png`: eight facing stills at phase 9.
- `walk_audit.json`: source hashes, mesh preservation, grip checks and saved-scene
  half-frame checks. Read `saved_scene_checks.scope` for the limits of collision testing.
- `render_receipt.json`: exact scene hash and all 104 rendered frames.

## Historical R8 sequence (superseded)

For current requirements and review status, use [GAME_STATE_CHECKLIST.md](GAME_STATE_CHECKLIST.md)
and CURRENT_REVIEW.json. The table below describes the older R8 checkpoint; do not use it
as today's remaining-work list.

| Motion | Current state | Next review requirement |
|---|---|---|
| Sword relaxed idle | R8 equipment preserved; closer right carry proposed | Review new carry loop |
| Sword walk | Gait and R4 shield coverage accepted; closer right carry proposed | Review new carry, preserve left kit |
| Javelin walk, kits 1/2/3 | Older drafts | Carry upright weapon; palm grip and spare clearance with R8 gear |
| Sword/javelin jog | Older drafts | Smooth grounded stride, carry pose, actual carrier timing |
| Dig/fill moat | Existing Hoplite B3 source | Re-render with R8 gear; back shield/scabbard and shovel checks |
| Ladder up/down and falling | Existing shared drafts | Back gear, hands/rungs, loop rise and landings |
| Alert idle, both kits | Older drafts | Ready stance; all facings; no inherited elbow/wrist problem |
| Javelin relaxed idle/spin | Older drafts | Natural grip and spare shafts through full loop |
| Sword glance/practice swing | Older drafts | Adapt corrected R8 arm before review |
| Sword thrust and slash | Older full-body drafts | Reach, recovery, shield, elbow/wrist and blade clearance |
| Javelin throw, kits 1/2/3 | Older full-body draft | Draw/release/recovery with corrected gear; projectile timing |
| Arrow/back/forward deaths, all kits | Older Hoplite B3-based drafts | Armor/ground, released gear, arrow scale, body/blood and transitions |
| Victory/cheer | Old carrier loop is not a separate reviewed cheer | Inspect action/runtime support; prepare distinct review if needed |

The Hoplite's walk and dig are author-approved references. Do not rebuild them.
The rejected Russian helmet must not return. Keep source hashes in each new
candidate and never overwrite the approved R8 scene or regenerate runtime
atlases until the corresponding art review is accepted.

## Reproduce (headless, repository root)

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/relaxed_sword_candidate/r8/vanguard_sword_rest_r8.blend -Script art/vanguard/animation_review/build_walk.py -Tag vanguard_walk_r8_review
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/vanguard_walk_sword_r8_review.blend -Script art/vanguard/animation_review/check_walk.py -Tag vanguard_walk_r8_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/vanguard/animation_review/vanguard_walk_sword_r8_review.blend -Script art/vanguard/animation_review/render_walk.py -Tag vanguard_walk_r8_render
python art/vanguard/animation_review/compose_walk.py
```

Run serially. Render changes are not saved into the candidate. `compose_walk.py`
only lays out real Blender render pixels using Pillow. Downloaded meshes and
raw frame directories stay ignored; preserve the local scene alongside its
hash if sharing this review with the collaborator.

## Current sword carry correction, 2026-09-30

R1 was rejected for the front upper-arm/forearm shape and reported red hand flicker. R2/R3 neutral-wrist probes failed walking blade clearance. R5 retains the complete-arm R4 replacement and adds a bounded 1 cm right cuff retraction; fingers, original grip, accepted shield and javelins remain intact. See [the R5 review notes](right_arm_carry_r5/README.md) and CURRENT_REVIEW.json for saved hashes and check scope. Numerical results are not author approval. Do not install or export this candidate yet.

## Forward carry follow-up

Author correction: R5 still points down too much. The current pending replacement is [R7](right_arm_carry_r7/README.md), using a smaller elbow lift and explicit hand pitch to put the tip forward while keeping the hand lower. R6's elbow-only trial raised the hand too much and was superseded internally. Geometry, fingers, left equipment and cuff fitting remain protected; all candidates are private review, not exports. Read CURRENT_REVIEW.json for the current scene/hash.
