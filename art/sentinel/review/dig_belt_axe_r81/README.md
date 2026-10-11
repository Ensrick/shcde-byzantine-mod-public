# Sentinel dig belt axe R81

PROPOSED: axe attachment correction; author 3D review pending. R80 / Units0.1.60.3
remains installed. No game writes or game launch in this round.

The R79 axe was a static object under the review turntable. Digging moved the body
but never updated that axe. This candidate keeps the approved body, shield, hidden
bow, shovel, dirt and quiver intact, and bakes only the axe's rigid transforms.
The axe now hangs from the rear-left belt so the original digging arm can pass
freely. Its position follows the actual skinned cuirass belt triangle, its haft
hangs downward with a small outward lean, and its start/end transforms match.

The corrected scene is `out/Sentinel_Dig_Belt_Axe_R81_v3.blend`. `case.json`
and `out/build_v3_receipt.json` freeze the source and allowed scope. The incident
and rejected fitting reports explain why simply parenting the axe to the torso
was insufficient. This is a fitting correction to the existing approved action,
not new body motion.

Evidence: `out/saved_v3_checks.json` reopens both scenes and compares65 bones and
every other mesh/armature/empty transform at769 whole/half times. Meshes, UVs,
weights, material slots, visibility and protected action assignments match.
The axe has no detected triangle crossing with the actual equipped meshes in97
sampled phases. `out/native_guard.json` measures the actual64 fractional export
times: maximum belt-pivot error0.0013mm, outward downward haft, zero endpoint join
error. Checks cover these samples, not continuous collision freedom or live game
acceptance. Review uses the existing pinned R79 Cycles lighting/material/team-mask
path and three fixed views, including the game camera.

`export_gate.py` requires pinned clean checks, complete pixel review and exact-source
author approval before sprite generation. Future export should replace only the
existing3584 dig bank entries/pages while preserving every other atlas entry and
all runtime DLL/config/audio bytes. Native reverse fill reuses the same poses.
No attachment transition into/out of digging has been authored or approved here.

Reproduce headlessly from repository root:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background --factory-startup --threads 2 --python-exit-code 1 --python art/sentinel/review/dig_belt_axe_r81/verify.py
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background --factory-startup --threads 2 --python-exit-code 1 --python art/sentinel/review/dig_belt_axe_r81/native_guard.py
```

The checks are the agent's own technical review. Author review, approval, sprite
export, installation and in-game acceptance remain distinct states.
