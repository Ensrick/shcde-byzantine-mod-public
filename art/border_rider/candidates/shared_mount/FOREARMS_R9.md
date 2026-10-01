# Border Rider R9: fuller forearms

Author: "His forearms are a bit thin, can you thicken the arms a bit."

Preservation baseline: R8 (`1dbcab9`), rebuilt over R6 and R7 from the same
private source scenes. The wrist alignment is retained for this correction;
this does not mark the entire mounted idle or other actions approved.

## Bounded edit

`forearms_r9.py` expands the existing Warrior outfit's forearm sleeves radially
around each lower-arm bone in its rest frame. The maximum requested increase is
18%, tapered smoothly to zero at the elbow and wrist with a sine profile.
The strength also fades at the skin-weight region boundary. The forearms keep
their length and original articulation; no bone scale or pose channel is edited.

Selections are resolved from `lowerarm_l` / `lowerarm_r` skin weights above 0.35
and longitudinal position between that bone's elbow and wrist. The script
requires a nonempty selection on each side and records its count, median
midsection radius and maximum displacement. It changes only those rest-mesh
vertices. Do not widen the whole object, scale the rig or edit the hands.

Protected: the R8 body pose and equipment transforms, original mitten hands and
finger locals, all other outfit vertices, UV coordinates, polygon topology,
skin weights, material assignments/shaders and textures. No new assets.
The human-authored Warrior source stays private and is never saved or replaced.
The expansion is rebuilt from that source each time, so repeated runs do not
compound thickness. Drape copies are regenerated from the edited skinned source
for each pose; do not independently edit a display copy that the next frame
would overwrite.

## Review

Real Cycles previews use the existing lights and materials. Compare R8 and R9
from the same cameras and poses, then verify the 32-phase idle. Contact checks
are sampled triangle tests, not proof of continuous collision freedom. The
shield remains hidden for this arm diagnostic; fitting it and reviewing the
other actions are still separate tasks. No production sprites or installation.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/forearms_r9.py -ScriptArgs proof -Tag border_forearms_r9_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/forearms_r9.py -ScriptArgs loop -Tag border_forearms_r9_loop
python art/border_rider/candidates/shared_mount/compose_forearms_r9.py
```

Outputs: `art/border_rider/review/forearms_r9/`. Author review pending.

## Initial proof

The recipe changes 176 left and 177 right sleeve vertices and leaves 8,071
other outfit vertices exact. Maximum radial gain is 17.7%; median midsection
radius increases from 42.8 to 49.6 mm on the left and 42.2 to 49.2 mm on the
right (about 16%). Maximum vertex displacement is 10.1 mm. Topology, skin
weights, UVs, material assignments and material graphs match the baseline.
Matched front, side, three-quarter and rear views were inspected. The initial
32-phase left forearm/body and bow/equipment checks retain zero contact pairs.
The final loop adds right forearm/body and both forearms/equipment checks.

The fitted mesh is the original continuous sleeve, not a new cylinder over it.
The rig, hand mesh and equipment anchors are not resized. This separates limb
volume from posing and keeps later anatomy/grip corrections independent.

## Final sampled checks

All 32 phases retain zero left and right selected forearm/body pairs. The 504
triangles selected on both forearm sleeves also have zero pairs against horse,
quiver, bow and slung spear. Bow/string/equipment checks remain zero. Broader
arm/shoulder garment pairs are unchanged (left 149, right 190 maxima); this is
not whole-body clearance. Material graphs and original source hashes match.
The two-camera 10.65-second loop uses the final recipe; static previews were
rendered before the additional right-arm/equipment checks, using the identical
geometry formula. Author review pending, no sprite export or deployment.
