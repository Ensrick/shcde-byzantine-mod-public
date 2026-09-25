# Shared-body spearman art preview

`shared_spearman.blend` is a **derived art preview**. Its 65-bone body,
tunic, trousers, boots and soldier stance come from
[`../../shared_humanoid/shared_humanoid.blend`](../../shared_humanoid/shared_humanoid.blend).
The spear, shield and helmet are the project-authored meshes from
[`../hoplite.blend`](../hoplite.blend). The builder changes the arms into a
standing carry pose and bone-parents the spear to `hand_r`, shield to
`lowerarm_l`, and helmet to `Head`. It leaves the trousers, boots and leg pose
as saved in the shared source.

The right hand holds the 2.86 m spear upright, with its butt just above the
ground. [`hand_grip.py`](hand_grip.py) swings the elbow 30 degrees around the
shoulder-to-wrist axis while keeping the wrist in place. The hand follows the
forearm without rotating any individual finger. Moving the spear 15 mm left
brings its shaft into the source fist. The builder checks that the evaluated
finger and palm meshes stretch less than 2 percent. The
imported helmet is refitted on this derived model by
[`helmet_fit.py`](helmet_fit.py): its bowl is narrower and less swollen, its
point is slightly lower, and its cheek mail is shorter and closer to the face.
The rear mail remains long enough to cover the nape. The brow leaves the eyes
visible. The left forearm is turned behind the tall red shield; its forward
placement keeps the hand and sleeve from breaking through the painted face.
The shield follows the forearm bone. Its source broad rear bar is removed from
this derived copy because it cut through the padded sleeve; the narrow hand
grip remains. A fitted 30 mm leather band and two iron rivets connect its back
to the padded sleeve, with about 7 mm of clearance. The board and band have no
mesh intersections with the left sleeve or arm in this saved stance. The
original open hand is kept. The fist does not yet close around the surviving
narrow grip; the forearm band is the secure visual attachment in this preview.
A final grip pose needs a joint hand-and-handle adjustment during animation
work.

The `Byzantine_Spear_Guard_Idle` action adds a restrained breathing and guard
sway. Its frame 16 matches the saved standing pose, frames 0 and 60 close the
loop, and all 61 frames keep the shield and spear clear. The
`Byzantine_Walk_Carry` action moves the legs while holding the upper body
in this carry pose. A small lift at the right elbow raises both hand and spear
so the butt clears the ground throughout its 33 frames. Every frame is checked
for shield board/band clearance from the sleeve and arm. The separate
`Byzantine_Spear_Underarm_Thrust` action adds a first spear attack: the right
hand stages outward, pitches the spear, jabs forward, recoils, and returns to
the saved standing pose over frames 0–36. The left arm keeps its normal shield
guard. The spear tip advances about 17 cm during the jab. All 37 frames and
their 36 half-frame intervals are checked for spear, sleeve, armor, body, and
shield intersections. This is an animation proof, not a game-ready sprite set;
death, hit, and block actions remain to be made.

The [animation handoff](ANIMATION_NOTES.md) records the tested donor actions,
the attack's limits, and the remaining grip and death work.
The [animation authoring guide](ANIMATION_AUTHORING_GUIDE.md) defines how to
describe and validate whole-body movement before another action is made.

| Saved action | Full-body source | Adaptation and status |
| --- | --- | --- |
| `Byzantine_Spear_Guard_Idle` | UAL1 Standard `Idle_Loop`, retargeted as `Idle_Loop_Shared_Soldier` | Subtle whole-body motion is transferred around the equipped guard pose; collision-checked art proof. |
| `Byzantine_Walk_Carry` | UAL1 Standard `Walk_Loop`, retargeted as `Walk_Loop_Shared_Upright` | Pelvis and legs follow the donor, while the torso carries spear and shield; loop timing still needs polish. |
| `Byzantine_Spear_Underarm_Thrust` | No full-body donor; project-authored weapon-path test | Only the spear arm moves. Preserve as a proof, but rebuild from a suitable full-body clip before accepting it as a finished attack. |

The original donor file is `../../shared_humanoid/assets/UAL1_Standard.glb`.
The [UAL2 Standard source](../../shared_humanoid/UAL2_SOURCE.md) has since been
added and checked: its 65-bone animation rig exactly matches UAL1's, so it can
use the same retarget mapping to this Peasant body.
The separate [UAL2 carry-walk study](candidates/ual2_walk/README.md) adds
natural upper-body motion and corrects heel/toe ground contact in its V2
candidate. It is available for visual QA; the approved walk in this `.blend`
has not been replaced.

