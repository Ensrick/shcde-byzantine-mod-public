# Shared humanoid animation authoring guide

This guide is for the current Byzantine spearman and later units built on the
same humanoid. Preserve the saved standing model, idle, walk, and thrust as
reviewed starting material. The current thrust is only a weapon-path proof;
before treating it as a finished attack, rebuild its movement from a full-body
donor clip. Do not create another attack until its movement has been described
and reviewed. Build and inspect with headless Blender; do not launch the game
for art iteration.

## Animation library and model fit

Use Quaternius [Universal Animation Library 1](https://quaternius.com/packs/universalanimationlibrary.html)
and [Universal Animation Library 2](https://quaternius.com/packs/universalanimationlibrary2.html)
as candidate CC0 full-body sources. The included UAL1 Standard file has the
same 65 bone **names and parent relationships** as the Peasant outfit rig, but
64 of 65 rest transforms differ.
Assigning its actions directly distorts the shoulders. The shared-body builder
therefore copies sampled local rotations and pelvis motion onto the Peasant rig
while retaining its rest positions. Keep that retarget-and-bake step and verify
each action on the equipped unit; matching names are not a finished animation.
The locally downloaded UAL2 Standard skeleton has the same 65 bone names,
parents, and rest transforms as UAL1 Standard. The UAL1-to-Peasant mapping can
therefore be reused for UAL2, followed by the same equipped-model checks. The
[UAL2 source inventory](../../shared_humanoid/UAL2_SOURCE.md) records the exact
43 clips in the free Standard file and their asset provenance.

Start each new action with a complete donor motion. Retarget the entire clip,
then make non-destructive, localized adjustments to its body mechanics, timing,
equipment paths, and contact points; keep the source clip unchanged.
Do not construct a new attack by posing only one bone or one limb. If neither
library has a suitable spear, javelin, shield-block, or rider motion, adapt the
nearest full-body clip or use a filmed reference from the author. Record the
exact donor action and any reference footage in the [art README](README.md).
Future common bodies should favor mitten-shaped hands without articulated
finger bones. The current approved 65-bone Peasant rig *does* contain finger
bones; leave those bones and the weighted hands intact in this model.

## Name the anatomy before moving it

[`anatomy_map.json`](anatomy_map.json) gives human-readable roles to the
existing deform bones and equipment. The builder uses it to create Bone
Collections in the **derived** `shared_spearman.blend`. The imported source
bone names, hierarchy, skin weights, and source meshes must remain unchanged:
the current actions, weight groups, prop parenting, and validators use those
exact names. Collections make the anatomy selectable and visible by region;
they do not alter deformation or supply animation controls by themselves.

For movement descriptions, use the character's own right and left. In this
rig, up is world +Z, the character faces approximately world -Y, and the
weapon arm is on the character's right (world -X in the standing pose).
Describe a camera view explicitly when using words such as "clockwise" or
"toward camera." Distinguish a joint position from a joint rotation: an elbow
target determines the arm's bend, while a hand orientation determines the
grip and weapon angle.

The existing thrust demonstrates why this map matters. Its
[`spear_thrust.py`](spear_thrust.py) resets the rig to the standing pose each
frame and then solves only the right upper arm, forearm, and hand. The spear
moves, but hips, legs, torso, head, and shield arm do not participate. It is a
collision-checked proof of one weapon path, not a finished whole-body attack.

## Brief for a new action

Record the following before changing keyframes. A plain-language description
is welcome; translate it into this structure with the user before animating.

| Field | What to specify |
| --- | --- |
| Purpose | Thrust, block, hit reaction, death, idle variation, or transition; what should read at sprite size? |
| Donor clip and references | Exact UAL file and action; legally usable front and side footage, sketches, or specific approved game frames; record source and viewpoint. |
| Starting pose | Exact saved pose or pose asset, weapon hand, shield position, lead leg, and facing. |
| Contacts | Which foot is planted, which may step, grip point on the spear, and whether shield contacts the body or an opponent. |
| Phases | Ready, load, drive, extension/impact, recovery, settle; give frame ranges and the visible change in each. |
| Body map per phase | Pelvis/weight shift; each hip, knee, ankle and foot; chest/spine; clavicle/shoulder; elbow; wrist/grip; shield arm; head/gaze; spear tip and butt. |
| Timing | Total frames, peak speed, held impact frames, return timing, and whether the action loops or blends into another action. |
| Limits | Required silhouette, maximum foot travel, hand-to-spear stability, allowed body lean, shield clearance, and any protected bones or mesh. |

The user can describe, for example, "rear foot stays planted, hips begin to
drive forward before the chest follows, shield remains between the fighter
and target, and the spear hand extends last." That says more about the action
than an isolated spear-tip destination. The precise sequence for a Byzantine
spear-and-shield move must come from the user's direction and suitable motion
reference; a fencing lunge is only a broad analogy for coordinated movement.

## Build one reviewed phase at a time

1. Save the current approved `.blend` and actions. Create a new, separately
   named action; do not edit approved actions in place. Import the chosen
   complete donor clip on a separate rig and retarget its full-body motion.
2. Block a few whole-body key poses from the retargeted clip and the brief.
   Adjust planted feet, center-of-mass/pelvis movement, and chest orientation
   together. Then refine the shoulder girdle, elbow bend, hand path, shield
   arm, and head while keeping the spear grip fixed in the hand.
3. Render front, side, back, and game-camera views of each blocked phase. Get
   the silhouette and timing approved before adding in-betweens. A pose asset
   may eventually store each approved one-frame key pose.
4. Interpolate and retime while checking the feet, pelvis, weapon tip, and
   shield paths. Avoid sudden angle changes, foot sliding, wrist pops, and
   abrupt prop reorientation.
5. Run the existing saved-file validation and expand it for the new action:
   foot contact and sliding, joint-angle ranges, spear-hand transform, body/
   equipment intersections at frames and half-frames, mesh edge strain, start/
   end continuity, and any exact contact constraints from the brief.
6. Inspect animation playback at normal speed and render all eight game
   facings at final sprite size. A numerical pass establishes mechanical
   consistency; a human review decides whether the action reads as natural
   and fits the unit.

When no donor clip covers the move, start with roughly three to five whole-body
target poses: planted feet, pelvis and chest targets, weapon-hand path, shield
orientation, and head direction. Solve joint chains and balance from those
targets, then add recovery and follow-through. This is an authoring plan, not
an implemented solver in the current scripts; the user will describe each
missing action before its first prototype.

Do not add permanent IK constraints or replace the weighted skeleton as part
of an action experiment. Non-deforming wrist, elbow-pole, foot, shield, and
spear-tip targets could be introduced later on a duplicate as an authoring
control layer. Their evaluated result would still be baked onto this rig and
checked against the approved source geometry.

## Research that informs this workflow

- [Blender Bone Collections](https://docs.blender.org/manual/en/4.4/animation/armatures/properties/bone_collections.html)
  support named, nested groups without changing deform-bone names.
- [Blender's Pose Library](https://docs.blender.org/manual/en/4.4/animation/armatures/posing/editing/pose_library.html)
  stores one-frame pose assets, useful for reviewed guard, windup, contact,
  and recovery poses.
- [Blender Studio CloudRig](https://studio.blender.org/tools/addons/cloudrig/introduction)
  separates a metarig from animator controls and organizes bones; it is a
  design reference, not a drop-in replacement for this weighted rig.
- [Animato](https://github.com/otdnnc/Animato) is a close AI-assisted Blender
  precedent: it supplies the model with skeleton names, parents, axes, units,
  and existing animation before requesting `bpy` code. Its published process
  does not establish that generated motion is anatomically convincing.
- [Iterative Motion Editing with Natural Language](https://arxiv.org/abs/2312.11538)
  studies localized edits to an existing motion using kinematic operators and
  constrained motion generation. It supports the clip-first design, but its
  research implementation is not a drop-in Blender add-on for this project.
- This [fencing lunge kinematic-chain study](https://ojs.ub.uni-konstanz.de/cpa/article/view/6606)
  shows why leg-joint sequencing matters in a weapon lunge. Applying its
  specific timing to a spear-and-shield fighter would be an inference, so use
  direct reference and the user's action brief instead.
