# R38 natural arm-drive correction

The author rejects R37 D's awkward robotic motion, small arm excursion and deep
chair-like squat. The requested action is a substantial arm-driven shove into
soil, downward/backward handle leverage to free the dirt, then extraction. The
body should bend forward and put weight over the shovel while the hips stay
higher. The original entire right overhand and left underhand grasps remain
protected.

R37's safe-joint result did not establish useful choreography. Freezing the
shoulder line limited the chosen arm stroke; the artificial post-burial rejoin
then made the worker retract/reposition before a shallow lever. Its large
preparation pelvis drop and side bank read as sitting in a chair. Those are
implementation failures, not physical necessities of the rig.

R38 must change the body and tool path together: high hips, soft planted knees,
forward hip hinge, meaningful shoulder/elbow travel, direct entry into levering
and dirt extraction. Original grasps/fingers/rests/weights/assets/physical caps
remain unchanged. Source-relative guards still apply; unreachable targets must
change the path rather than bend wrists or reset physical calibration.

Review the first connected native force stroke from at least four directions
before investing in a complete export package. A prefix is explicitly partial;
the final requested action still needs continuous leverage, loaded lift and
recovery. Actual native images, grasp safety and equipment surfaces are distinct
evidence. A larger numeric displacement is not naturalness approval.

Primary tool-mechanics reference: Iowa State Extension's
[Digging Smart](https://yardandgarden.extension.iastate.edu/article/1994/3-23-1994/digwemst.html)
describes driving from the handle end, then pressing the handle down toward the
worker to lever soil upward. CCOHS's
[Shovelling](https://www.ccohs.ca/oshanswers/ergonomics/shovel.html)
describes forward weight transfer, loosening before lifting and keeping the
load close. Shoulder/elbow choreography is an animation adaptation of those
mechanics; neither reference defines this rig's physical caps or validates a
generated pose.

## Development review

The E shove prefix removes the preparation squat and keeps the shield at its
original spine-relative mount. All 76 rendered samples were reviewed from four
directions. The arms unfold and the blade enters the ground, but the torso is
almost horizontal from the start and barely moves. The projected arm stroke
still lacks a convincing forceful beat. E is partial development evidence,
not a complete dig or an approved animation.

Contact provenance is separate from anatomy provenance. The entire locked
contact matrices are those in the corrected BOTH seed
`dig_complete_r36_motion/out/initial_both_bind_seed.blend` (a46cb7f3…c9d2f5b),
which match the preceding R36/R37 contact convention. Literal p14 supplies
the original assets, rest geometry, anatomy calibration, fingers and feet;
its live contact matrices differ from that corrected seed. Preserve both
the strict-p14 diagnostic and the seed-relative contact audit. Do not describe
seed-relative contact success as literal p14 contact success.

The first lower-hand-pivot lever targets overreached the right arm. Moving
the pelvis horizontally then exceeded the planted left leg's reach. These
refusals require a better lever path, not longer limbs or bent wrists.

## R complete action and loaded-lift regression

R (`recipe_full_r.json`, `out/hoplite_natural_arms_r38_r.blend`) covers the
complete 4.9-second shove, lever, loaded lift, side toss, empty unwind, return
and reset. The saved scene has 295 integer frames and 589 full/half samples.
Its raw mechanical receipt is preserved. World-Z palm sign is unsuitable as
the sole role test after common rigid tool/hand tilting: the exact shovel-frame
full grasp, palm/channel orientation and station proof is recorded separately
in `out/independent_r_role_reference.json`. The corrected mechanical receipt
passes without changing physical caps or calibrating against the candidate;
it does not grant surface or author approval.

The equipped R sweep is genuinely refused. Left forearm centreline enclosure
occurs at frames 116–268; the full sweep reaches 184 enclosed dominant forearm
skin vertices. Right-arm/shield crossings occur at frames 1–33 and 118–295.
`out/independent_r_geometry.json` preserves these findings. At contact to
burial, fixed hip height still permits 3.64 cm of right-shoulder descent against
5.30 cm of wrist descent. Only 31.3% of that vertical wrist travel and 13.8% of
shaft-axis travel is shoulder-relative arm motion. Right-elbow descent of
5.69 cm and extension of 9.48 degrees are not proof of a forceful arm-driven
stroke.

R saved before its report writer failed to convert a relative output path
against the absolute repository root. Preserve `out/build_r.log` and
`reference/build_cycle_r_postsave_metadata_error.py`.
`out/build_r_recovered.json` reads the saved scene to recover metadata only;
the original in-memory fit rows were unavailable. Path formatting was corrected
for subsequent builds, without replaying or altering R's native motion.

O's independently raised tool (14 cm upward, 2.5 cm world-Y) against a
10-degree torso rise produced a loaded-lift regression with 183 enclosed left
forearm skin vertices. V is a distinct static test from the L lever pose:
common upper-body/tool transport through a -10-degree spine-01 world rotation
keeps contacts and physical guards, but still retains 16 enclosed skin vertices
and 305 left coat crossing pairs. Both V before/after centreline counts are
zero; its before/after enclosed skin count is 16. Do not imply that V replayed
O or removed every surface collision merely because its centreline is outside.
`out/loaded_cotransport_v.json` explicitly refuses enclosure and surfaces.

W's complete controller uses common loaded transport and zero independent
world lift. It is currently building, not a style or surface pass. Preserve
R/O/V failures and inspect the actual saved W action independently before any
final review claim. The body-action writer remains candidate-only retargeting
input, not an approved shared bank or an installed action. Final W pins and
findings belong in a later root-owned append.
