# R101 equipped walking

Baseline: approved R90 sword/shield walk, 2cac4251c9b721ff5b3c0b2d2e6630defc28c939473f43550f6fe5eead5c600d.

The complete walking action and original model are unchanged. R85 hand-relative
weapon channels provide the rigid mounts. The right fist carries one javelin;
the shield hand retains the two approved spare channels. Each shaft moves along
its own length only as needed for ground clearance. The sword is sheathed.
Three scenes cover three, two and one remaining javelins. No finger or joint edits.

The first draft referenced an absent drawn-sword object name. It was not presented
or approved. The corrected scenes in the `equipped` workspace hide the actual
`Vanguard_Sword`; all final checks and renders must reference those hashes.

The worst-case three-javelin scene passed 161 half-frame samples: unchanged full
body curves/handles, 79 source mesh/UV/weight/material-slot hashes, original
finger rotations, correct rigid mounts, shaft floor clearance and zero detected
surface intersections against named body meshes, sleeves, shield and other shafts.
The grasping finger/hand triangles are intentionally excluded from the bare-arm
collision target. This is a sampled surface check, not a universal anatomical or
continuous-contact certificate. Fist-to-shaft distances remain diagnostics.

Complete four-angle Cycles material loops are the review deliverable. The reduced
count scenes are prepared copies, not separately visually approved animations.
State: PROPOSED; no sprite export, installation or game launch.
