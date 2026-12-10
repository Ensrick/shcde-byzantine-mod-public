# Kenchoo horse body on the CC0 gait rig: private proof

This is the **other downloaded horse**, not naminoff's armored horse body.
Its textured body, original UVs, and most of its native anatomical skinning are
retained. We map its 38 source weight groups onto the project's Quaternius
50-bone horse gait rig, then copy the verified CC0 idle/walk/canter/gallop
actions. This lets the more natural-looking Kenchoo horse be tested as the
Cataphract's body under separately fitted armor, without changing the installed
Cataphract, Border Rider, or any production atlas.

## Source and rights

- [Horse by kenchoo](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c),
  Sketchfab, **CC BY-NC-SA** as displayed on its model page. Kenchoo credits
  [Horse basemesh by Sid Ahearne](https://sketchfab.com/3d-models/horse-basemesh-0ef074acfc834c769a6ec37d6a4be1b9),
  **CC BY**. Both attributions must be retained if the body is ever released.
- The exact local download is `D:\Game Mods\Stronghold\Stronghold Crusader DE\horse.zip`, SHA-256
  `f68fc7e3d816aed44601dafbff2471456383d446404ca7100b69940a9e34bf41`.
  It contains `source/horse.glb` and two PNG textures. The Kenchoo GLB has
  7,422 body vertices, a 38-bone rig, and one 44-frame `Horse_walk` action.
- Motion source: [Quaternius Ultimate Animated Animals horse](../../SOURCES.md),
  **CC0**, via the derived `art/horse/Horse_Gaits.blend` in this repository.

The Kenchoo license is not an obstacle to a private feasibility test. The
noncommercial and share-alike terms **do need a release review** before
redistributing this model or sprites derived from it. Raw download, derived
`.blend`, and textured renders remain in ignored `_work/`, not in Git.

## Rebuild headlessly

From the repository root, with the exact download present, Blender 4.4 at
`C:\Program Files\Blender Foundation\Blender 4.4\blender.exe`, and Python
with Pillow:

```powershell
py art/horse/candidates/kenchoo_body/extract_source.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_body/inspect_source.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/horse/Horse_Gaits.blend --python art/horse/candidates/kenchoo_body/inspect_cc0.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/horse/Horse_Gaits.blend --python art/horse/candidates/kenchoo_body/bind_cc0_gaits.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/horse/candidates/kenchoo_body/_work/kenchoo_body_cc0_gaits_PROOF.blend --python art/horse/candidates/kenchoo_body/correct_contacts.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/horse/candidates/kenchoo_body/_work/kenchoo_body_cc0_registered_PROOF.blend --python art/horse/candidates/kenchoo_body/verify_proof.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/horse/candidates/kenchoo_body/_work/kenchoo_body_cc0_registered_PROOF.blend --python art/horse/candidates/kenchoo_body/render_probe.py
py art/horse/candidates/kenchoo_body/make_sheet.py
```

The script `diagnose_geometry.py` is an optional all-frame locator for the
largest vertex steps and stretched edges. It reads the final proof blend.

The inspect scripts emit JSON; `bind_cc0_gaits.py` emits a `.blend` and before
correction metrics; `correct_contacts.py` emits the corrected `.blend` and
per-frame contact metrics. In that final blend the body is
`Kenchoo_Body_CC0_Gaits_PROOF`, the rig is `AnimalArmature`, the eyes are
`Kenchoo_Sphere` and `Kenchoo_Sphere.001`, and the copied actions are:

| Purpose | Action | Frames |
| --- | --- | --- |
| idle | `Horse_Idle` | 0–32 |
| walk | `Kenchoo_Proof_Walk_Registered` | 0–32 |
| canter | `Kenchoo_Proof_Canter_Registered` | 0–32 |
| gallop | `Kenchoo_Proof_Gallop_Registered` | 0–32 |

The renderer makes eight facings of each gait at native **57.37 px/m** (170×170
cell, 30° downward orthographic camera), preserving the source textures. See
`_work/kenchoo_cc0_native_sheet.png` for the 32-image contact sheet.

## Measured outcome and remaining defects

This proof demonstrates the Kenchoo body can use all four CC0 motions. The
first direct bind put hind swing hooves as far as **60.5 mm below** the ground
in walk, **40.1 mm** in canter, and **36.9 mm** in gallop. Per-frame IK target
corrections, keyed on separate candidate action copies, reduced the worst
sampled penetration to **4.7 mm**, **4.5 mm**, and **4.8 mm**, respectively.
The mesh and hoof coordinates at frame 32 exactly match frame 0; all 32 frames
of each action were measured, not only the stills. Values are in
`_work/bind_metrics.json`, `_work/contact_corrections.json`, and
`_work/geometry_qa.json`.

The CC0 rig's tail joints swing this shorter, lower source tail far sideways.
This candidate therefore assigns its tail to the rump (`Back`) and keeps it
rigid. A proper tail animation is still needed. Joint registration is also
unfinished: the 99th-percentile edge stretch reaches **1.83×** on walk,
**2.45×** on canter, and **2.42×** on gallop, concentrated around foreleg joints
and hind fetlocks. The fastest single-vertex step is about **0.28 m/frame** in
canter. Those are measurable reasons **not to generate a game atlas yet**,
despite the promising native-scale silhouette. Motion-specific weight painting
or retargeting the gait onto Kenchoo's own rig should reduce those defects.
The fitted Naminoff armor is being tested separately; this body proof contains
no armor.
