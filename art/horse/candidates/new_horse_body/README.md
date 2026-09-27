# Full downloaded horse body: isolated animation proof

This candidate tests whether the **whole horse body** from the author's downloaded
"Armored Horse" by naminoff can use our corrected Quaternius CC0 gait rig. It is
an art experiment, not a replacement for the Border Rider or Cataphract sprites.
Nothing here is installed into the game. The raw download, derived `.blend` files,
logs, and renders stay in ignored `_work/`.

## Source and attribution

- [Armored Horse by naminoff, Sketchfab](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8): **CC Attribution (CC BY)** on the source page. The archive itself has no license text. Its SHA-256 is
  `26529b159799afce45a283bf9c8f78eeff1d7a058b4a4ce6dceab46b0594b899`.
- Motion source: [Quaternius Ultimate Animated Animals horse](../../SOURCES.md), CC0, through
  `art/horse/Horse_Gaits.blend` (corrected walk, derived canter, gallop, idle).
- Required credit if a derived asset ships: "Armored Horse by naminoff,
  [Sketchfab](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8),
  CC Attribution; modified for the Byzantine mod." Keep the source link and license in the shipped credits.
- `Downloads/horse.zip` by kenchoo is **not used** here; it has a different skeleton and a
  non-commercial share-alike license.

The Collada download contains nine unrigged mesh pieces and **no animation**.
Mesh 0 is the bare horse body; the other eight are its gear. It has no tail.

## Rebuild from the repository root

Requires the author's exact `C:\Users\danjo\Downloads\armored-horse.zip`, Blender
4.4 at the project's configured path, and Python with Pillow for the sheet.

```powershell
py art/horse/candidates/new_horse_body/extract_source.py
pwsh -File art/horse/blender.ps1 art/horse/Horse_Gaits.blend art/horse/candidates/new_horse_body/semantic_bind.py new_body_semantic
pwsh -File art/horse/blender.ps1 art/horse/candidates/new_horse_body/_work/semantic_bind_probe.blend art/horse/candidates/new_horse_body/bind_native_gear.py new_body_gear
pwsh -File art/horse/blender.ps1 art/horse/candidates/new_horse_body/_work/complete_armored_probe.blend art/horse/candidates/new_horse_body/render_native_sheet.py new_body_native
py art/horse/candidates/new_horse_body/make_native_sheet.py
```

`semantic_bind.py` bakes the Collada Y-up transform, scales the body to the
1.5 m-withers CC0 rig, and assigns head, torso, foreleg and hindleg regions
before making continuous limb weights along each bone chain. It measures 16
even-numbered phases of each gait. `bind_native_gear.py` transfers weights to the downloaded
gear **from its own new body**, rather than from the differently shaped CC0 horse.
The Blender scripts use only headless Blender. The final contact sheet is
`_work/native_facing_contact_sheet.png`: eight facings each of idle, mid-walk,
and mid-canter at the project's native **57.37 pixels per metre**, without
enlarging the individual renders.

## Honest result

The new body and its gear follow the CC0 gait actions. The preview uses
Workbench object colours; the downloaded albedo, roughness, normals, and
metals have **not** had a final material/lighting review. Idle and walk read
reasonably at sprite size, and sampled hoof bottoms stay within about **13 mm
below the ground plane**. This demonstrates that a full-body route is possible,
but the candidate is **not ready for atlas generation or installation**.

Visible blockers in the rendered canter:

- Sharp near-fore knee bend and a dark separation at the fetlock/ankle,
  especially frame 16 from the side; hindquarter-to-thigh creasing.
- Ears flatten sideways, and loose reins kink or float. Rear harness islands
  also need to be trimmed or rebound.
- The naminoff body has no tail. A quick CC0 tail transplant was tested, but
  its root missed the new rump and it whipped into a large upright flap;
  that transplant was rejected and is absent from the candidate.

Only representative phases and all eight facings were rendered. Before any
integration, inspect **every frame of full action loops** from all eight
facings; fit a rider to the new saddle height and stirrup position; fix the
limb/gear defects; add a fitted tail; regenerate the four Bay/Black/Iron Grey/
Chestnut coat masks and atlases for this new topology; and verify sprite-scale
lighting, shadows, and hoof contact in a game carrier. The existing horse
colour pipeline targets the CC0 mesh, so its masks cannot simply be reused.
