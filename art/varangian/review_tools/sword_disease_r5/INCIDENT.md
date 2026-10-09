# R5: add momentum before death

Author report: R4 was "Pretty good, a little wonky", followed by "Let's try
again, maybe apply a force to the body before death". R4 is preserved at
`9a8af64c3083e11ccb790bcad027be01be4750153e2a06f6e433456d6f562bb4`;
it was proposed, never approved. No game installation was involved.

The new motion uses a short kinematic drive before native Bullet release. This
approximates an impulse by seeding velocity, rather than claiming a measured
impact force. A coherent rearward drive preserves joint separation at release.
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

| Requirement | Review gate |
|---|---|
| Visible momentum before collapse | Pinned R4/R5 seed comparison, reopened actual authoring locations and complete native render review |
| No renewed flailing or shield-driven motion | Existing body rebound/setup check; all three views through impact, settling and hold |
| Body, gear and cloth remain fitted | Original native bone/length/finger/asset gates, equipped surface samples, fresh native cloth |
| Reviewable complete proposal | Fixed game/quarter/side views, native 30 fps clips; author verdict pending |

Self-review is not independent review or author acceptance. Masses and inertia
remain estimates. Kinematic velocity seeding, the arm guide and passive board
follow are art approximations; sampled contacts do not prove continuous contact
or calibrated whole-system energy. No sprites, runtime, installation or desktop
changes are included.
