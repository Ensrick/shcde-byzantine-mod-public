# Animation playbook for the shared humanoid

> **Status:** researched method with one isolated, unequipped walk pilot, 2026-09-25. The helper
> self-test passes, and the walk pilot retargets a donor, layers a posture, corrects a planted-foot
> contact, bakes and renders all eight facings. Its body-velocity seam remains above the starting
> target, so it is not approved for production. No spear, shield, grip, combat action or game export
> has completed the pipeline; the donor catalogue and equipped-unit controls remain to be built.
> This file covers **how** to animate. What each
> unit is, wears and does stays in [`DESIGN.md`](../DESIGN.md). The author's live instructions come
> first, then DESIGN.md, then this playbook.
>
> **Readers:** Sol, or any agent animating in this repo, reads all of it before starting a new
> action. The author mainly needs [section 3](#3-how-the-author-describes-a-move).
>
> **Other docs:** [`hoplite/shared_spearman/ANIMATION_AUTHORING_GUIDE.md`](hoplite/shared_spearman/ANIMATION_AUTHORING_GUIDE.md)
> remains the spearman's detailed brief and phase checklist, and
> [`ANIMATION_NOTES.md`](hoplite/shared_spearman/ANIMATION_NOTES.md) remains its handoff log. This
> playbook is the method used across all units. Where a unit's own file is more specific, that
> file wins for that unit until the author says otherwise.
>
> **Process (2026-09-28):** [`ART_PROCESS.md`](ART_PROCESS.md) sets the order of work and the
> review gates: review every change in 3D clips before any sprite render. Where it differs from
> [3.5](#35-review-rounds) or [5.8](#58-review-renders), ART_PROCESS.md wins.

## 1. The rule that fixes "robotic"

**Motion comes from a whole-body source. Sol edits motion; it never builds a move one joint at a
time from a description.**

Words from the author are for **choosing** a source and **editing** it, never for generating motion.
The evidence:

- **The research systems that work don't let a language model write joint rotations:**
  - Re²MoGen (arXiv [2604.17807](https://arxiv.org/abs/2604.17807), 2026) has the model plan only the
    pelvis, wrists and ankles as a few keyframes. A learned pose model fills in the body, a motion
    model fills the frames between, and a physics stage removes foot sliding and ground penetration.
  - Goel et al., *Iterative Motion Editing with Natural Language* (SIGGRAPH 2024,
    [arXiv 2312.11538](https://arxiv.org/abs/2312.11538)) has the model call a small set of edit
    operations on an existing motion instead of generating one.
- **Language models understand movement in general, not in detail.** Li et al. (EMNLP 2025
  Findings, [arXiv 2505.21531](https://arxiv.org/abs/2505.21531)) found them "strong at
  interpreting high-level body movements" but struggling "with precise body part positioning" and
  with multi-step movements.
- **Our own proofs show the same pattern** ([section 2](#2-why-the-current-motion-reads-as-robotic)).

**Before starting any new action, Sol answers five questions in the action's notes:**

1. Which game slot does it fill, how many frames does it have, and on which frame does the hit land?
2. What is the whole-body source ([section 4](#4-where-motion-comes-from))?
3. Which body regions get offsets, and how much of the donor's motion does each keep?
4. What are the contacts (planted feet, grips, the ground)?
5. What must read at sprite size?

## 2. Why the current motion reads as robotic

These actions were deliberate proofs, and each one did its job. The same techniques must not
become the method for finished animations.

| What you see | Where it comes from | Fix |
|---|---|---|
| Only the arm moves in the thrust | `spear_thrust.py:121-128` resets every bone to the standing pose on each frame, then solves only the right upper arm, forearm and hand | Start from a whole-body donor clip and animate weapon-first (sections [5.3](#53-layer-offsets-onto-the-donor-dont-overwrite-it) and [5.4](#54-weapons-shields-and-other-props)) |
| The legs walk under a frozen torso | `walk_carry.py:84-86` copies the standing pose onto the whole `spine_01` subtree on every frame | Keep a share of the donor's upper-body sway, layered as an offset on top of the carry pose ([5.3](#53-layer-offsets-onto-the-donor-dont-overwrite-it)). Sol's mixed walk candidates already do this (`hoplite/shared_spearman/candidates/ual2_walk/`, V2 recommended for review) |
| Joints start and stop together | Every phase of the thrust uses the same smoothstep ease (`spear_thrust.py:23-25, 84-101`), and nothing leads or lags | Stagger joints from hips to hand, add anticipation and overshoot, vary the easing ([5.5](#55-polish-passes)) |
| The hand and fingers warp | Rotating finger bones or twisting a skinned forearm (`ANIMATION_NOTES.md:40-45`) | Never key finger bones; use fixed grip poses; give future bodies mitten hands ([5.4](#54-weapons-shields-and-other-props)) |
| Raw library actions distort the shoulders | UAL rest transforms differ from the Peasant rig in 64 of 65 bones (`ANIMATION_AUTHORING_GUIDE.md:15-19`) | Check rest orientations and retarget in world space ([5.2](#52-retarget-library-motion-onto-our-rig)) |
| Props go through the ground in a death | Raw `Death01` with spear and shield still attached to the bones (`ANIMATION_NOTES.md:68-76`) | Release props before impact, clamp to the ground, pose the landing ([5.4](#54-weapons-shields-and-other-props)) |
| A hitch at the walk loop | The donor crosses a foot-contact transition at the seam; the V1 pilot also slides the planted right toe 32.6 mm in one frame | Label contact phases, correct planted-marker drift, then review the body seam at speed ([walk pilot](shared_humanoid/candidates/playbook_walk_pilot/v2/README.md)) |

## 3. How the author describes a move

The author never gives joint angles, frame numbers or bone names. There are four ways to say what
a move should be. Use the lightest one that works.

### 3.1 Pick a starting clip

Sol keeps a **donor catalogue**: every action from the two Quaternius libraries, rendered on our
shared body, so the author can point at one.

- **Where:** `art/shared_humanoid/review/donor_catalog/`. One image per clip, plus `index.md`
  listing every clip with its thumbnail, frame count, and whether it loops.
- **Each image:** 8 evenly spaced frames in a row from the three-quarter view, about 256 px tall.
  Below that, the same frames from the game camera at real sprite height, enlarged 3x without
  smoothing so the pixels stay visible. Label each image with the clip name and source library.
- **Retarget:** a quick retarget is fine, because the catalogue is only for choosing.

The author's reply can be as short as: *"Hoplite attack: start from `Punch_Jab`, but with the spear."*

### 3.2 Fill in a brief card

Copy this card into chat or into the unit's notes. Plain language is fine. Sol turns it into the
detailed phase table in the spearman guide and reads it back before building anything.

```text
Unit and animation:   Hoplite - attack
Start from:           UAL1 Punch_Jab   (or: my video hoplite_thrust_01.mp4, 0:02-0:05)
Must read in game:    the spear tip clearly jabs toward the enemy; the shield stays in front
Phases (one line each):
  1. Ready     - shield up, spear level at the hip
  2. Wind-up   - draw the spear back a little, weight settles on the back foot
  3. Strike    - small step with the left foot, fast jab, arm nearly straight
  4. Recover   - pull back to ready
Must not:             spear through the ground; shield swinging away from the front
Loops?                no, it returns to Ready
```

### 3.3 Change a move with edit words

After a first version exists, answer with **edit words** that name a phase and a body part. Each
one maps to a single operation Sol can run and undo, so every change is exact.

| Say | Meaning | What Sol does |
|---|---|---|
| **bigger / smaller** *[part]* in *[phase]* | Exaggerate or calm the motion | Scales that part's movement away from its pose at the start of the phase |
| **faster / slower** *[phase]* | Change speed | Retimes only that phase; contacts stay planted |
| **hold** *[phase]* for a moment | Linger on a pose | Adds 1-3 held frames at the end of the phase |
| **earlier / later** *[part]* | Change the order parts move in | Shifts that chain's timing by 1-2 frames |
| **lean** forward / back / left / right | Change the upper-body angle | Adds an offset to the spine and pelvis, spread over the spine bones |
| **step** with the left / right foot | Add or move a step | Moves that foot's target; the foot stays planted before and after |
| **raise / lower** *[hand, weapon, shield]* | Move an end point | Moves that hand's target; the arm follows by IK |
| **turn** *[hips, chest, head]* toward / away | Twist | Adds a twist offset to that region |
| **keep** *[part]* **still** | Freeze one region | Holds that region at its current pose for the phase |
| **more weight on** *[foot]* | Shift balance | Moves the pelvis over that foot |
| **blend into** *[clip]* at *[phase]* | Swap the ending | Crossfades into another clip over 3-6 frames |
| **mirror** | Swap sides | Mirrors the action left to right (only for units without a fixed weapon side) |

The phase names are the same for every attack: **ready, wind-up, strike, hit, follow-through,
recover**. Loops such as walk and idle use **contact, passing, up, down** for the steps, and
**in, out** for breathing.

**Point at moments, not frames.** "When the spear is furthest forward", "as the left foot lands" and
"at the top of the swing" are exact, and they survive retiming. Sol finds these moments in the
motion itself (a hand at its furthest point, a foot at its lowest). This is the timing method Goel
et al. found reliable.

**Inside Sol's scripts,** each edit word becomes one call from a small fixed set of operations,
following the same research:
- `rotate_joint(joint, flex|extend|abduct|adduct, amount, phase)`
- `translate_joint(hand|foot|pelvis, forward|back|up|down|left|right, amount, phase)`
- `relative_to(joint_a, joint_b, towards|above|below|in_front|contact, phase)`
- `change_speed(fast|slow|hold, phase)`
- `fix_joint(joint, where, phase)`

Amounts are fractions of the joint's range of motion, not raw angles. Every call is eased in and out
over its phase, so no edit can create a snap.

### 3.4 Show it instead of telling it

Some moves are faster to act out than to describe: a javelin throw, a spear jab from behind a
shield, a bow draw, a fall. For those, film a clip on your phone.

**How to film:**
- **Camera:** hold the phone sideways (landscape), steady on a shelf or chair at about hip height,
  3-4 m away. Keep your whole body in frame the whole time, feet included, with space above your
  head.
- **Background and light:** plain wall, even light, clothes that contrast with the wall, nothing
  loose or flowing.
- **Props:** a broom handle for a spear or lance, a cardboard or basket lid for a shield, a rolled
  towel for a javelin. Mime any throw rather than letting go indoors.
- **Takes:** stand still for about a second, do the move, then stand still again. Do 3 takes.
- **Angles:** one take from the side (90 degrees) is the most useful. A second angle from the front
  three-quarter helps with twists.
- **Files:** name them `unit_move_take.mp4` (e.g. `hoplite_thrust_01.mp4`) and put them in
  `art/reference_video/`. That folder must stay out of git: it is footage of you. Sol records only
  the file name and the tool used in the action's provenance.

Sol converts the video to motion with the tool chosen in [section 8](#8-tools-and-licences) and
retargets it like a library clip. If conversion fails, the video is still the best brief there is:
Sol takes the key poses and timing from it by eye.

**Single key poses:** a phone photo of you holding the pose, or a screenshot from a free posing app
([section 8](#8-tools-and-licences)), is enough for an idle, a guard or a death landing.

### 3.5 Review rounds

Each round, Sol sends back:

1. **`sheet_sprite.png`:** all 8 facings at real sprite size (enlarged 3x without smoothing), one
   column per key frame. This is the image that decides whether the move reads in game.
2. **`preview_3q.mp4`:** a larger three-quarter view at game speed, played 3 times.
3. **`changes.md`:** at most 5 lines on what changed since the last round, plus the check results
   from [5.7](#57-automatic-checks).

The author answers with edit words or an updated brief card, naming phases, not frame numbers. Each
round is one batch of edits.

## 4. Where motion comes from

Go down this list only when the rung above has nothing close. Each rung down means more tuning, and
the result reads less natural.

| Rung | Source | Use it for | Cost and licence |
|---|---|---|---|
| 1 | **Quaternius Universal Animation Library 1 and 2** (UAL1 and UAL2 in these docs). Both free Standard files are in `shared_humanoid/assets/`, and the paid tiers add more clips | Anything with a clip of the same kind: idles, walks, runs, one-handed melee, throws, shield work, hits, deaths | CC0. Standard is free; UAL1 Pro is $9.99; UAL2 Source is $14.99 |
| 2 | **Other free libraries:** [CMU motion capture](http://mocap.cs.cmu.edu), KayKit Character Animations (OpenGameArt), [Rokoko's 263-clip free pack](https://www.rokoko.com/free-resources) | Specific gaps. CMU has bow shooting (subject 79), sword play (subject 2), chopping, digging and marching soldiers (subjects 20-21). KayKit has two-handed attacks, a block, a bow shot and a throw | CMU: may ship inside a product, but the raw data may not be resold. KayKit: CC0. Rokoko 263-clip pack: commercial use allowed |
| 3 | **The author's phone video**, converted to motion ([3.4](#34-show-it-instead-of-telling-it)) | Moves only the author can pin down: a spear jab from behind a shield, a javelin throw, a bow draw, falls, the icon raise | Rokoko Vision's free tier (30 s a month), or one month of a paid plan ([section 8](#8-tools-and-licences)) |
| 4 | **NVIDIA Kimodo**, a text-to-motion model with constraints | Variations and filler: walk styles, gestures, generic combat, a rider's upper body | Free. Needs an NVIDIA GPU and setup. Only the SOMA and G1 models are licensed for commercial use |
| 5 | **Posing from targets** ([5.6](#56-posing-from-targets-last-resort)) | Small moves Sol builds itself: hit flinches, idle variations, the rider in the saddle | Sol's time |

**Mixamo:** its terms allow its animations in games, so rendered sprites are fine. **Raw Mixamo files
must never be committed**, though: the terms bar redistributing them, and these repos may go public.
It has longbow and sword-and-shield packs but no spear, javelin or riding clips. Use it only when
rungs 1-3 have nothing.

```mermaid
flowchart TD
    A[New action needed] --> B{Close clip in UAL1 or UAL2?}
    B -- yes --> R[Retarget, layer, polish, check]
    B -- no --> C{CMU, KayKit or Rokoko clip?}
    C -- yes --> R
    C -- no --> D{Can the author act it out?}
    D -- yes --> V[Phone video to motion] --> R
    D -- no --> E{Generic enough for Kimodo?}
    E -- yes --> K[Kimodo with constraints] --> R
    E -- no --> P[Pose targets, IK and polish passes] --> R
    R --> S[Sprite-size review with the author]
```

## 5. Sol's pipeline, step by step

### 5.1 Files, names and provenance

- **Never edit an approved action in place.** Build a new, separately named action (for example
  `Byzantine_Hoplite_Attack_v2`), and replace the old one only after the author approves.
- **One builder script per action** (e.g. `hoplite/actions/attack.py`). It reads the donor, applies
  the documented edits and passes, bakes, validates, and renders the review set. Re-running it must
  give the same result.
- **Provenance:** every action records its source in the unit's art README: donor file and clip
  name, or reference video file name and conversion tool, plus the tool licence and the date. The
  author's video files themselves stay out of git.
- **Key poses as data:** approved key poses are saved as JSON (per bone: local quaternion, plus
  location for `root` and `pelvis`) under `art/<unit>/poses/`, so later edits start from approved
  poses rather than from memory.

### 5.2 Retarget library motion onto our rig

**Use `retarget_action` from [`tools/anim_cookbook.py`](tools/anim_cookbook.py).** It moves the
donor's pose across in armature space:
1. It turns each of our bones' rest direction onto the donor's.
2. It applies the donor's posed rotation on top.
3. Only `root` and `pelvis` carry translation, scaled by the ratio of leg lengths.

Measured on UAL1 `Walk_Loop` against the Peasant rig, over 33 frames, by
[`tools/anim_cookbook_selftest.py`](tools/anim_cookbook_selftest.py). The error is the worst angle
between a joint's direction on our rig and on the donor:

| Method | Single-child joints | All joints |
|---|---|---|
| Copying local rotations, as `bake_rotations` in `shared_humanoid/build_shared.py` does | 10.7° | 20.0° |
| `retarget_action` (world space, rest aligned) | 0.000° | 6.2° (thumbs, and spine_03 to the clavicles) |

In a controlled test with the donor rig imported twice and its bones re-rolled, copying local
rotations was off by up to 1.28 m at the joints, while the world-space method was exact.

**What this means for the approved actions.** The approved idle and walk were tuned by eye on top of
the local copy, including `DEFAULT_POSTURE_OFFSETS` (-8° spine, +8° neck). Two effects may come from
the rest-pose mismatch rather than from the donors [inference]:
- some of the forward lean those offsets correct
- the backward lean and outward shield swing when UAL2 leg channels were transferred directly
  (`hoplite/shared_spearman/candidates/ual2_walk/README.md:16`)

Don't change an approved action silently:
1. Retarget it again with `retarget_action`.
2. Render both versions side by side.
3. Let the author choose.

New actions use `retarget_action` from the start.

**Rules that bit in testing:**
- **Always set the slot.** Assigning an action without its slot leaves `action_slot` empty, and the
  rig silently stays in its rest pose. Use `ac.play(rig, action)`, which sets it.
- **Imports come with extra baggage.**
  - A UAL GLB brings 43 muted NLA tracks and makes `A_TPose` active.
  - Importing UAL2 after UAL1 names the new armature `Armature.001`, and clashing actions get
    `.001` (`A_TPose.001`).
- **Copy translation only for `root` and `pelvis`.** Every UAL bone carries location, rotation and
  scale keys, but only the pelvis actually moves.
- **Work in armature space,** not world space. The `Shared_Humanoid_Height` parent is scaled 0.9 on
  Z, which would shear world-space rotations.
- **Speed:** one 33-frame clip retargets in 0.04 s, so the whole donor catalogue (86 clips) takes
  seconds.

### 5.3 Layer offsets onto the donor; don't overwrite it

A unit's posture (carrying a spear upright, shield up, icon raised) is not a replacement for the
donor's motion. Apply it as an **offset on top of the donor**, per body region, and keep a share of
the donor's own movement. Overwriting a region with a fixed pose is what freezes the torso in the
current carry walk.

For each bone *b* in a masked region, at each frame *t*:

```text
delta_b(t)  = inverse(q_ref_b) * q_donor_b(t)        donor motion relative to its own reference pose
q_final_b(t) = q_posture_b * slerp(identity, delta_b(t), keep_b)
```

- `q_ref` is the donor's pose at a reference frame: for loops, the frame closest to the average
  pose; for one-shots, the first frame.
- `q_posture` is our approved posture for that bone, such as the carry pose.
- `keep` (0 to 1) is how much of the donor's motion survives. Starting values:

| Region (from `anatomy_map.json`) | keep, carrying a long weapon | keep, free-handed |
|---|---|---|
| Core/Pelvis | 1.0 | 1.0 |
| Legs/Feet | 1.0 | 1.0 |
| Spine/Head: spine | 0.6-0.8 | 1.0 |
| Spine/Head: neck and head | 0.5 (the eyes stay level) | 0.8 |
| Weapon arm | 0.2-0.4, then IK fixes the grip | 0.8-1.0 |
| Shield arm | 0.3-0.5 | 0.8-1.0 |

The pelvis position is layered the same way:
`p_final(t) = p_posture + keep * (p_donor(t) - p_ref)`.

After layering, contact fixes run on top: IK brings the hand back to the grip socket, and the spear
is kept clear of the ground.

```python
from mathutils import Quaternion

IDENTITY = Quaternion()  # (1, 0, 0, 0)

def layered_rotation(q_posture, q_ref, q_donor, keep):
    """Our posture, plus `keep` (0..1) of the donor's motion around its reference pose."""
    delta = q_ref.inverted() @ q_donor
    if delta.w < 0.0:          # take the short way round
        delta.negate()
    return q_posture @ IDENTITY.slerp(delta, keep)
```

This is `ac.layered_rotation`. The self-test checks that `keep=0` holds the posture, `keep=1`
reproduces the donor, and `keep=0.5` gives half the angle, within 0.00002°.

**Blender's own layering.** Fixed offsets such as a lean can also live in Blender's clip stack (NLA):
- **Bottom track:** the donor action.
- **Track above it:** a strip holding the offset, with `blend_type = 'COMBINE'`.
- **Fading:** key the strip's influence to fade it in and out.
- **Bake:** flatten the stack into one action with `ac.bake_to_action`.

A 10° lean on `spine_02` composed exactly in testing (base, then offset). Two traps:
- `'ADD'` is wrong for rotations: it sums quaternion components and gave 0.5-1.2° instead of 10°.
- A new strip's influence reads 0 once `use_animated_influence` is on. Key it explicitly or the
  strip silently does nothing.

Mute or remove the tracks after baking, or they keep evaluating underneath.

**Partial-body donors:** the same masks let two clips share a body. For example, the legs come
from `Walk_Loop` and the arms and chest from `OverhandThrow`, for a throw on the move. This is how
game engines layer animations with bone masks. Blend 3-6 frames at the boundary bones (`spine_01`,
the clavicles) so no joint snaps.

### 5.4 Weapons, shields and other props

**Sockets.** Every prop attaches through named frames: a bone-local body socket plus a matching
prop socket (`<item>_main_grip`, `<item>_off_grip` for two-handed weapons, `shield_strap_center`),
aligned with Sol's `attachment_sockets.align_by_names`. Checks, IK targets and release constraints
all refer to sockets, never to hard-coded offsets. The socket list, plain-language position
nudges, loadout files for swapping gear, armour layering and the historical placement of each item
are in [`GEAR_AND_OUTFITS.md`](GEAR_AND_OUTFITS.md).

**Static grip gate, before any action.** Fit the actual prop and a fixed hand pose together before
parenting them. The shaft must occupy a palm-space grasp, with the thumb and fingers enclosing it
from both true side views; it must not enter the wrist or forearm. Check a forbidden wrist volume
and the evaluated hand mesh, then save the approved hand pose and prop socket. A small
hand-to-socket distance alone is insufficient: it also passes when a shaft is parented to a hand
but pierces its wrist. The current spearman spear was initially placed from the `hand_r` wrist bone
head with a fixed offset, and its deformation checks did not catch the invalid grip. Do not carry
that attachment into new actions. If the existing closed fist cannot accommodate the shaft,
author a separate continuous grip hand around the real shaft before animating it.

**One-handed long weapons** (Hoplite spear, Icon Bearer's icon pole): the hand leads and the prop
stays rigid in `hand_r`, as it does now. Design and check the tip path: a thrust travels in a
nearly straight line along the shaft.

**Two-handed weapons and the bow** (Vanguard's menavlion braced, Varangian axe, every bow draw):
animate the weapon first. Move a `weapon_ctrl` empty along the path that has to read in game (an
arc for an axe, a straight line for a thrust), then pull both hands to their grip sockets with IK
on a control-layer copy of the rig, and bake. The body comes from the donor plus IK; the path comes
from the brief.

**Hands.**
- Current Peasant rig: the finger bones are protected. They are never keyed
  (`anatomy_map.json: protection_policy`).
- Each grip is a fixed hand pose saved as JSON: `grip_shaft`, `grip_shield`, `open`, `bow_hold`,
  `bow_draw`. Switching grips is a 1-2 frame blend at a phase boundary, not a per-frame animation.
- Future common bodies use **mitten hands**: one block for the fingers and a separate thumb, with
  no finger bones. At 60-90 px a hand is 3-5 px, so finger detail is never visible and cannot
  deform.

**Release and pick-up** (thrown javelins, dropped weapons in a death): in the scene built for the
action, hold the prop with a Child Of constraint to the hand bone instead of bone parenting. At the
release frame, key the constraint off and key the prop's own transform where it was, so it stays put
in the world:
- `ac.attach_child_of` sets the inverse matrix by hand so nothing jumps.
- `ac.release_prop` does the release keys ([appendix A](#appendix-a-blender-44-code)).

From there, animate the fall or hide the prop, as the brief says.

**Ground.** Feet and props never go below the review ground plane, except where a brief says so (a
spear planted in the ground). A Floor constraint on the control layer prevents it while authoring;
the checks in [5.7](#57-automatic-checks) enforce it after baking.

**Deaths with equipment:**
1. The weapon leaves the hand 2-4 frames before the body hits the ground.
2. The shield either comes off with it or stays on the forearm, flat on the ground, and never
   passes through the torso.
3. Props settle with at most one small bounce, then hold.
4. The arms get a death-specific pose; the donor's free arm swing is not reused while the unit is
   holding things.

### 5.5 Polish passes

Run these in order after layering. The numbers are starting points; adjust them per clip and note
the change in `changes.md`.

1. **Fit the frame budget.** Find the phases in the donor from speed peaks. Retime to the number of
   frames the game slot allows ([section 6](#6-unit-by-unit-plan)): the wind-up and recovery keep
   the most frames, the strike gets the fewest (1-3), and the hit is held for 1-2 frames.
2. **Stagger the joints.** In a strike, motion starts at the ground and travels up: pelvis first,
   then chest, shoulder, elbow, hand, weapon. Library and filmed clips already have this. For poses
   Sol authors itself, delay each joint's start by about half to one frame down that chain, inside
   the strike phase only.
3. **Anticipation and overshoot.** Before the strike, move 10-20% the opposite way. After the hit,
   overshoot 5-10% and settle over 2-4 frames.
4. **Lock the feet.** This follows Kovar, Schreiner and Gleicher's footskate cleanup
   ([SCA 2002](https://graphics.cs.wisc.edu/Papers/2002/KSG02/cleanup.pdf)).
   - **Detect plants.** A foot counts as planted when its lowest point is within 2 cm of the ground
     and it moves less than 1.5 cm per frame.
     - Smooth the labels over neighbouring frames and require at least 2 frames in a row, since
       frame-by-frame tests misfire on noisy data (Ikemoto et al., I3D 2006).
     - Filmed or generated motion often comes with contact labels already; Kimodo's output has a
       `foot_contacts` channel.
   - **Pin.** Put an empty at each plant's average position, projected onto the ground. Add an IK
     constraint on the calf (`chain_count=2`) toward that empty, easing its influence in and out
     over 2 frames.
   - **Adjust the pelvis.** If a leg can't reach, lower the pelvis slightly rather than stretching
     the leg.
   - **Fix the foot, not the body.** Grounding the full UAL2 walk by pinning the lowest sole moved
     the whole body and made the upper body bounce too much. Sol's V2 walk candidate instead lifts
     only the landing heel and the trailing toe, and was recommended for review
     (`hoplite/shared_spearman/candidates/ual2_walk/README.md:18-37`).
   - **Bake.**
   - **Scale:** at about 80 px for a 1.8 m figure, one pixel is about 2.2 cm, so the thresholds are
     roughly a pixel.
5. **Balance.** On still frames (idle, ready, recover), the centre of mass must sit over the feet.
   Estimate it from segment mass shares (Winter, *Biomechanics and Motor Control of Human Movement*,
   table 4.1):
   - trunk 49.7%, head and neck 8.1%
   - per side: thigh 10.0%, shank 4.65%, foot 1.45%, upper arm 2.8%, forearm 1.6%, hand 0.6%

   When a step moves the weight, the pelvis shifts over the new standing foot.
6. **Follow-through on loose parts.** Parts that hang or dangle lag behind and overshoot: a shield
   on its strap, the helmet's mail skirt, the icon's banner, a horse's tail. Add a damped-spring lag
   to their bones and bake it. The head holds its gaze on the target, so it moves less than the
   chest.
7. **Close the loop.** For walks and idles, the last frame must equal the first frame. Match
   pelvis and upper-body speed across the seam. Check each foot's *contact phase* before smoothing
   its velocity: heel strike and toe-off legitimately change foot speed. Label heel and ball/toe
   plants, preserve planted-marker positions in world space, and ease IK corrections into and out
   of contact. Never blend a planted foot merely to make its bone velocity numerically continuous;
   compare pose, phase, ground clearance and foot sliding at the seam.
8. **Check the in-betweens.** Between two extremes, frames should ease in and out. The strike itself
   can be near linear and fast; everything else should not be.

### 5.6 Posing from targets (last resort)

When there is no library clip, no video, and no generated motion, Sol writes **3-5 key poses as
targets**, not joint angles. A script solves the joints. It is the same idea as the research
systems that produce believable motion (section [4](#4-where-motion-comes-from)): the language model
plans a few end points and a solver fills in the rest.

Directions are in **character space**: `forward`, `right` and `up`, in metres, measured from the
root at frame 0. Angles are in degrees.

```json
{
  "action": "Byzantine_Hoplite_Attack_v3",
  "frame_budget": 12,
  "key_poses": [
    {
      "name": "ready", "frame": 0,
      "pelvis": {"forward": 0.00, "right": 0.00, "up": 0.00, "twist": 0, "tilt_forward": 0},
      "spine": {"bend_forward": 5, "twist": 0, "side_bend": 0},
      "head": {"look_at": "target"},
      "hand_r": {"socket": "spear.grip_main", "forward": 0.20, "right": 0.30, "up": 1.00},
      "hand_l": {"pose": "shield_guard"},
      "foot_l": {"planted": true},
      "foot_r": {"planted": true},
      "ease_out": "slow"
    },
    {
      "name": "hit", "frame": 7,
      "pelvis": {"forward": 0.15, "up": -0.04, "twist": -15, "tilt_forward": 6},
      "spine": {"bend_forward": 12, "twist": -20},
      "hand_r": {"forward": 0.65, "right": 0.25, "up": 1.10},
      "foot_l": {"forward": 0.25, "planted": true},
      "hold": 1
    }
  ]
}
```

**How the script solves it:**
1. Build a **control-layer copy** of the rig with IK chains: 2 bones to each hand and 2 bones to
   each foot. Pole targets put the elbows out and down and the knees forward.
2. Spread spine bend and twist over `spine_01`/`02`/`03` at 30/35/35%.
3. Limit head look-at to ±60 degrees of turn and ±30 degrees of tilt.
4. Interpolate between key poses with the named eases.
5. Run the polish passes in [5.5](#55-polish-passes).
6. Bake onto the deform rig, which keeps its bones and weights unchanged, then run the checks.

This matches the spearman guide's rule that IK controls live on a duplicate authoring layer and
their result is baked (`ANIMATION_AUTHORING_GUIDE.md:105-109`).

### 5.7 Automatic checks

Checks marked **(have)** already exist in the spearman validators. The rest are new. Each check
prints a number, not only pass or fail, so `changes.md` can report it.

| Check | Pass condition (starting value) |
|---|---|
| Prop and garment intersections at frames and half-frames **(have)** | none |
| Spear butt and props above ground **(have, spear)** | ≥ 5 mm above the ground, all props |
| Finger pose unchanged **(have)** | identical to the source |
| Hand mesh stretch **(have)** | under 2% edge strain |
| Foot sliding while planted | under 1 cm drift per contact |
| Hand-to-socket drift during a grip | under 5 mm |
| Wrist/forearm exclusion and true grasp | shaft outside the forbidden wrist volume; thumb and finger contact on opposing sides at static pose, all keyed frames and half-frames; confirm both true side views |
| Joint limits | knee 0-140°, elbow 0-145°, wrist within ±70°, neck turn within ±70°; no knee or elbow bent backward past 5° |
| Rotation spikes | no bone turns more than 45° in one frame outside the strike; no quaternion sign flips |
| Loop seam | first and last pose within 0.5°; pelvis/head speed within 20% where motion is smooth; heel and ball contacts keep their phase and planted markers drift under 1 cm. Do not apply the speed threshold to a foot at touchdown/toe-off. |
| Balance on still frames | centre of mass inside the area under the feet |
| Readable at sprite size | the weapon tip moves at least 6 px between ready and hit at native sprite size; the weapon is visible in at least 6 of 8 facings at the hit frame |
| Frame budget | frame count and hit frame match the game slot ([section 6](#6-unit-by-unit-plan)) |

The joint limits are rough adult ranges of motion, set a little conservative for a stiff armoured
figure. They catch broken poses; they don't define good ones.

### 5.8 Review renders

- **Sprite sheet:** all 8 facings at native sprite height, one column per key frame, enlarged 3x
  without smoothing. Use the same camera, lighting and scale as the export ([5.9](#59-export-to-sprites)).
- **Motion preview:** three-quarter view, about 720 px tall, at game speed, looped 3 times. The
  existing `render_thrust_preview.py` already does this.
- **Close-ups** only for contact problems: grip, shield strap, feet.
- **Before and after** from the same camera and frames whenever a round changes an existing action.

### 5.9 Export to sprites

The paused Expansion mod (`..\ranger-sprite-prototype\`) already solved sprite export. **Reuse its
code and its measured numbers only**. Never use its donor models, textures or extracted Firefly
sprites; its `output/` folder and tracked atlases are Firefly-derived (`ASSETS.md:26-39` there).
Paths below are in that repo; WGP is `WORLD_GRAPHICS_PIPELINE.md`.

**Camera and scale:**
- Orthographic, 30 degrees above the ground, looking from -Y (`WGP:94`). This angle was matched by
  eye; it was not taken from Firefly's files.
- Canvas 256 px, or 384 px for melee and death poses. When a pose clips the edge, enlarge the
  canvas; never shrink the model (`WGP:96`).
- The atlas uses 82 pixels per Unity unit; native sprites use 64. The 82 was fitted to one donor's
  height, so **fit our base body once** against native infantry and keep that scale for every unit
  (`WGP:97,110`).
- For comparison, native frame heights at 64 px per unit, including weapon and shadow
  (`native-military-metadata.json`):

  | Unit | Height (px) |
  |---|---|
  | Archer | 109-132 |
  | Swordsman | 107-122 |
  | Pikeman | 94-171 |
  | Skirmisher | 95-131 |
  | Fire Thrower | 98-113 |
  | Bedouin healer | 88-101 |
  | Horse Archer, horse layer | 125-166 |
  | Horse Archer, rider layer | 80-92 |

**Facings.** Eight, in native order:

| Index | Direction |
|---|---|
| 0 | right-back |
| 1 | right |
| 2 | right-front |
| 3 | front |
| 4 | left-front |
| 5 | left |
| 6 | left-back |
| 7 | back |

A sprite's index is base + phase x 8 + facing. When the rig is rotated rather than the camera, the
rendered direction is (3 - native) % 8 (`HOBILAR_RUNTIME_ROUTE.md:84-99`, `WGP:95`).

**Light.** The game's unit shader is unlit, so lighting is baked into every frame. Native units read
as lit from the screen's upper left, about 135 degrees (`LIGHTING.md:7-9`). Start from the
Expansion rig and the native-v7 light candidate (`LIGHTING.md:48-81`). That candidate was still
waiting on the author's verdict when the Expansion mod paused, so show the author a lighting test
before rendering a full unit.

**Render settings:** Cycles on the CPU, 64 samples, no denoising, 0.75 px filter, Standard view
transform, Look None. Render the mask pass in Raw (`WGP:80,98`). A 16-sample denoised bake was
rejected as soft and yellow (`output/color-detail-review/REVIEW.md:3,45`).

**Finish:**
- **Outline:** none on world sprites (`GRAPHICS_PIPELINE.md:33`).
- **Shadow:** a black silhouette of the posed mesh, sheared to (x + 0.035z, y - 0.09z), drawn once
  at alpha 149/255 (`WGP:106`). Mounted units leave the lance and pennant out of the shadow.
- **Team colour:** a separate `_m` mask image. Its red channel marks team cloth, painted as an
  explicit UV mask. Which region carries team colour is still an open design question in DESIGN.md,
  so the author decides.
  - The shader multiplies, so the team cloth must be bright and neutral in the colour sprite, or no
    team colour shows.
  - The green channel is a height ramp used for cutaways (`VANILLA_STYLE_FINDINGS.md:28-51`).
- **Pivot:** the projected world origin at the feet, identical for every facing and frame. Never
  recentre per pose (`WGP:96`, `ANIMATION_SMOOTHNESS_AUDIT.md:126-128`).
- **Atlas:** 2048 px wide, 2 px gutters, pivot stored per crop; `pack_ranger_atlas.py` works as is
  (`pack_ranger_atlas.py:63-110`).

**Choosing which frames to render.** The game plays a fixed number of **slots** per state. Each slot
lasts its delay + 1 game updates, at about 40 updates a second, and tables often ping-pong or hold
(`ANIMATION_SMOOTHNESS_AUDIT.md:88-92`). So:
- **Space frames by motion, not by time.** Evenly timed sampling put 11 of 15 idle frames inside a
  hold and read as a twitch; spacing them by amount of pose change fixed it
  (`ISSUES.md:123-131`, `scripts/measure-clip-motion.py`).
- **Budget the slots** so the important motion gets poses. A bow draw with only 2 poses in the
  actual pull snapped; 7 fixed it (`scripts/build-draw-pacing-plan.py:23-41`).
- **Give recoveries time.** A stab recovery of 8 updates read as twitchy; 16 recovery poses of 2
  updates each were accepted (`ANIMATION_SMOOTHNESS_AUDIT.md:7-17`).
- **Walk cadence follows unit speed**, because the walk phase advances once per movement step. Two
  strides per cycle looked like racing feet; 1.5 was the fix under review (`ISSUES.md:73,94`).

**Props at sprite size.** Thin props vanish. A sword blade 1.4-3.3 px wide read poorly; widening only
the blade (x1.45) with a brighter neutral texture fixed it
(`output/sword-readability-audit/FINDINGS.md:26-45`). Expect to thicken spear shafts, bows, javelins
and axe hafts on the render copy, never in the approved model.

## 6. Unit-by-unit plan

Each unit fills the slots of its carrier (DESIGN.md, "Behaviour bases"). Everything below is
research for Sol and the author: **donor clips are candidates by name**, to confirm in the donor
catalogue, and **historical notes are sources, not decisions**. Where history and the current design
differ, the question goes to the author; Sol does not change the design.

### 6.0 First step for every unit: measure the carrier

Only the Archer is fully measured. Parts of the Swordsman and the Knight are measured. The Pikeman,
Skirmisher, Fire Thrower, Bedouin healer and Horse Archer have sprite counts but **no measured
animation tables**. The table below uses these repo abbreviations:
- **SL:** `vendor/runtime-research/Serpens66/_inspect/AssemblyCSharp/spriteLoader.cs`
- **INV:** `output/color-detail-review/native-sprite-inventory.json`

| Carrier | Slot range (SL) | Sprites (INV) | Animation table |
|---|---|---|---|
| Archer | 0-1751 | 1,960 | **Measured** (see Sentinel) |
| Swordsman | 0-1087 | 1,184 | Melee only |
| Pikeman | 0-1177 | 1,270 | Not measured |
| Skirmisher | 0-2427 (the thrown javelin is a separate `body_javelin` file) | 2,904 | Not measured; throw and melee marked "verify" |
| Fire Thrower (the Arabian grenadier) | 0-1255 | 1,384 | Not measured |
| Bedouin healer | 0-1599 | 1,856 | Not measured |
| Horse Archer, horse and rider layers | 0-1455 each | 1,552 and 1,296 | Not measured |

For each state, record:
- slot range
- number of phases
- delay per phase
- ping-pong and hold pattern
- the counter where the hit or release lands
- facings (some idles have only 1 or 4)

Use the Expansion mod's routes:
- offline analysis of the game code (`HOBILAR_RUNTIME_ROUTE.md`)
- live frame traces (`ANIMATION_SMOOTHNESS_AUDIT.md`)

Never guess a native frame index (`WGP:118`). Live traces need the game running. Per the repo rules,
only the author starts the game, or Sol uses the approved headless test launcher with the author's
go-ahead.

**Timing facts that hold for all carriers:**
- A slot shows for its delay + 1 updates, at about 40 updates a second.
- The walk advances one phase per movement step.
- For the Archer, damage lands before the animation runs, so hit frames only drive visuals and sound
  (`ANIMATION_SMOOTHNESS_AUDIT.md:25,88-92`).

**Historical sources used below:**
- **Strat.:** Maurice, *Strategikon*, tr. Dennis 1984.
- **LT:** Leo VI, *Taktika*, tr. Dennis 2010.
- **Anon.:** *Peri strategias*.
- **DV:** *De velitatione*.
- **PM:** *Praecepta militaria*, in McGeer, *Sowing the Dragon's Teeth* 1995.
- **TNO:** Ouranos' *Taktika*, in McGeer, *Sowing the Dragon's Teeth* 1995.
- **Alex.:** Anna Komnene, *Alexiad*.
- **Kinn.:** Kinnamos, tr. Brand 1976.
- **Chon.:** Choniates, tr. Magoulias.

Links are in [Appendix B](#appendix-b-sources). Most manuals are 6th-10th century; the crusade-era
evidence is the *Alexiad*, Kinnamos and Choniates.

### 6.1 Hoplite (runs on the Pikeman)

| Animation | Donor candidates | Notes |
|---|---|---|
| Idle | Existing `Byzantine_Spear_Guard_Idle`; UAL2 `Idle_Shield_Loop` for a shield-forward guard | Waiting troops were "made to sit down and rest" (Strat. XII.B.17): a sit variant fits if the carrier has one |
| Walk | Existing `Byzantine_Walk_Carry`, reworked to keep upper-body sway ([5.3](#53-layer-offsets-onto-the-donor-dont-overwrite-it)); UAL2 `Walk_Carry_Loop` | No source found for how the spear was carried on the march |
| Attack | Body from UAL1 `Punch_Jab` (a straight reach driven by the torso), weapon-led thrust; or the author's video | See the question below |
| Brace (only if the carrier has a matching state) | Pose targets | Against cavalry the front ranks "fix their spears firmly in the ground, holding them inclined forward", shoulders leaning into interlocked shields (Strat. XII.A.7). A grounded diagonal spear and a crouch behind the shield reads as a brace |
| Hit | UAL1 `Hit_Chest`, `Hit_Head`; UAL2 `Hit_Knockback` | Keep the shield on the forearm |
| Death | UAL1 `Death01` with prop release; UAL1 Pro `Death02`. UAL2 `LayToIdle` played backwards, or UAL2 Source `IdleToLay`, gives a slow collapse rather than a fall | [5.4](#54-weapons-shields-and-other-props) death rules |
| Dig moat (if the Pikeman has it) | CMU digging clips; UAL2 Source `Mining` | Check the carrier first |

**History:** shield on the left, spear on the right (Strat. XII.B.16). The oval shield is defensible
for about 900: the *thyreos* is "large and oblong in shape but altogether completely curved"
(LT VI.21). The fourth rank held spears "like javelins", overhand, to stab or throw
(Strat. XII.A.7). Kneeling ranks were not found in the manuals; they describe leaning.

**Question for the author:** underarm jab (the current proof) or overhand stab (the Strategikon's
"like javelins")? Both read at sprite size if the tip travels far enough.

### 6.2 Vanguard (runs on the Skirmisher)

| Animation | Donor candidates | Notes |
|---|---|---|
| Throw (ranged, 4 javelins) | UAL2 `OverhandThrow` | Heavy infantry threw "while resting their lances on the ground" (Strat. XII.B.16): the cycle is ground the long spear, throw, take the spear back |
| Melee | Body from `Punch_Jab`, lowered; or the author's video | Menavlatoi "stab boldly the horses of the cataphract cavalry" (Sylloge Tacticorum 47.16, quoted by Anastasiadis): planted feet, a low thrust at horse-chest height |
| Walk and run | UAL1 `Walk_Loop`, `Jog_Fwd_Loop`, `Sprint_Loop`; UAL2 Source `Sprint_Shield` | Their shields are "more modest in size" than the hoplites' (PM I.9) |
| Hit and death | As the Hoplite | Release both the spear and any javelin still in hand |

**Projectile.** The flying javelin is a separate sprite file in the carrier, `body_javelin`, so the
Vanguard also needs its own javelin projectile art. The javelin in the hand disappears on the release
frame.

**History and caveats:**
- The menavlion was a stout sapling "just so thick that hands can wield them" (PM I.11).
- Its length is debated, from about 1.6-2.0 m (Anastasiadis) to 2.7-3.6 m.
- In the *Praecepta*, the javelins belong to separate javelin troops (PM I.12). The Strategikon
  trains heavy infantry "in throwing the short javelin" (Strat. XII.B.2), which supports the
  Vanguard as designed.
- No 12th-century mention of menavlatoi was found.

### 6.3 Sentinel (runs on the Archer)

The Archer is the one fully measured carrier, which makes the Sentinel the cheapest unit to finish
end to end. Its slot budget (Expansion repo: `prepare_native_expansion.py:32-38`,
`scripts/build-draw-pacing-plan.py:8-21`, `ANIMATION_SMOOTHNESS_AUDIT.md:63-106`,
`NATIVE_IDLE_DEATH_FINDINGS.md:7-13`, `COVERAGE_TIMING_REPORT.md:9-34`):

| State | Slots | Structure |
|---|---|---|
| Walk | 0-127 | 16 looping phases x 8 facings |
| Run | 128-255 | 16 looping phases x 8 facings |
| Draw | 256-319 | 8 phases, held 4,3,2,2,2,2,2,2 updates |
| Aim | 320-327 | 1 phase |
| Release | 384-447 | 8 phases, held 1,2,3,4,5,1,1,6; the arrow leaves on phase 6 |
| Shots up and down | 448-639 | |
| Gesture idle | 640-687 | 12 phases x 4 facings (how the game picks them is unresolved) |
| Front idle | 688-703 | 1 facing, ping-pong, delay 5; only 689-703 are shown |
| Sit and stand | 704-719 | delay 4 |
| Melee, primary | 792-839 | Plays 1,2,3,4,5,6,6,6,5,4,3,2: the recovery is the wind-up reversed. Delay 3; the strike is on counter 4 |
| Melee, alternate | 864-887 | Plays 1,10,11,12,11,10 |
| Death (state 111) | 1176-1367 | Phases 1-23 once each, 24 four times, then the corpse at 1360 + facing |
| Deaths (states 113-116) | 1368-1751 | State 112 is a separate fall from height |
| Untraced | 888-1175 | Probably dig moat, climbing and other states |

| Animation | Donor candidates | Notes |
|---|---|---|
| Draw, aim, release | UAL2 Source `Bow_Notch`, `Bow_Aim_Up/Neutral/Down`, `Bow_Shoot`; CMU subject 79 | Give the pull itself at least 7 of the 8 draw poses (the Expansion bow snapped with 2) |
| Melee (hand axe) | UAL2 `Sword_Regular_A/B/C`, `Melee_Hook` | No source on archers' axe technique: treat it as a one-handed backup chop |
| Walk, run, idles, deaths | UAL1/UAL2 locomotion, idles, `Death01`; UAL1 Pro `Death02` | Bow-quivers were carried "on their shoulders", axes "in leather cases" (LT VI.22) |

**History:**
- Archers drew with three fingers, with two, or with thumb and forefinger. They drew "toward the ear"
  (the strongest), to the neck, or to the breast (Anon. 44).
- At sprite size the fingers don't show, but the draw length does: **draw to the ear** for
  readability.
- Archers were trained in "shooting rapidly while carrying a shield" (Strat. XII.B.3).
- The *Praecepta* gives them "small handheld shields, swords girded at the waist, and axes" (PM I.4).
  Whether the Sentinel carries a small shield is still an open question in DESIGN.md.

### 6.4 Cataphract and Border Rider (run on the Horse Archer)

Build both with the mounted method in [section 7](#7-mounted-units).

| Unit | Motion notes from the sources |
|---|---|
| Cataphract | The wedge advanced "at a trotting pace" (PM IV.11-13), not at a gallop. At Sirmium in 1167 they fought with lances until those shattered, then swords, then "iron maces ... the blow against head and face was fatal" (Chon. 156): overhand or diagonal blows at head height. It was "not possible to draw the bow effectively on horseback while holding a shield", so the rider moves the shield "behind him, on his back" (LT XII.36). Manuel I "trained them to wield long lances" with shields "reaching to their feet" (Kinn. p. 99); the lance grip is not stated [debated] |
| Border Rider | Riders "shoot rapidly mounted on his horse at a run, to the front, the rear, the right, the left", loose one or two arrows, case the strung bow and take the lance from their back (Strat. I.1). Mounted shots are most accurate straight ahead or straight behind (Anon. 44). Ambushers wait "on either side of the road" and charge (DV 10). For sprites: a concealed idle, a burst charge, and a rear shot twisted in the saddle |

**Donors:**
- bow: UAL2 Source bow set or CMU 79
- mace: `Sword_Regular_A/B/C`
- lance: pose targets, weapon-led
- horse: see [section 7](#7-mounted-units)

**Caveats:**
- "Every Cataphract has a bow" fits the 12th century: before Manuel, Romans "for the most part ...
  decide battles by bows" (Kinn. p. 99).
- The 10th-century *Praecepta* wedge kept archers and mace-men in separate ranks (PM III.6-9).
- The akritai are mainly 9th-11th century.

### 6.5 Varangian (runs on the Swordsman)

| Animation | Donor candidates | Notes |
|---|---|---|
| Idle and walk | UAL1 `Sword_Idle`; UAL2 `Walk_Carry_Loop`; a carry pose layered on a walk | Axe on the right shoulder, shield slung: "the Varangians, too, who carried their axes on their shoulders" (Alex. II.9, IV.6; also Psellos) |
| Attack | UAL2 `TreeChopping_Loop` (a two-handed chop) and `Sword_Heavy_Combo` as body donors; weapon-led axe arc | A big overhead or diagonal chop. With a two-handed axe the shield is useless mid-swing unless it is on the back |
| Hit and death | As the Hoplite | Release the axe; the shield stays slung |

**Slot budget:** the Swordsman's melee is 12 distinct poses. It plays 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12
in one variant and 1,2,3,4,5,6,7,7,7,8,9,10,11,12 in the other, at delay 2
(`ANIMATION_SMOOTHNESS_AUDIT.md:63-68`). The other Swordsman states are not measured.

**History and caveats:**
- In 1122 they were ordered "to cut apart with their axes" the Pecheneg wagon fort (Kinn. pp. 16-17).
- At Dyrrachium in 1081 they were ordered to "discard their horses" and "march in rows ... in front
  of the regular army" (Alex. IV.6).
- Dawes's translation says "double-edged" axes, but Psellos and Choniates say "single-edged"
  [debated].

### 6.6 Fire Siphoner (runs on the Fire Thrower)

The carrier is the Arabian grenadier, which **throws**; the Fire Siphoner **sprays**.

| Animation | Donor candidates | Notes |
|---|---|---|
| Attack | UAL1 `Pistol_Aim_Neutral` as the arms-forward aiming stance; pumping by pose targets or the author's video | Leo VI: "small siphons thrown by hand from behind the iron shields held by the soldiers ... into the face of the enemy" (LT XIX.64). Aim at face height, at close range |
| Idle, walk, hit, death | UAL1 `Idle_Torch_Loop`; standard locomotion | The siphon is a prop with sockets; release it in deaths |

**History and caveats:**
- The mechanism is uncertain. Heron describes a "handheld swivel tube", pictured in Vat. gr. 1605
  fol. 36r. McGeer: "very difficult to see how in fact it worked". A syringe-type pump is one proposal
  [debated].
- At Dyrrachium in 1107-08, defenders blew rosin and sulphur through "reed-pipes ... with a strong
  continuous breath" into the enemies' faces (Alex. XIII.3).
- The game's projectile for this carrier is a thrown pot. Showing a jet of fire instead is a separate
  effects question, outside this playbook.

**Question for the author:** Leo VI describes hand-siphons used from behind shields that other
soldiers held. Does the one-man Siphoner carry his own small shield or mantlet, or none?

### 6.7 Icon Bearer (runs on the Bedouin healer)

| Animation | Donor candidates | Notes |
|---|---|---|
| Idle and walk, icon carried | UAL2 `Idle_Lantern_Loop` (an arm raised holding an object), `Walk_Carry_Loop` | An icon "borne before him" (Villehardouin) |
| Blessing (the carrier's heal action) | UAL1 `Spell_Simple_Enter/Idle_Loop/Exit` as body donors; pose targets for the raise | Before battle the army prayed "Lord Jesus Christ, our God, have mercy on us" (PM IV.11). John II "would look upon the icon ... and, wailing loudly and gesturing pitifully, shed tears" (Chon. 15). Raise the icon, look up at it, hold, lower |
| Hit and death | As the Hoplite | Release the icon carefully; see below |

**History and caveats:**
- The sword hung "from their shoulders, in the Roman manner", on a baldric at the left side (LT VI.2).
- Standards were blessed by priests a day or two before battle (LT XIII.1).
- An icon on a pole is thinly sourced. Robert of Clari's "ensign with the Icon, which was all of
  gold" (1204) is the only hint found; poles otherwise carried cloth banners.

**Question for the author:** icon held in the hands like a processional icon, or mounted on a pole
as an ensign? Also whether the icon may fall in a death animation, or the Bearer shields it as he
falls; that is a tone choice.

## 7. Mounted units

The Cataphract and the Border Rider both run on the Horse Archer.

**Two layers.** The game keeps the Horse Archer's horse and rider in separate sprite files,
`body_horse_archer` and `body_horse_archer_top`, with the same slot range (`spriteLoader.cs:357-358`
in the Expansion repo's runtime research). The rider's pivots sit below its image, which suggests the
game draws the rider on top of the horse [inference]. So:
- Render the horse and the rider as **separate passes** from the same camera, pivot and frames.
- The rider's frames must stay in step with the horse's gait phase.
- Measure the Horse Archer's slot table before rendering anything; it was never measured.

**Horse:**
- **Source:** start from the Quaternius horse (CC0: walk, gallop, idle, hit reactions, death; no
  trot). If the carrier needs a trot or canter, use the BlendSwap all-gaits horse (CC0) as the gait
  source ([section 8](#8-tools-and-licences)).
- **Tack:** saddle, bridle and any barding are props bound to the horse's spine and head bones, like
  the infantry gear. Whether the Cataphract's horse is armoured is a design question for the author.
- **Coat:** the game picks the horse's coat colour from the unit's slot number
  (`ISSUES.md:185` in the Expansion repo). Check how that tint works before texturing.

**Rider.** No free rider animations exist in any source checked, Mixamo included. Build the rider in
layers:
1. **Seat:** the pelvis follows a `saddle` socket on the horse's spine, and the feet stay on stirrup
   sockets by IK. Hip and knee angles come from a sitting reference; UAL1's `Sitting_Idle_Loop` is a
   starting pose, not a riding motion.
2. **Absorbing the gait:** a damped-spring lag on `spine_01`-`03`, the neck and the head lets the
   upper body absorb the horse's bounce. The head stays level.
3. **Upper-body actions:** layered from standing clips, masked to the spine and arms
   ([5.3](#53-layer-offsets-onto-the-donor-dont-overwrite-it)):
   - bow: the UAL2 Source bow set, or CMU subject 79
   - mace: `Sword_Regular_A/B/C`
   - lance: pose targets, weapon-led
4. **Directions:** shots and blows must read from all 8 facings, including shooting sideways and
   behind (see the unit notes in [section 6](#6-unit-by-unit-plan)).

**Checks:** besides [5.7](#57-automatic-checks), the rider never leaves the saddle and the feet never
leave the stirrups, unless a death says so. A death is two synced actions, one per layer. What each
layer does must match the carrier's death states once they are measured.

## 8. Tools and licences

Checked at the source on 2026-09-25 unless marked [unverified]. The mod is free but may carry a
donation link, so anything marked "non-commercial" is treated as unusable. **Watching** any video or
image as reference needs no licence. **Tracing** frames from it, or feeding its motion into our
data, does.

**Motion libraries**

| Source | What it gives us | Terms | Verdict |
|---|---|---|---|
| Quaternius UAL1 ([page](https://quaternius.com/packs/universalanimationlibrary.html)) | Standard, free: the file in `shared_humanoid/assets/` holds 43 actions. Pro, $9.99: all 120+ clips as FBX and GLB. Source, $14.99: adds the `.blend` | CC0 | **Ship** |
| Quaternius UAL2 ([page](https://quaternius.com/packs/universalanimationlibrary2.html)) | Standard, free: 43 actions. Source, $14.99: the full set | CC0 | **Ship** |
| Quaternius Ultimate Animated Animal Pack ([page](https://quaternius.com/packs/ultimateanimatedanimals.html)) | Horse and White Horse on a 50-joint rig. Clips: Walk, Gallop, Gallop_Jump, Idle, Idle_2, Idle_Headlow, Eating, Attack_Headbutt, Attack_Kick, Idle_HitReact_L/R, Jump_toIdle, Death. **No trot** | CC0 | **Ship** |
| BlendSwap "Horse Rigged All Gaits" ([blend 28627](https://blendswap.com/blend/28627)) | Walk, trot, canter and gallop, with saddle and bridle; no rider. 584 MB, made in Blender 2.9x | CC0 | **Ship** |
| [CMU motion capture](http://mocap.cs.cmu.edu), and the cgspeed BVH conversions of it | Bow shooting (79), sword play (2), chopping, digging, marching (20-21); no spear, no deaths | "free for all uses"; may ship inside a product; the raw data may not be resold | **Ship the rendered result**; don't redistribute raw files |
| KayKit Character Animations (OpenGameArt) | One- and two-handed attacks, a block, a bow shot, a throw | CC0 | **Ship** |
| [Rokoko free packs](https://www.rokoko.com/free-resources) | The 263-clip pack; its fight and martial-arts packs list no clips | 263 pack: "including for commercial use". The others state no terms | **263 pack only** |
| Mixamo | Longbow and sword-and-shield packs with deaths; "Bayonet Stab" is the only spear-like clip; no riding | Games allowed; no redistribution of raw files [FAQ unreachable; unverified] | **Rendered sprites only**; never commit raw files |
| 100STYLE ([Zenodo](https://zenodo.org/records/8127870)) | 100 walking styles | CC BY 4.0, credit required. Its Geno mesh is non-commercial | **OK with credit**, motion only |
| Bandai Namco Research Motiondataset | Everyday motion, fighting, dance | CC BY-NC 4.0 | **Don't use** |
| AMASS, HumanML3D, SMPL, and models trained on them (MotionGPT, MoMask, MDM, MotionFix) | Research text-to-motion | Non-commercial; the AMASS licence names video games | **Don't use** |

**Generated motion**

| Tool | Terms | Verdict |
|---|---|---|
| NVIDIA Kimodo ([GitHub](https://github.com/nv-tlabs/kimodo)) | Code: Apache-2.0. SOMA and G1 models: NVIDIA Open Model License, which says "Models are commercially usable" and "NVIDIA claims no ownership rights in outputs". The SMPL-X model is non-commercial research only. The text encoder is Meta's gated Llama 3 8B Instruct, which needs a Hugging Face access grant | **SOMA or G1 models only** |
| Tencent HY-Motion 1.0 | The licence doesn't apply in the EU, UK or South Korea, and it requires disclosing generated content | **Avoid**: the mod is distributed worldwide |

**Video to motion** (for [3.4](#34-show-it-instead-of-telling-it))

| Tool | Setup | Terms | Verdict |
|---|---|---|---|
| [Rokoko Vision](https://www.rokoko.com/products/vision) | One phone video; no finger tracking. Free: 30 s a month, FBX only. Basic, $12/month: 600 s, adds BVH. Its FBX targets the UE5 Manny skeleton, which uses the same bone naming as ours | The Create FAQ says generated assets are available for commercial use under its terms of use; the Vision terms page was unreachable [unverified] | **First choice**; read the terms before shipping any of its output |
| QuickMagic | One video. Basic, $14.90/month | Free tier: no ownership, no commercial use. Paid: "retain full ownership". Governed by PRC law | **Paid tier only** |
| DeepMotion Animate 3D | One video | Free: revocable, non-commercial. Paid: perpetual commercial licence | **Paid tier only** |
| Move One (Move.ai) | iPhone only | Licence to the output; your videos may be used to train their models | OK, but note the privacy cost |
| FreeMoCap | Open source (AGPL). Reliable 3D needs 2-3 cameras and a printed calibration board | Your own capture | OK, but needs the multi-camera setup |
| NVIDIA GEM-X ([GitHub](https://github.com/NVlabs/GEM-X)) | One video. Linux, NVIDIA GPU | Apache-2.0 plus the Open Model License | OK if a Linux GPU machine is available |

**Posing and helpers**

| Tool | Terms | Verdict |
|---|---|---|
| Cascadeur ([plans](https://cascadeur.com/plans)) | Free plan: its own file format only, non-commercial. Indie, $8/month billed yearly or $19/month: FBX export, under $100k a year in revenue | **Indie only**, if AutoPosing is wanted |
| PoseMyArt | Screenshots allowed for personal and commercial use; exported models may not be used in games | **Screenshots as reference only** |
| JustSketchMe, Magic Poser, DesignDoll | Terms [unverified] | **Screenshots as reference only** |

**Blender add-ons**

| Tool | What it does | Licence | Verdict |
|---|---|---|---|
| [Wiggle 2](https://extensions.blender.org/add-ons/wiggle-2/), version 2.2.9 | Spring bones for loose parts; bakes headless in 0.06 s | GPL-3.0-or-later. The licence covers the add-on; the keys it bakes are our data | **OK as a tool** |
| Rigify (bundled), Blender Studio CloudRig | Full animator control rigs | GPL | Design reference only; our control layer is a plain rig copy with IK |
| Auto-Rig Pro, Rokoko Blender add-on | Retargeting | Paid / free | Not needed: `retarget_action` covers our case. Rokoko add-on support for Blender 4.4 is [unverified] |

**Using Wiggle 2:**
- **Install into a sandbox,** so nothing touches the user's Blender settings: set
  `BLENDER_USER_RESOURCES` to a scratch folder, run
  `blender --command extension install-file -r user_default -e <zip>`, then enable
  `bl_ext.user_default.wiggle_2`.
- **Pitfalls:**
  - It replaces the active action, so keep the base motion in an NLA track.
  - Default gravity is 1, so upright chains droop.
  - It always blends the last 20% of the range back toward frame 1.
  - It leaves the rig in Pose mode.
- **Alternative:** `ac.spring_chain_keys` does the same job with no dependency.

**Recommended purchases (the author decides):**
- **UAL2 Source, $14.99, CC0:**
  - The bow set for the Sentinel, Border Rider and Cataphract: `Bow_Notch`, `Bow_Aim_Up`, `Bow_Aim_Neutral`, `Bow_Aim_Down`, `Bow_Shoot`, `Bow_RapidShoot`.
  - More melee: `Sword_Light_A-D`, `Sword_Heavy_A-D`, `Melee_Knee`, `Melee_Uppercut`.
  - Also `Sprint_Shield`, an 8-way walk, `IdleToLay` and `Mining`.
- **UAL1 Pro, $9.99, CC0:** `Death02`, `Hit_Stomach`, `Hit_Shoulder_L/R`, `Kick`, `Sword_Attack_Standing`, `Idle_Tired` and turns.
- **One month of Rokoko Basic or QuickMagic Basic,** only when a filming session is planned.

## 9. Lessons already learned

From the spearman proofs, so no one repeats them:

- **Direct action assignment** from the libraries distorts the shoulders because the rest poses
  differ. Always retarget (`ANIMATION_AUTHORING_GUIDE.md:15-19`).
- **Finger bones and forearm twist:** posing fingers warped the hand, and rotating the forearm in
  place stretched the skinned fingers and palm. Keep the source finger pose
  (`ANIMATION_NOTES.md:40-45`).
- **Overarm spear from `Punch_Cross`:** a direct transition cut through the right padded forearm; a
  rerouted raised hand cleared it but read as a sideways sweep at sprite scale. Check the path at
  half-frames and at sprite size before polishing (`ANIMATION_NOTES.md:53-59`).
- **Raw `Death01` with equipment:** the spear ended 1.04 m underground and the shield intersected
  the torso. Deaths need a prop release and a posed landing (`ANIMATION_NOTES.md:68-76`).
- **Shield grip:** hand rotation or small forearm moves hid or distorted the fist, and add-on
  handles looked like clips. Redesign the fist pose and handle together; don't repeat isolated
  tweaks (`ANIMATION_NOTES.md:85-90`).
- **Walk seam:** the donor walk has a speed jump at its loop point. Fix speed, not only the end
  poses (`ANIMATION_NOTES.md:47-51`).

From the paused Expansion mod's sprite work, paths in `..\ranger-sprite-prototype\`:

- **Keep equipment continuous across states.** Hiding a sword outside melee left an empty scabbard.
  A spear pitch that differed between idle and walk made a one-frame jump. No prop may teleport
  between states (`ISSUES.md:59,181`, `MEN_AT_ARMS_ART_HANDOFF.md:20-34`).
- **Team colour needs bright, neutral cloth**, because the shader multiplies. Over-bright cloth with
  a capped mask turned pink (`ISSUES.md:82`, `LEGACY_DARK_RENDER_ANALYSIS.md:44`).
- **Deaths:**
  - A death state with no frames jumps straight to the corpse.
  - Keep the chosen death variant through the corpse and the fade.
  - Never show an embedded arrow in a melee death (`ANIMATION_SMOOTHNESS_AUDIT.md:102`,
    `RANGER_EQUIPMENT_DEATH_REVIEW.md:21`).
- **A white banner clipped to pure white**, and a thrust whose spear flicked was replaced by a
  computed straight-line thrust (`ISSUES.md:179,188`).
- **Process:**
  - Judge at the game's on-screen size, not enlarged only (`WGP:134`).
  - Check frame order and hold times, not just that every frame exists.
  - Treat check limits as safety margins, never as a way to shape a pose (`ISSUES.md:133-139`).

## 10. Glossary

| Term | Meaning |
|---|---|
| **Action** | One named animation clip stored in the `.blend` file |
| **Bake** | Turn constraints, IK or layered results into plain keyframes on the rig |
| **Contact** | A frame where a foot, hand or prop must stay fixed to the ground or to another object |
| **Control layer** | A copy of the rig with IK targets and helpers, used to pose the real rig and then baked; the real rig's bones and weights never change |
| **Deform bone** | A bone that moves the mesh; the 65 bones of our rig |
| **Donor clip** | The existing whole-body motion an action starts from |
| **Easing** | Speeding up out of a pose and slowing into the next, instead of moving at a constant speed |
| **Facing** | One of the 8 directions a sprite is rendered from |
| **IK (inverse kinematics)** | You place the hand or foot; the solver works out the elbow or knee |
| **Key pose** | A pose that defines the move, such as ready, wind-up or hit; the frames between are filled in |
| **Layer / offset** | A change added on top of a clip, which leaves the clip's own motion underneath |
| **Mask** | The set of bones a layer is allowed to affect |
| **NLA** | Blender's clip stack, where clips can be layered, mixed and faded (Non-Linear Animation) |
| **Rest pose** | The bind pose the mesh was skinned in; retargeting has to account for rest-pose differences |
| **Retarget** | Transfer motion from one skeleton to another |
| **Root motion** | Travel of the whole character through the world, as opposed to motion in place |
| **Socket** | A named point on a prop (grip, tip, strap) that hands and checks refer to |
| **Slot** | One entry in the game's animation table for a state; the frame budget comes from the slots |

## Appendix A: Blender 4.4 code

[`tools/anim_cookbook.py`](tools/anim_cookbook.py) holds every helper this playbook names.

- **How it was verified:** each helper was run headless in Blender 4.4.0 on 2026-09-25, and
  [`tools/anim_cookbook_selftest.py`](tools/anim_cookbook_selftest.py) re-checks all of them against
  the CC0 files in `shared_humanoid/assets/`.
- **Status:** the isolated [walk pilot](shared_humanoid/candidates/playbook_walk_pilot/README.md)
  imports the retarget, layer and bake helpers; the V2 contact trial remains unapproved. No
  equipped combat builder has used the full pipeline yet.
- **When to re-run the self-test:** after any Blender upgrade. It writes only to a temporary folder.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/tools/anim_cookbook_selftest.py
```

Run it at low priority, the way every other Blender job on this machine runs.

| Helper | Use | Self-test result |
|---|---|---|
| `play(rig, action)` | Show an action; mutes NLA and sets the slot | used throughout |
| `write_keys(name, owner, keys)` | New action from key lists; 16x faster than `keyframe_insert` | used throughout |
| `replace_keys(action, keys)` | Overwrite curves inside an action (polish passes) | overwrote a keyed bone |
| `retarget_action(src, tgt, frames, name)` | Library clip onto our rig ([5.2](#52-retarget-library-motion-onto-our-rig)) | single-child joints 0.000°, worst 6.2° |
| `joint_direction_error(src, tgt, frames)` | Measure a retarget against its donor | reports local copy at 10.7° / 20.0° |
| `layered_rotation`, `layered_location` | Posture plus a share of the donor's motion ([5.3](#53-layer-offsets-onto-the-donor-dont-overwrite-it)) | error under 0.00002° |
| `bake_options`, `bake_to_action` | Flatten constraints, IK and NLA into plain keys | 0.4 µm error, constraints cleared |
| `pole_angle(base, tip, pole)` | IK pole angle for a 2-bone chain | -90.00° on the leg test |
| `attach_child_of`, `release_prop` | Grip and let go of a prop ([5.4](#54-weapons-shields-and-other-props)) | no jump, no drift |
| `save_pose_json`, `load_pose_json` | Key poses as data ([5.1](#51-files-names-and-provenance)) | exact round trip |
| `world_mesh`, `overlap_pairs` | Intersection checks on skinned meshes | runs (arm/body seams overlap even at rest; compare against a rest baseline) |
| `stance_drift`, `joint_angle` | Foot sliding and joint limit checks | runs |
| `contact_sheet(paths, cols, out)` | Tile review frames without Pillow | 2x2 sheet built |
| `spring_chain_keys` | Follow-through on loose parts, no add-on | overshoots and settles within 1 mm |

**Blender 4.4 facts that caught us out in testing:**
- **One action, one layer.** A 4.4 action may have only one layer. `action.fcurves` works only on
  the first slot and is removed in Blender 5.0; reach curves through the channelbag
  (`ac.channelbag`).
- **`nla.bake` works headless.** Pass `only_selected=False`: its default bakes only the selected
  bones. `BakeOptions` has no defaults, so all 12 fields must be given (`ac.bake_options`).
- **Where constraints go.** Put Floor constraints on IK targets, not on bones: on a pose bone it
  clamps only the bone's head and detaches the foot. On this rig the `Head` bone's +Z axis faces
  forward, so Damped Track uses `TRACK_Z`.
- **Some operators fail headless.** `constraint.childof_set_inverse` needs an active object; set the
  inverse matrix by hand, as `ac.attach_child_of` does. `graph.euler_filter` fails its poll check;
  use `matrix.to_euler(order, previous_euler)`.
- **Pose Library.** `poselib.create_pose_asset` works headless only with
  `asset_library_reference='LOCAL'`, and `poselib.apply_pose_asset` fails its poll check. Use
  `rig.pose.apply_pose_from_action`, with no bones selected or it changes only the selected ones, or
  use the JSON helpers.
- **Keyframes.** Handles stay at (0, 0) after `foreach_set` until `fcurve.update()`, and keyframe
  references taken before `update()` are stale afterwards. A `CYCLES` modifier loops a curve
  exactly. A `STEPPED` modifier with `frame_step = 2` holds every other frame ("on twos") without
  rekeying.
- **Rendering.**
  - Workbench, EEVEE Next (needs the GPU) and Cycles on the CPU all render headless.
  - The factory default view transform is AgX; set `Standard`.
  - The factory pixel filter is 1.5 px; the sprite export uses 0.75.
  - "Render Result" has no pixels headless: write files and reload them.
  - Pillow is not bundled with Blender's Python, but numpy is.
- **`BVHTree.FromObject` works in object space.** Build world-space trees from evaluated meshes, as
  `ac.world_mesh` does.

## Appendix B: Sources

**Motion research**
- Goel et al., *Iterative Motion Editing with Natural Language*, SIGGRAPH 2024:
  [arXiv 2312.11538](https://arxiv.org/abs/2312.11538). Operator list from its released
  `llm/prog_prompt3.py`.
- *Re²MoGen*, 2026: [arXiv 2604.17807](https://arxiv.org/abs/2604.17807).
- Li et al., EMNLP 2025 Findings: [arXiv 2505.21531](https://arxiv.org/abs/2505.21531).
- Kovar, Schreiner and Gleicher, *Footskate Cleanup for Motion Capture Editing*, SCA 2002:
  [PDF](https://graphics.cs.wisc.edu/Papers/2002/KSG02/cleanup.pdf).
- Ikemoto et al., *Knowing When to Put Your Foot Down*, I3D 2006.
- Winter, *Biomechanics and Motor Control of Human Movement*, table 4.1 (segment mass fractions).
- [Kimodo constraints guide](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/constraints.html);
  [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/).

**Historical texts** (read in translation)
- Maurice, *Strategikon*; Leo VI, *Taktika*; *Peri strategias*; *De velitatione*: George T. Dennis's
  translations ([archive.org](https://archive.org/details/maurice-strategikon-dennis-1984)).
- *Praecepta militaria* and Nikephoros Ouranos' *Taktika*: Eric McGeer, *Sowing the Dragon's
  Teeth*, 1995 ([archive.org](https://archive.org/details/sowing-the-dragons-teeth)).
- Anna Komnene, *Alexiad*, tr. Dawes ([Wikisource](https://en.wikisource.org/wiki/The_Alexiad)).
- John Kinnamos, tr. Brand 1976 ([archive.org](https://archive.org/details/brand-1976-kinnamos-12th-century)).
- Niketas Choniates, tr. Magoulias ([ToposText](https://topostext.org/work/781)).
- Michael Psellos, *Chronographia*, tr. Sewter
  ([Fordham](https://sourcebooks.fordham.edu/basis/psellus-chronographia.asp)).
- Robert of Clari on the Fourth Crusade
  ([De Re Militari](https://deremilitari.org/2014/01/robert-of-claris-account-of-the-fourth-crusade/)).
- D. Sullivan, *Siegecraft*, 2000, for Heron's hand siphon
  ([PDF](https://terpconnect.umd.edu/~sullivan/Siegecraft.pdf)).
- Anastasiadis, "On handling the menavlion", *BMGS* 18, 1994.
- Fabricius on the Dane axe
  ([PDF](https://combatarchaeology.org/wp-content/uploads/2014/10/The-Dane-Axe-pdf-version1.pdf)).

**Pictures to look at** (reference only, never traced)
- Madrid Skylitzes, 12th century:
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Madrid_Skylitzes). Its
  [banners](https://commons.wikimedia.org/wiki/Category:Depictions_of_banners_in_the_Madrid_Skylitzes)
  are useful for the Icon Bearer.
- Vat. gr. 1605, fol. 36r, the hand fire tube: [DigiVatLib](https://digi.vatlib.it/view/MSS_Vat.gr.1605).
- Warrior-saint ivories and frescoes are idealised: use them for the look of the gear only.

**Videos to watch** (reference only, never traced)
- **Byzantine reenactment:** [Protospatharii](https://www.koryvantes.org/protospatharii), the
  Byzantine section of Koryvantes.
- **Early-medieval spear, shield and Dane axe:** [Roland Warzecha (Dimicator)](https://www.youtube.com/user/warzechas).
- **Spear throwing and axe, saga-based:** [Hurstwic](https://www.hurstwic.org/history/articles/manufacturing/text/viking_spear.htm).
- **Horse archery:** [Kassai](https://www.youtube.com/watch?v=a0opKAKbyJw) and
  [Lukas Novotny](https://www.youtube.com/watch?v=Sa9unIS8FEo). These are modern sport methods, not
  Byzantine reconstructions.
