# Varangian deeper overhead sword backswing R4

3D-APPROVED 2026-10-07: "Great! Next?"; candidate f4a9da28. Latest request: "Have him ready the strike backswing even further overhead so the tip practically points back behind him at the peak of his backswin."

Baseline is the R3 extended/accelerating overhead, commit 82958eac, whose saved scene SHA-256 is `291eeb1adc69328444c7eb1ab4604f10862d24db98f39b5ce6571b5b6d05bf1e`. This round reproduces that recipe from the same protected R2 source and original Vanguard R53 body donor, changing the upper-arm preparation curve. At source phases 41/45 it carries 60 degrees instead of 15. The entire arm rotates about the shoulder in the cutting plane; the blade stays rigid in the original grasp. The 35-degree windup elbow and 4-degree delivered elbow are preserved. Original fingers, wrist-local basis, bone lengths, geometry and materials remain protected.

The larger sword-tip arc is rescheduled with the same `.2*u + .8*u*u` distance law over target frames 43–55; complete body and rigid equipment share the phase map. Refit only a constant shaft roll to the changed cutting path. A fresh native Cloth solve runs frames 1–73 with sewn neckline, gravity, body/weapon/shield collision and self-collision, then freezes per-frame samples. Original-source cloak is hidden after the new solve. No impact-force or muscle simulation is claimed.

The initial diagnostic tested the rotation in the opposite direction and left the tip in front. Its body/manifest/motion plan and two peak images remain under `.diagnostic-v1`; this rejected diagnostic is not the displayed result. Corrected side and quarter peak images were opened before the fresh cloth and full render.

Run headless Blender 4.4, two threads, BelowNormal priority, one worker at a time: `motion.py`, `review.py -- peak`, `cloth.py`, `verify_motion.py`, `review.py -- check`, `contact_locations.py`, `review.py`; bundled Python/Pillow `package.py` packages complete 25-frame views. Generated scenes/media/receipts are under `art/varangian/review/sword_backswing_r4/`, a local artifact-store junction. Tracked copies of the portable receipts sit here. Prior scenes are not rewritten.

## Saved checks

Final candidate SHA-256: `707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045`. Reopened 193 quarter-frame observations: peak blade direction `[-0.21476902067661285, 0.9295860528945923, 0.29957303404808044]` (actor faces -Y, behind is +Y), tip at `[-0.403183251619339, 0.9080811738967896, 2.0165693759918213]`. Blade is about 17 degrees above horizontal and points behind. Windup/delivery elbow flex is 35/4 degrees. Delivered arm reach is 99.94% of the two bone lengths. Mean delivery-third tip speeds are 4.634, 9.269, 13.905 m/s; descending cutting-plane error mean 0.720, maximum 1.723 degrees. These are kinematic saved-scene observations.

97 half-frame poses: original mesh position hashes unchanged, finger matrix error 1.04e-06, rigid mount error 4.01e-06, largest shortest-arc half-frame bone rotation 14.55 degrees. 49 integer-frame equipped surface checks show no sword/shield or sword/head/helmet crossings. Contact locations and full-action visual coverage are recorded separately; these are sampled triangle surfaces, not continuous collision, containment or anatomical certification. Cloak contacts receive visual review rather than a separate triangle report.

No sprite export, runtime change, installation or game launch. Runtime acceptance remains pending.

## Visual review and media

Opened the corrected side and quarter peak images, all 25 phases of final side,
quarter and game sheets, and the matched R3/R4 windup/delivery comparison.
Windup tip now points back close to horizontal; the comparison shows unchanged
forward delivery reach. The cloak remains sewn at the neckline through the
changed motion and full guard recovery is included. The contact-location report
has 178 records; all weapon crossings are nearest `hand_r`, within 12.13 cm of
the wrist. This locates handle/gripping-hand contacts instead of inferring chest
injury from an armor object's name (the torso object includes wrist components).

Three GIFs each have 25 phases and 1.7 seconds, including a final 0.1-second review
hold; hashes/timing are bound in `media_receipt.json`. Full phase inspection and
encoded timing checks are not full-speed playback or author approval. The early
contact diagnostic used the wrong `head` bone name and failed before observations;
the repaired run used the actual `neck_01` and completed. The saved equipped audit
covers head/helmet meshes separately. The location script now reuses per-frame
body surfaces for efficiency, without weakening that saved head/helmet coverage.

## Author verdict

2026-10-07: "Great! Next?" approves the shown complete R4 overhead strike.
No sprite export, installation or in-game acceptance is implied.
