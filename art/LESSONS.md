# Dated lessons

Repeatable lessons from individual rounds, one dated section each (TRACKING.md: "Dated lessons go
to art/LESSONS.md"). A lesson is a local measurement with its round named, not a universal rule;
recheck it before relying on it.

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
