# Byzantine spearman animation handoff

The shared spearman is an art assembly, not yet a game unit. Its saved `.blend`
contains three unit-specific actions: `Byzantine_Spear_Guard_Idle` (frames 0–60),
`Byzantine_Walk_Carry` (frames 0–32), and
`Byzantine_Spear_Underarm_Thrust` (frames 0–36). The guard idle takes restrained
relative motion from `Idle_Loop_Shared_Soldier`; frame 16 is the saved standing
pose and frames 0 and 60 close the loop. The builder derives the carry walk
from `Walk_Loop_Shared_Upright`: pelvis and legs follow the
shared walk, the full `spine_01` subtree holds the spear-and-shield carry pose,
and the right forearm raises its hand and spear together by about 5 cm. The
standing pose remains the saved default. Run `validate_saved.py` after edits;
it checks all 61 idle and 33 walk frames for spear-ground clearance and
shield/arm separation. It also checks that the original right finger pose is
preserved throughout idle, walk and thrust.

The first attack is a low underarm jab built by [`spear_thrust.py`](spear_thrust.py),
not a retargeted donor action. The right hand moves outward while the spear is
upright, then pitches the shaft forward before a roughly 17 cm tip advance.
The same path returns the spear to the saved standing pose; the left shield
arm stays in its guard. The spear remains rigidly attached to `hand_r`. The
shaft-to-wrist-head distance is about 4.5 cm in the standing pose; this is not
the distance to the fingertips. The standing grip is led by a 30-degree elbow
swing; the wrist stays in place, the hand inherits the forearm orientation,
and all individual finger poses are unchanged. The
spear moves 15 mm left from its first placement to meet the source fist.
Validation checks all 37 keyed frames and 36 half-frame positions for
intersections with the padded sleeves, body, cuirass, and shield, plus
shield-board/band contacts with
the left sleeve and arm. The butt stays at least 14 mm above the review ground.
Frames 0 and 36 match exactly. Review `review/thrust_f12_three_quarter.png`
for windup, `review/thrust_f17_three_quarter.png` for peak jab, and
`review/thrust_f21_three_quarter.png` for recoil. This is a first animation
proof. The pale spearhead and modest tip travel may need sprite-scale polish;
no game-ready sprite atlas or in-game import is claimed.

The grip close-ups are `review/spear_grip_front_detail.png`,
`review/spear_grip_oblique_detail.png`, and
`review/spear_grip_opposite_detail.png`. They show the original closed fist
near the shaft after the elbow adjustment and small spear shift, but **do not
establish a valid grasp**: the shaft enters the hand at its wrist-side base. An
earlier attempt to rotate individual finger bones warped the hand; rotating
the forearm in place also stretched its skinned fingers and palm. Both were
rejected. Keep the original finger pose. The shaft and some interior hand
surfaces still overlap in an extreme close-up; a final fitting pass may be
needed for a collision-clean model.

The [V2 walk grip audit](candidates/ual2_walk/README.md#longer-playback-and-spear-grip-audit)
confirms that this overlap is inherited from the approved carry pose. Its
skin-weight labels cannot distinguish wrist-region penetration from other
hand contact. The root placement uses the `hand_r` bone head at the wrist and
a fixed offset, rather than fitting the spear to a palm grip. Small shaft
offsets and a wrist-target trial did not solve the visual defect. The next
pass needs a separately authored fixed hand grip and palm-space socket around
the actual shaft, reviewed from both sides before any animation is changed.

Frames 0 and 32 have identical bone poses and deformed equipment/garment
positions. The inherited shared walk changes leg speed rather sharply at the
loop boundary, so animation polish should ease that timing while preserving
the closed pose and planted-foot positions. The current action is a useful
carry walk, not a final polished gait.

The source animation library is
`../../shared_humanoid/assets/UAL1_Standard.glb`. It does not contain a
ready-made spear-and-shield attack. A temporary headless overarm experiment
found that a direct transition cut through the right padded forearm. A routed
raised-hand attack cleared the geometry but put the spear across the face and
read as a sideways sweep at sprite scale. Those versions were not added to
the saved `.blend`; the simpler underarm path provides a readable first jab.

| Candidate action | Range | Useful motion | Work still needed |
| --- | --- | --- | --- |
| `Punch_Cross` | 0–24 | Right-hand forward reach studied for an overarm thrust | The donor snaps to full extension and direct spear retargeting clips the right forearm; not used in the saved action |
| `Idle_Torch_Loop` | 0–30.4 | Possible subtle raised-left-arm guard motion | Refit hand grip and keep shield face forward |
| `Death01` | 0–57.6 | Backward fall to a prone pose | Retarget to shared rig, settle spear and shield, check garment and ground contacts |
| `Hit_Chest`, `Hit_Head` | 0–8, 0–10.4 | Short impact reactions | Keep props attached without intersection |

A headless `Death01` retarget produced a readable backward body fall, but the
equipped result is not usable. Impact begins around frames 24–30; the spear
crosses the ground at frame 25 and reaches 1.53 m below it at worst. By frame
58 the spear remains about 1.04 m below ground, the shield board and boots are
about 0.16 m below, and the shield intersects the torso and arm. The fitted
forearm band starts cutting through the arm by frame 5. A real death action
needs deliberate spear/shield release and settling before impact, death-specific
arm poses, and correction of the prone legs and tunic; the raw donor should not
be added to the saved asset.

The current left forearm band secures the shield visually and clears the arm,
but the left fist does not yet close on the narrow rear grip. Fix the grip and
verify it through idle/walk before using a shield-heavy attack pose. Keep
experiments in a separate derived file until the full action passes frame-by-
frame geometry and visual review. The underarm attack now passes this first
geometry review, while death, sprite export, and game import remain open.

A headless grip probe tested hand rotation, small forearm moves, and replacement
leather handles. Hand rotation hid or distorted the closed fist; a close-fitting
handle looked like a clip around it, and compact support bars either crossed
the hand or vanished behind it. The saved clean forearm-band attachment is
preferable until the fist pose and handle can be redesigned together. Do not
repeat those isolated pose/handle adjustments as if they were a finished grip.

## UAL2 continuation

The official free UAL2 Standard file and its CC0 license are recorded in the
[shared body's UAL2 inventory](../../shared_humanoid/UAL2_SOURCE.md). Its 65-bone
animation rig matches UAL1 exactly, so the existing name/rest-pose retargeting
method applies. The separate [carry-walk candidates](candidates/ual2_walk/README.md)
compare a complete UAL2 gait with a UAL1 lower-body/UAL2 upper-body blend. The
recommended V2 candidate corrects heel/toe ground penetration and passes
equipment clearance, but is still isolated for visual QA; the old horizontal
heel-strike timing hitch remains. No approved action was replaced.

For a later active shield block, UAL2 Standard `Shield_OneShot` is the best
library donor found so far: its frames 0–20 full-body motion raises the left arm
across the chest and returns. The file contains no actual shield or weapon
mesh, so fit the oval shield and upright spear on our equipped model, preserving
guard entry/exit and checking all facings. Do not create the block or another
combat action before the user describes the intended movement. The current
guard idle remains the approved idle; UAL2 `Idle_Shield_Loop` is not needed as
a replacement.
