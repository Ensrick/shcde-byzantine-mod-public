# Aligned spear grip: isolated static candidate

The [derived Blender scene](Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend) is a **single-frame pose candidate**, not a replacement for approved idle, walk, or attack clips. It is built from the prior palm-socket candidate. The approved shared spearman model, hand mesh, clothing, shield, and all existing actions are unchanged.

The old pose's index-to-pinky knuckle row was 33.56° off the spear. Turning only `hand_r` pulled the hand away from the grip. The builder rotates the whole hand around the four-knuckle center, turns it 15° around the vertical shaft, then solves `upperarm_r` and `lowerarm_r` together to reach the new wrist position. Four proximal finger bones (`index_01_r`, `middle_01_r`, `ring_01_r`, `pinky_01_r`) open together by 30° about their local X axes. This is skeletal articulation; no finger mesh or skinning weights were sculpted or changed. The existing 33 mm spear shaft stays nearly upright and is offset +21 mm X / −17 mm Y from the prior candidate. The new hand-local prop frame is saved in [attachment_frames_aligned.json](attachment_frames_aligned.json).

Review the **saved scene**, not an in-memory preview: [front](review/grip_front.png), [finger side](review/grip_finger_side.png), [wrist side](review/grip_wrist_side.png). The detached grey dot seen in an early diagnostic finger-side render was a shield rivet that remained visible while its shield parent was hidden. The final renderer hides the shield's children together; the spear itself has no detached part.

At frame 16, the reopened scene passes `art/tools/grip_quality.py`'s numeric preflight: knuckle row 2.80° from the spear axis; sampled shaft overlap 0 mm for index, ring, and pinky, 1.71 mm for middle, and 1.14 mm for thumb. The palm and forearm have zero sampled intrusion, and the named body/prop sockets align within 0.0002 mm. The [full report](saved_grip_quality.json) includes contact counts and surface clearances. The pose report's 4.33° value uses world vertical instead of the spear's actual axis, which leans 1.75°; the two angle measurements describe the same saved pose. Numeric sampling cannot prove a natural grasp or guarantee that every mesh face is clear. The close-ups remain the visual acceptance check.

To reproduce with Blender 4.4, from the repo root:

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
& $blenderExe -b 'art\shared_humanoid\candidates\attachment_socket_pilot\Byzantine_Spear_PalmSocket_CANDIDATE.blend' --python 'art\shared_humanoid\candidates\grip_pose_search\build_aligned_candidate.py'
& $blenderExe -b 'art\shared_humanoid\candidates\grip_pose_search\Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend' --python 'art\shared_humanoid\candidates\grip_pose_search\validate_saved.py'
& $blenderExe -b 'art\shared_humanoid\candidates\grip_pose_search\Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend' --python 'art\shared_humanoid\candidates\grip_pose_search\render_saved.py'
```

For animation work, treat this as a target grip pose. Apply the arm and finger changes on a **layer over full-body clips**, preserve the prop socket, and validate each saved frame/half-frame plus front, back, palm, and side views. The current static proof has not passed motion or eight-facing sprite review. Do not copy its one-frame pose across an action as an animation.
