# Hoplite R22 arm-drive study

State: **PROPOSED**, pending author review. This is a focused 2.7-second empty
approach, press, lift and recovery study, not a finished soil digging action.
Review media and portable evidence are in `../../review/dig_arm_drive_r22/`.
Installed dig/fill remains B4; no sprite export, game install or new approved
shared dig bank was produced.

The author rejected R21's body pumping and asked for more arm motion, using the
right elbow's room to push the shovel. A natural left-hand slide may be tried
later if necessary, but the current instruction is to review arm motion first
without changing the wide grip spacing. Both complete hand-to-shovel matrices,
finger poses and shaft stations therefore remain the approved p14 values.

## Source and actual change

Source: R20 primed v14, tag `hoplite-dig-primed-v14`, commit `6e98a28b`.
The exact starting and final pose, repaired model, native rests, UVs, weights,
finger bases, original limb lengths and planted ankle transforms are preserved.
R20 rejected stroke keys and R21's motion are not author-approved donors.
The original CC0 KayKit tools footage and primary technique/provenance from
`../dig_motion_r21/reference/research_receipt.json` remain reference evidence;
their narrower grip and near-vertical insertion are not copied.

The first isolated endpoint/direct path and the original R21 preparation spent
the right extension too early. The final preparation keeps the right elbow at
137.91 degrees and only creates left elbow slack via the clavicle. Extension
occurs during descent: 105.41 degrees minimum, 110.51 at press. Press body drop
is13cm (R21:25cm), torso change14.72 degrees (R21:23.97). Right wrist movement
after removing torso carriage is13.05cm (R21:4.16cm). These describe motion,
not quality or approval.

The final6cm lowering refolds the right elbow3.95 degrees from approach. The
right fist still stays close to the helmet; actual eye-center distance is22.62cm
at press versus27.02cm in R21. Shaft pitch rises47 to60 degrees and looks more
upright from the side. These remain review points. No axial shaft roll is used.

## Verification and reproduction

`cycle.json` and `build_cycle.py` author the coupled rigid tool/body trajectory.
The copied `arm_solver.py` retains the R20 source-calibrated physical hand axes
and anatomical bounds. It cannot slide/roll/reverse a hand, stretch a limb or
widen limits to fit a target. New path clearances use the same2cm torso/5cm shield
centreline hard minima; final mesh checks and production pixels are separate.

Build headlessly on `../dig_r20/out/key/p14.blend` with `build_cycle.py -- --build`.
Output is `out/hoplite_arm_drive_r22.blend`. Then reopen that saved scene with
`validate_cycle.py -- --out out/reopened_B.json`. All325 full/half samples pass:
integer grip error max0.000846mm, half-frame0.0569mm; geometry/rest/fingers/feet,
source endpoints and the shield's fixed back mount are preserved.

`render_review.py` uses the production Cycles/material/team/light recipe.
The main preview covers41 timestamps in front, right side, three-quarter and
game view. An additional30 diagnostic renders hide only the shield, never save
that change. `assemble_review.py` preserves the exact2700ms loop; every main
render was inspected through contact-sheet pages. Arm crops preserve the view's
occlusions. Same-camera R21/R22 press comparison uses1.20s source frames.

Source under-cuirass skin/sleeve joins persist; the static phase check also sees
additional preparation contacts. All163 native frames have zero right-arm
cuirass/shield or left-arm shield crossings. Left cuirass crossings disappear
through0.883-1.933s; remaining skin contacts use three source triangles plus two
directly adjacent triangles in the inherited sleeve seam region.
Numerical joint/grip checks are not blanket
collision or natural-motion proof. Detailed whole-native-frame contact findings
and independent visual observations are under `reference/`.

`package_review.py` records hashes and makes portable copies of raw receipts.
`raw_receipt` pins the unchanged ignored source report; PNG records refer to
the original render root. Review media, rather than raw render caches, are kept.
Next: author's arm/shaft-angle review, then soil insertion/pry/load/deposit and
full action recovery. A shared body bank follows the completed approved motion.
