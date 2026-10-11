# Late imported armor and native deform helpers

R93 found an equipment-binding failure, not an anatomical/motion failure. Source
arm/glove was bound to the existing calibrated native forearm-twist deform bone;
the full scale armor imported later carried only original lowerarm influence.
With animated pronation, glove/haft moved while sleeve stayed behind. Surface
checks onthe new sleeve caught it, despite unchanged original motion/grip guards.

Identify actual vertex-group coverage onnew clothing before changing joints.
When reusing the existing guarded rig, propagate its existing deform helper route
to late imported skin using the same rest-frame calibration, preserving each
vertex's total influence. Never create/widen anatomical limits onthe trial rig.
Here the exact helper's .25..80% forearm-length smoothstep redistributes original
lowerarm weight into its existing Twist group;289selected/84changed. No geometry,
UVs, material or motion edits. Do not apply twice toalready prepared skin.

Finite eight-pose RED/GREEN probe is recorded in `_work/weight_probe.json`; saved
candidate uses `bind_guarded_sleeve.py`, original coordinate equality and weight
sum checks. Full201pose equipped checks and complete production-material views
are separate gates. This local calibrated rig proof is not a universal human
joint solver. Preserve rejected pose-roll probes as history; they do not belong
in the reproduction route. Imported-arm coverage should also be inspected before
later full-scale actions, even when neutral idles happened tolook correct.
