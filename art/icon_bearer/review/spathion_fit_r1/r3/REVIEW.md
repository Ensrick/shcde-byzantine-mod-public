# R3: shorter grip and sheath inspection

Author feedback on R2: **“The grip is a bit too large/long.”** Additional request:
**“The sword came with a sheath as well could I get angles and closeups of that”**.
R2 is preserved unchanged as the comparison checkpoint. This is a static art
review correction, with no game changes or live-game result.

The unit-local hilt is shortened by 20% from the fixed guard station, its width
reduced by 20%, and its depth by 12%. Guard-to-pommel length changes from 234mm
to 187.2mm; maximum grip width from 50mm to 40mm. Both drawn and sheathed hilt
versions receive the same adjustment. Pommel rivets follow the same dimensions.
The continuous wood/brass hilt remains one joined mesh.

The shared R11 source file, blade, guard, blade-base cuff and complete supplied
scabbard are unchanged. Hand/finger poses, wrist, weapon mounts, outfit, cloth
and animation channels are protected. This modifies the hilt in the fitted unit
copy; it does not scale the whole weapon or create a different sheath.

The requested scabbard views use the actual seven supplied scabbard meshes:
leather-covered wood core, brass chape, upper/lower suspension bands and rings,
and its leather hanger. Four isolated views show the full shape with its opening
up; separate views show opening, rings, tip and its fitted left-hip position.
The unit-local belt bridge from R2 remains intact but is hidden in the isolated
source-scabbard views. No AI image generation or repainting is used.
The inspected source mesh caps its top cross-section; it does not yet have a
modeled hollow mouth. That existing detail is shown unchanged, not hidden by a
new cap or painted hole. Recessing the mouth is separate from this grip edit.

Reproduce from the repository root with headless Blender4.4:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python 'art/icon_bearer/review/spathion_fit_r1/build_review_r3.py'
py -3.13 -X utf8 -B art/icon_bearer/review/spathion_fit_r1/compose_review_r3.py
```

The builder verifies the frozen R2 input and shared asset, refuses to overwrite
its new native scene, and records source/candidate hashes in `receipt.json`.
Protected geometry/action/rest/pose checks cover the static frame265; they do
not establish whole-action contacts or game behavior. Reviewers should compare
the two grip closeups, the opposite hand angle and all sheath views.

The first render probe produced all eleven views but failed the exact mount
preservation gate: moving the sheath for isolated inspection and restoring its
world transform introduced a local-matrix difference of 1.1920931e-7. The
original recipe is retained as `build_review_r3_preview_probe.py`; its log is
`r3_transform_probe.log`. No candidate was saved by that failed probe.
`finalize_fit_r3.py` reproduced that failure, then reloaded frozen R2 and applied
only the hilt edit without presentation transforms. All protected mounts now
match exactly, along with 212 non-hilt meshes, 358 actions and 65 rig bones.
The receipt records the RED/GREEN regression and hashes of all eleven previews.
The complete builder also uses that fresh-input save path. To finalize existing
previews without rendering them again, use `finalize_fit_r3.py` instead of the
builder above; it likewise refuses to overwrite an existing candidate.

**Later verdict: 3D-APPROVED equipped fit, 2026-10-09.** After the additional
on-model review, the author says: “Good good!, approved”. `../APPROVAL.json`
freezes this exact R3 scene; the original receipt retains its pre-verdict state.
Complete animation/clearance checks, visibility routing, sprite export and game installation remain pending. The
existing accepted action and installed-game records remain unchanged.
