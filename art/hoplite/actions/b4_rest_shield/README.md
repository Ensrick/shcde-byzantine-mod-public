# Hoplite relaxed-idle shield contact — offline B4 candidate

The author's review found the left hand passing through the shield while it is set down. In the B3 rest action, the left hand and shield intersect from phase 8 through phase 32: 42 triangle pairs at phase 8, 260 at phase 9, and roughly 200–243 during the settled rest. A hand-only IK adjustment was rejected because it made the elbow jump about 13 cm in one phase.

`b4_rest_shield.py` keeps the **B3 body action and both hand/finger poses exactly**. It changes only the detached shield object's per-phase matrices: from phases 6–8, the shield tips to a 5° pitch and 10° yaw about its bottom edge; phase 9 has another 5° of yaw to avoid a transient contact. From phase 12 onward the lower rim remains 1 mm above the ground. No geometry, materials, clothing, spear, or source B3 file changes. The saved B4 action rows are identical to B3; only the shield matrix track changes.

Headless mesh checks across all 32 phases show **zero hand–shield intersections** in B4; shield–body contact is unchanged (13 triangle pairs at phase 1, zero afterwards), and there are no shield–spear intersections. This is a geometric and rendered candidate, **not installed and not yet approved in-game**. The native-size frames should be checked for the apparent position of the hand on the upper rim and for a smooth shield motion before any sprite replacement.

Review:

- `../review/b4_rest_shield_before_after.png` — high-resolution three-quarter B3/B4 comparison, phases 8–12.
- `../review/b4_rest_shield_all_facings.png` — eight game facings, nine selected phases; 57.37 px/m native renders displayed 3× nearest-neighbour. The individual native-size PNGs are under `../_work/b4_rest_shield/rest/contact_g0_00.png` through `contact_g7_10.png`.
- `../review/b4_rest_shield_game_timing_40fps.mp4` — 264-frame rest-entry/loop/exit playback at 40 fps.
- `rest.json` — isolated action and shield-object matrix track, with per-phase check results.

Rebuild from the repository root with Blender 4.4 in background mode:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend --python art/hoplite/actions/b4_rest_shield.py
py -3 art/hoplite/actions/b4_rest_shield_sheet.py
```

No game launch or desktop interaction is part of this candidate.
