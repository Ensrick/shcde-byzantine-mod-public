# Sentinel curved back shield R7

Request: find the downloaded curved round shield and fit it on the Sentinel's back.

Baseline: `../source_idle_r6/Sentinel_Source_Idle_R6.blend`, SHA256
`2c0adb4895a0a3a3daf9a29544b9f8465a6ed25a240aa9caca7407c304808dd4`.
Inspect Downloads' Medieval+shields and VikingShield human-authored sources before
choosing. Allowed change: replacement rigid back shield and its own mount/materials.
Protect the R6 stance, body, fingers, rig, actions, helmet, bow and quiver. Confirm
the convex outward face and body-facing handles in source proof before fitting.
Review source, selection, front/back/side/three-quarter and matched before/after.
Local static review only; motion fitting, sprite export and installation deferred.

## Result and reproduction

Selected `Round shield` from `C:/Users/danjo/Downloads/Medieval+shields.blend`:
1,736 vertices / 1,762 polygons, original UVs and geometry retained. Source front
is -Y, identified by its boss and vertical metal bar; rear +Y has two straps.
Original `Shields1` red wood/steel textures found in `Downloads/textures.rar`.
The source page, creator and license are not embedded in these inspected files;
recorded as unconfirmed local-review provenance, with raw assets ignored by Git.
A same-hash source copy and extracted textures are in ignored `_source/`.

Uniform scale sets a 55 cm diameter. A 180-degree turn faces the boss outward
(character forward -Y, back +Y), with a 10-degree rigid tilt, riding `spine_03`.
Initial 20 cm board-centre depth intersected shoulders and the quiver strap. A
fresh static clearance sweep found an additional 20 mm cleared the selected
surfaces; final fitting uses 23 mm. No torso, arm or quiver movement was used.

Run `run.ps1 build.py`, `run.ps1 audit.py`, `run.ps1 review.py`, then `compose.py`
with Pillow. Saved candidate contains the clean R6 scene plus the packed shield;
review applies the existing local R6 dressing adapter, then shows the new shield
after the existing loadout visibility helper. No shared renderer/runtime change.
The former shield remains hidden as a preservation checkpoint.

Repeatable lesson: source shield texture paths can refer to an independently
downloaded texture archive. Inspect matching archive entries before replacing
the original finish. A rear-view disc silhouette alone does not prove orientation:
inspect source boss/bar versus rear straps, then check the fitted side profile.
Review the actual freshly reopened scene; a plausible small side view missed the
first shoulder/strap intersections. Static intersection clearance is not a motion
or strap-support guarantee. Author approval pending.
