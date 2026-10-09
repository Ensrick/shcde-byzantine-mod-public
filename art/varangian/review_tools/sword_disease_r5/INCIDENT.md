# R5: add momentum before death

Author report: R4 was "Pretty good, a little wonky", followed by "Let's try
again, maybe apply a force to the body before death". R4 is preserved at
`9a8af64c3083e11ccb790bcad027be01be4750153e2a06f6e433456d6f562bb4`;
it was proposed, never approved. No game installation was involved.

The new motion uses a short horizontal acceleration pulse in the native Bullet
world over frames 2–6, restoring ordinary gravity at7. This approximates a
forward shove, with force proportional to segment mass; it is not a measured
point-contact impact. Original R4 entry keys are retained.
Masses, appearance, original rig lengths/fingers and passive shield are retained.
The shield still has no rigid body or joint that can feed forces into the body.

Trial A gave the upper body .75 m/s while the feet stayed still. It introduced
unequal proxy displacements and an excessive secondary tumble: raw head height
rose from about .19 m at frame24 to .51 m at90, with over a metre of body travel.
This trial failed before release to the author. Its scene, trajectory, helpers
and logs are preserved under `failed_A_strained_impulse_*`. The guide worker was
stopped by verified owned process ID after a runner-stage transition; other
Blender sessions were untouched. The next trial reduces nominal velocity to
.36 m/s and translates every proxy equally, avoiding that initial joint strain.

Trial B still left raised hips (raw pelvis .441 m). Trial C's forward velocity
seed passed the coarse resting-height checks, but barely changed the early head
travel, so it did not establish the requested push. Both raw physics trials are
preserved; they were not completed candidates (the accompanying stale body bake
belongs to A). The current force-pulse trial reproduces ordinary gravity before
release, adds a forward4 m/s² component only2..6, and turns it off at7. Reopened
native frame sampling checks this independently. Raw head forward travel by8
is compared with the preserved R4 trajectory. Physics output still needs the
original-length bake, equipment checks, fresh cloth and complete visual review.

Raw D reproduces a clearly visible forward shove, with head travel by frame8
about -.111 m versus R4's -.014 m. Its final pelvis remains about .374 m high;
the body-only impact/rest pixels show curled, raised hips. This raw result is
preserved before correction. A smooth body finish over18..48 now blends toward
the preserved R4 low-rest path, carrying the new pelvis travel as a constant
world offset. The actual force-driven beginning0..18 is unchanged; the sword
continues its raw native solve. This is an explicit art guide, not a fully
dynamic body finish. R4 is an unapproved pose checkpoint, not human-reference
proof. Raw and guided rest heights are reported separately by the same gate.

[Blender's rigid-body world documentation](https://docs.blender.org/manual/en/latest/physics/rigid_body/world.html)
describes gravity and effector influence; the exact pulse and its observed
response are local experiment results, not a published human impact model.

| Requirement | Review gate |
|---|---|
| Visible momentum before collapse | Pinned R4/R5 trajectory comparison, reopened actual acceleration keys and complete native render review |
| No renewed flailing or shield-driven motion | Existing body rebound/setup check; all three views through impact, settling and hold |
| Body, gear and cloth remain fitted | Original native bone/length/finger/asset gates, equipped surface samples, fresh native cloth |
| Reviewable complete proposal | Fixed game/quarter/side views, native 30 fps clips; author verdict pending |

Self-review is not independent review or author acceptance. Masses and inertia
remain estimates. The acceleration stand-in, arm guide and passive board
follow are art approximations; sampled contacts do not prove continuous contact
or calibrated whole-system energy. No sprites, runtime, installation or desktop
changes are included.
