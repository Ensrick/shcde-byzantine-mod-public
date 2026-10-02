# Sentinel standing arm-chain study R2

The author rejected R1: "His arms are still mangled, and is this normal
standing?" The previous comparison used **walk frame 1**, not normal standing.
R1 remains an immutable rejection checkpoint, not approved movement.
This round addresses one **static standing carry** before any new loops.

## Diagnosis and reference

The actual standing idle/rest also folds the free arm behind the shoulder.
`probe.py` renders R1 walk, actual standing idle/rest, and retargeted original
Quaternius CC0 `Idle_Loop`, with separate unobstructed shoulder-to-hand views.
Arm selections were established as nonempty in R1's colored skin/sleeve proofs;
R2 checks evaluated forearm/hand selections of 1,397 left and 1,414 right vertices.

The old solver's left "straight wrist" was its bind orientation. Actual
wrist-to-four-MCP landmarks point 116 degrees away from the forearm in that bind.
The earlier R1 walk passes a bind-relative wrist error while the actual landmark
angle is **119.24 degrees**. Standing rest frame 12 measures **115.90 degrees**.
The independent original human-authored `Idle_Loop` measures 10.06 left and
12.08 right by the same diagnostic. This direction measurement detects the
rejection; it is not a complete wrist flexion/deviation or skin-strain test.

Original source: `art/shared_humanoid/assets/UAL1_Standard.glb`, Quaternius, CC0,
SHA-256 `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
License/provenance are recorded in `art/shared_humanoid/ANIMATIONS.md` and
the asset's existing credit entry. No new download or material is introduced.

## Static correction

`standing.py` transfers the complete original shoulder/arm rotations into the
current torso frame, preserving the existing standing body. It lowers the
shoulders, flexes the bow elbow forward (80 degrees), calibrates the wrist from
actual MCP landmarks, and rolls each forearm with its hand following. The free
shoulder has a 12-degree outward and 6-degree forward adjustment to clear the
fixed hip quiver, selected from bounded source-relative trials.
This replaces the rejected arm solution rather than moving a detached hand.

Only eight clavicle/upperarm/lowerarm/hand rotations change relative to
`Sentinel_Standing_Rest` frame 12. Source geometry, UVs, weights, rest skeleton,
materials, prop mounts, finger-local transforms and all original actions stay
unchanged. Torso/head/hips/legs/feet retain the standing-rest pose. The existing
sideways archer body posture and downward gaze are preserved, not newly approved.
Temporary upright-torso and finger-identity studies were diagnostic only;
neither is included in the saved candidate.

`save.py` writes a separate two-equal-key action
`Sentinel_Standing_Carry_R2_Study` into `Sentinel_Standing_Carry_R2.blend` through
a fresh source reopen. It is a static proof, **not an idle loop**. Equipment
dressing and material tint are applied only at review time through the existing
Sentinel/Hoplite renderer. No runtime renderer or sprite inputs were changed.

## Checks and review scope

`audit.py` fresh-reopens the scene and compares geometry/UV/weights/mounts,
rest skeleton, original action curves, protected pose channels, and bone
locations/scales. It compares actual wrist/MCP directions with the original
human clip and rejected R1. Final measurements and evaluated surface contacts
are in `audit.json`; both wrist landmark directions align with their forearms.
The final fresh-saved check reports 0 selected forearm/hand surface pairs with
the torso or quiver on both sides, 0 bow pairs with the tested body/legs/feet/
quiver, and 0.000075 mm socket-center discrepancy. All seven preservation
checks pass. Coverage remains this one static pose.

The initial natural free-arm study intersected the hip quiver (266 surface
pairs) despite clearing the torso. A 12-degree outward-only adjustment retained
144 pairs and was rejected. `clearance_trials.json` records 35 bounded static
trials and the final outward/forward combination. The saved result is checked
again before delivery. Only the final regenerated saved-pose previews apply.
The contact check includes forearms/hands versus torso/quiver and the bow versus
body/legs/feet/quiver. Upper-arm garment seams, continuous movement, containment,
hand self-contact and all transition states remain unverified; static metrics
do not establish a natural-looking complete animation.

Cycles/atlas-light review: matched front, true camera side, three-quarter and
back whole-figure views; separately labeled unobstructed close arm views.
The torso is sideways in its saved archer stance, so camera-side and anatomical
side differ. Reference and rejected images are diagnostics, not quality approval.

**Status:** R1 walk/run rejected. R2 static standing proof pending author review.
No fresh walk/run/idle loop, sprite export or installation in this round.

Reproduce: `run.ps1` for diagnostics, `-Script study.py` for the source-chain
and finger comparison, `-Script standing.py`, `-Script save.py`,
`-Script audit.py`, `-Script review_saved.py -Extra @('before')` and `after`.
Run `compose.py` with the bundled Python/Pillow for the compact comparison.

Repeatable lesson: a bind-relative quaternion and zero surface intersections
can conceal a reversed hand. Compare actual wrist/MCP directions and dorsal
facing to the forearm, inspect the entire shoulder-to-hand chain, and keep
standing versus movement action/frame identities explicit in every preview.