The saved file opens on the standing pose. To play an action in Blender, select
`Shared_Humanoid_CC0_Rig` and choose it in the Action Editor. The guard idle
uses frames 0–60; the walk uses 0–32, and the thrust uses 0–36. The builder creates the walk from the
shared upright walk while holding the spine and shield arm in the carry pose;
the right forearm lift is keyed with the hand and spear, so the shaft does not
slide through the grip.

Both arms now have dark quilted padded sleeves from beneath the white shoulder
caps to the wrists. They use the Hoplite's original quilt texture with a dark
tint, are weighted to the shared rig's upper arm, forearm and hand bones, and
leave the existing hands and lower body meshes unchanged. The sleeve meshes
are built in `add_clothing_layers`. The local [`armor_module.py`](armor_module.py)
fits the Hoplite's quilted cuirass to the shared torso and applies its brown
padded-linen texture to the upper tunic. The original white tunic skirt, its
second visible hem layer, belt and rectangular buckle remain visible. A small
mail throat bib covers the helmet aventail's open face area. It spans only the
front 96 degrees, leaving a four-degree clearance at either side before the
helmet's side and rear mail begins.

The [mail slit liner](mail_slit_liner.py) reuses the Hoplite's chainmail
material on a small skinned panel visible between the cream front skirt edges.
The source Hoplite mail skirt and mail sleeves were not fitted because they
would cover the approved two-layer tunic and wrist-length padded sleeves. The
liner clears the body, cuirass, and legs in standing and every carry-walk,
guard-idle, and spear-thrust frame.

## Rebuild and inspect

Run from the repository root with Blender 4.4:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/shared_spearman/build_shared_spearman.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/shared_spearman.blend --python art/hoplite/shared_spearman/validate_saved.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/shared_spearman.blend --python art/hoplite/shared_spearman/render_thrust_preview.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/shared_spearman.blend --python art/hoplite/shared_spearman/render_thrust_preview.py -- --action idle
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/shared_spearman.blend --python art/hoplite/shared_spearman/render_thrust_preview.py -- --action walk
```

The first command writes this directory's `.blend` and `review/front.png`,
`review/three_quarter.png`, `review/side.png`, `review/back.png`, a shield-and-spear-hidden
`review/armor_detail.png`, front, three-quarter and rear `review/helmet_*_detail.png`
close-ups, three `review/spear_grip_*_detail.png` views, a rear close-up
`review/shield_strap_rear.png`, and
a gear-hidden `review/sleeve_bend.png` check, walk frames 8 and 20, guard
idle frames 0, 16, and 45, and thrust windup, peak, and recoil frames 12, 17,
and 21. The second reopens the saved
file and checks the equipment bone parents, packed image textures, preview
files, fitted nonintersecting shield board and band, skinned sleeves and torso armor,
the standing spear grip and its retained finger pose in all three actions,
unchanged source hand geometry, white skirt and buckle, lower-body mesh
geometry and standing leg pose, all 33 frames of the carry walk, and the
front mail panel in standing, walking, all 61 guard-idle frames, and all 37
thrust frames. The thrust validator also checks the 36 half-frame positions
between its keyed frames for prop and garment collisions. The
build script opens the two parent scenes as inputs and saves only here.
The three preview commands load the saved scene and write
`review/thrust_preview_30fps.mp4` (111 frames, 3.7 seconds),
`review/guard_idle_preview_30fps.mp4` (183 frames, 6.1 seconds), and
`review/walk_carry_preview_30fps.mp4` (99 frames, 3.3 seconds). Each plays its
action three times at 30 fps in H.264 at 720 × 880. Blender's video editor
repeats a temporary single-pass render without modifying the `.blend` file.

## Asset provenance

The base body, outfit and source idle come from Quaternius free Standard assets
whose embedded license files in `../../shared_humanoid/assets/` identify them
as **CC0 1.0 Universal**. The spear, shield, helmet and their textures come
from the project-authored Hoplite scripts; the fitted band is generated here.
They are not parts of the game
Man-at-Arms mesh or texture. See the [shared body](../../shared_humanoid/README.md)
and [Hoplite](../README.md) source notes for details.
