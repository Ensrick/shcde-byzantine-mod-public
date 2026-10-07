# Varangian extended, accelerating overhead R3

PROPOSED; author verdict pending. Baseline is R2 (`c5ddc40b`), whose sword-edge
correction remains protected. Author requested an opening elbow in preparation,
full extension during delivery and a blow that gains speed rather than weakens.

Preserve the existing complete Vanguard-derived choreography and original hands,
appearance and equipment. Right elbow opens about the measured existing bend
plane: 35 degrees of remaining flex at peak preparation, 4 at delivery. Carry
the upper arm farther forward through the hit so the straightened arm reaches
out toward the opponent rather than finishing tucked beside the body. Original
bone lengths, local scale and the hand's wrist-relative basis stay intact.

Retiming is coherent across the complete body and all rigid props. Measure the
edited blade-tip path, invert its cumulative arc length and schedule the delivery
with `distance = .2*u + .8*u*u`: speed increases until delivery, followed by
follow-through and full guard recovery. These are kinematic motions, not simulated
impact force. Independently measure saved tip speeds instead of claiming that a
faster playback setting produces acceleration. Refit only a constant sword roll
to the edited cutting plane; the sword remains rigid in the same grasp.

The first diagnostic showed why elbow-only extension was insufficient: its
straight arm finished beside the body. Those body/observation files are retained
as `.diagnostic-v1` and the first `proof/` directory. They were not presented as
the completed result. The current body adds the forward shoulder carry and uses
`proof_reach/`; never confuse the two candidates or their evidence.

Run serially with headless Blender 4.4, two threads, BelowNormal priority:
`motion.py`, `verify_motion.py`, `review.py -- proof`, then `cloth.py` for a fresh
native Cloth solve. Re-run saved motion and equipped checks on the final cloth
scene, render `review.py`, locate contacts with `contact_locations.py`, and run
bundled Python/Pillow `package.py`. Inspect every full phase sheet before sharing.
Generated artifacts live at `art/varangian/review/sword_power_r3/`; frozen receipts
sit beside these portable scripts. No original source scene is rewritten.

Numeric hinge/reach and trajectory checks are scoped observations, not clinical
joint limits or universal anatomy certification. Visual review must include the
whole arm and blade at windup, contact and recovery. Native cloth is newly solved
for the changed action. No sprite export, runtime changes, installation or game
testing is part of this round.

## Saved candidate checks and visual review

Final scene/hash are in `manifest.json`. Reopened 193 quarter-frame observations
give mean tip speeds of 3.431, 6.863 and 10.293 m/s across the three delivery
thirds. Elbow flex is 35 degrees at windup and 4 degrees at delivery; the final
shoulder-to-wrist reach is 99.94% of the two bone lengths. Blade cutting-plane
mean error is 1.863 degrees, maximum 3.439 during descending delivery. Speed is
measured until delivery; deliberate braking occurs in follow-through. No impact
physics or muscle-force claim is made.

97 saved poses retain original fingers (maximum basis error `9.54e-7`), original
mesh positions, and intended rigid mounts (matrix error `3.19e-6`). Maximum
shortest-arc half-frame bone rotation is 10.98 degrees in the faster blow. 49
integer-frame equipped checks have no sword/shield crossings. Other weapon
contacts are localized at `hand_r`: skin/handle within 12.2 cm, armor at the grip
within 7.6 cm. Shield/armor contacts remain at `lowerarm_l`. The armor object
contains wrist pieces; its name alone does not locate a crossing at the chest.
These are sampled surfaces, not a continuous collision, containment or all-limb
clearance certificate. New cloak uses an actual native solve, but cloak contacts
have visual coverage rather than a separate triangle report in this round.

The native simulation and scene save completed successfully before a report-only
name collision (`base` reused for a shape key) interrupted the last report write.
The script is corrected. `recover_cloth_receipt.py` reopened the actual saved
scene and verified both complete 73-frame frozen native bakes before binding its
hash; simulation was not falsely inferred from a partial log or rerun unnecessarily.

Opened all 25 phases of the final side, quarter and game-camera sheets, the body
windup/delivery side proofs, and the matched comparison. Comparison source frames
41/59 and candidate frames 43/55 correspond to windup/delivery; identical side
camera, lighting, resolution and framing. The larger reach and lower elbow bend
are visible. Final full-action views include fresh cloth and complete return to
guard. Phase sheets plus encoded timing checks are not full-speed playback or
author approval. Each full GIF has 25 phases, 1.7 seconds including a final 0.1 s
review hold. Media remains under the generated round folder.
