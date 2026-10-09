# R43 fresh shovel and marked-reference pose

Current saved draft: `out/fresh_end_grip_aj.blend`. Read `manifest.json` before continuing.
This is ONE unapproved static starting-pose study. Costume and actual grasp contacts remain OPEN.
No animation, shared accepted human action, sprites or installation was produced.

The author explicitly discarded the old shovel, pose and animation. The new FBX is a T-grip shovel.
Only character assets, original closed fingers and immutable anatomy calibration come from p14;
the body is rebuilt from the native rest skeleton, with no old dig pose/action transfer.
The old p14 approval remains historical and is retired as the active new-shovel starting pose.

Reference order: 1 left, 2 diagonal front from right, 3 right. Green left leg; yellow left arm;
blue right arm; red right leg. Leg dots are heel/knee/hip, arm dots hand/elbow/shoulder.
The author supplied hidden landmark positions. `author_markers.json` preserves all36 centroids and source hashes.
These are author-provided generated views, not a calibrated photogrammetry reconstruction.

`build_pose.py` is the complete standalone native authoring recipe. Initialize original anatomy on
untouched p14, rebuild body and soft planted legs, fit reference-compatible native elbow planes,
keep LEFT underhand and RIGHT overhand on the end crossbar, then fit the new tool between closed fists.
`check_saved_aj.py` reopens exact bytes and verifies source character/fingers, both original arm policies,
signed forward wrist cone, declared sockets, soles, knees and back-shield mount.
Its `passed` field means POSE CHECKS ONLY. It explicitly reports equipment and grasp fit as false/unverified.
All other frozen helper/profile/source files remain unchanged.

Opened native production views: `out/fresh_stance_4view_aj.png`, `out/arms_4view_aj.png`,
`out/review_aj/front34/f00001.png` and `out/grips_aj/` (shield hidden for grip inspection).
References, actual scene hashes, render recipe and scope are pinned in the manifest.
No palm-facing scalar, matching socket matrices or numeric policy pass proves a physical grip.

Next small chunk: correct remaining LEFT and RIGHT costume intersections and actual finger/tube surfaces,
then resolve the steep side-profile shovel slope against all3 supplied views. Do not start motion
or transfer to another model from this draft. Original installed B4 remains unchanged.
