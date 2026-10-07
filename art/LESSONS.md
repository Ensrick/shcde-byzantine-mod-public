# Dated lessons

Repeatable lessons from individual rounds, one dated section each (TRACKING.md: "Dated lessons go
to art/LESSONS.md"). A lesson is a local measurement with its round named, not a universal rule;
recheck it before relying on it.

## 2026-10-06: natural legs and boots in a walk (Varangian one-handed walk R2)

- The Quaternius UAL walk clips (Walk_Loop, Walk_Formal_Loop, Walk_Carry_Loop) retargeted to the shared humanoid all
  hold the toe joint 6.4 degrees past its bind angle (foot-to-ball 30.7 against 24.3) in flat stance, and the approved
  Varangian rests carry it too; the boot kinks at the ball. Reset the toe joint to bind in stance and bend it only
  while the heel rises with the ball on the floor.
- The three UAL walks share one ankle path (same stride, 0.62 m step); they differ only in pelvis height. Walk_Carry_Loop
  is the same steps slowed from 1.33 s to 2.0 s with the pelvis 3-8 cm lower, which is where the 33-45 degree loading knees came
  from. Setting the pelvis height from a stance-knee target (about 9 at heel strike, 16 at loading, 7 at mid-stance)
  gives natural knees on the same feet.
- A reach limit of 99 % of the straight leg forces at least 16 degrees of knee bend on this rig; 99.5 % forces 11.
  Use the leg length at the bend you actually want (5 degrees here).
- When a straighter stance leg makes the trailing foot unreachable at push-off, pivot that foot about its ball
  (more heel rise) instead of lowering the pelvis.
- A knee-plane term (knee in the plane of hip, ankle and boot direction) removes the outward bow, but use a fixed
  per-side boot direction: the swing foot's own heel-to-toe direction flips when it points down, and the leg solve
  then twisted the swing knee 150-250 mm out of plane.
- The trousers and the quilted skirt are one mesh (Varangian_Armour_Torso, two materials). A forward-swinging thigh
  pierces the front skirt panels. Letting the front panels follow the thigh (0 at the belt to 60 % at the hem) cleared
  it; letting the back panels follow pushed them into the baked mantle; tucking the trousers under the skirt per frame
  flickered at the hem edge (vertices switching between tucked and visible).

## 2026-10-06: walking with a one-handed weapon and a Cloth cloak (Varangian one-handed walk R1)

- The approved one-handed rest carry (sword or axe hanging at the right side) crosses the right shin
  once the legs walk: up to 297 blade/leg triangle pairs at frames 16-44 with the rest arm unchanged.
  Holding the arm 5 degrees wider and turning it 12 degrees outward about the upper-arm axis cleared
  both weapons (nearest point 89 mm sword, 69 mm axe) without touching the wrist. Tipping the weapon
  at the wrist instead pushed the sword pommel into the bracer (12 pairs).
- The approved one-handed rest scenes keep the shoulder wrap, back mantle and chest clasp unparented
  at the world origin. Turning `Shared_Humanoid_Height` for other facings leaves the cloak behind (it
  vanishes behind the body in a rear view). Parent baked cloak/clasp copies to the turntable, or turn
  the camera, before comparing those scenes from other angles.
- A native Cloth cloak driven by a looping walk did not settle into an exact period: over ten cycles a
  few hem vertices still differed 3-40 cm from cycle to cycle (multithreaded solve with collisions;
  two identical runs gave different histories). Choosing the cycle closest to its predecessor (at most
  6 cm in the last 15 frames) and cross-fading into the predecessor closed the loop with a 13-16 mm
  closing step against 9-10 mm per frame elsewhere.
- UAL2 Walk_Carry_Loop is asymmetric: the left heel stays down to frame 13, the right heel rises
  through mid-stance. Averaging each side with the mirrored other side half a cycle later moves the
  ankles at most 10 mm and gives a symmetric gait.
- A per-frame floor shift taken from the lower of the two boots jumps when the lowest boot changes
  (8 mm at frame 30 here). Seat each boot with one constant offset during its flat stance and let a
  smoothed per-boot lift only stop the sole sinking.

## 2026-10-05: ragdoll deaths look stiff when Bullet limits are tighter than the rig's guards (Varangian forward death R2)

- The Varangian R2 ragdoll (art/varangian/review/danish_death_physics_r2/physics.py) limited the
  spine to +-7 degrees per segment, hips to +-45, shoulders to +-45 and wrists/neck to +-5. The
  author called the resulting forward fall "too stiff". Setting shoulder, hip and ankle limits to
  the rig's own native guards (calibration `limits_deg`, Proximal and End), spine to +-15 per
  segment, wrists to +-30 and lowering damping raised measured joint travel from knees 15 to 110
  degrees, shoulders 47-62 to 82-103, trunk 24 to 47, wrists 9 to 37, with the fall still done in
  about 1.3 s. Match the ragdoll to the native guards before tuning the push.
- A held weapon's mass centre is not the hull's volume centre. A greataxe balances toward its head;
  half the mass at the head-end centroid, half along the haft, made it tip and tumble.
- Blender's Bullet world ignores a keyframed `rigid_body_constraint.enabled`: a grip keyed off at
  frames 20, 27 and 34 gave identical trajectories (the axe merely fell at the hand's speed). Use a
  permanent FIXED grip with `use_breaking`; on this rig a `breaking_threshold` of 0.3 broke when
  the axe end struck the ground (frame 24); 1, 3, 8, 20 and 50 never broke.
- When a held prop changes from hand-following to physics, ease it during the frames before the
  release, not after: easing after the break blended toward a hand copy that kept falling, and the
  axe went 44 mm under the floor (caught by verify.py's floor check).
- A small forward tip (6 degrees, 0.36 m/s) let him settle kneeling for 2 s before toppling; the
  game shows only about 1.7 s of death motion. Compare a few push strengths by when the head
  reaches the floor before running cloth and renders.

## 2026-10-05: a struck onset for a ragdoll death (Varangian forward melee death R3)

- Quaternius UAL1 Hit_Chest starts at the impact pose and recovers to upright by its frame 10, so the
  strike is each bone's offset from the clip's last frame, not from its first. Offsets measured on the
  shared humanoid: pelvis 10, spine_02 and spine_03 10 each, neck 7, head 13 degrees.
- Layered on the approved carry for the trunk and head only (arms keep the weapon grip), snapped in over
  1.5 frames and partly recovered before the ragdoll handoff, the rebound carries him into a forward fall.
  At 1.5x the head moves 307 mm back in 0.05 s, which reads at sprite scale; 1.0x gives 213 mm.
- Retarget with anim_cookbook.retarget_action onto a disposable proxy of the same rig and read local pose
  quaternions (danish_forward_death_r3/prepare_hit.py). Audition candidates first with
  `tools/animation.ps1 render --source ual1 --actions Hit_Chest`.

## 2026-10-05: a strike that reads as a jump cut (Varangian forward melee death R3 to R4)

- Do not snap into a hit clip's first frame. UAL Hit_Chest starts at the impact pose (games crossfade into it);
  R3 reached it in 1.5 frames and the held axe jumped 297 mm in one frame. Drive the blow in over about five
  frames on an ease-out curve, trail the head and neck by a frame, and keep the clip at 1.0x.
- Review GIFs must sample at or below the game cadence (about every 2 frames for a 24-phase death). At every
  6th frame a five-frame strike lands between two GIF frames and reads as a cut either way.
- Inspect the onset at every frame and run a pop detector (danish_forward_death_r4/pop_detect.py: per-frame
  world step of key bones and props against the surrounding nine frames) before showing a death.
- At the kinematic-to-dynamic handoff this Bullet setup kept the uniform shove but not the keyed lean: the head
  went from 69 to 31 mm per frame. Shape the authored onset to arrive at the speed the ragdoll continues with.
- Bullet's generic-joint angle split reaches shoulder poses the native Proximal control cannot; at the native
  +-110/75/100 the fitted right arm sat on three limits for 233 rows, missed by 115 mm and the floor fitting lifted
  the whole body 101 mm. A margin (+-95/60/85) cut that to 51 mm and 47 mm. Watch the maximum floor lift: it
  hides limb-fit failures as a whole-body float.
- These pipeline scripts chain statements with semicolons on one line. A `#` comment added inside such a line
  silently removes the rest of it; put comments on their own lines.
