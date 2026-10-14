# R103 — original lamellar cuff and lining fit

Current state: **PROPOSED, native author review pending**. R102's shown lamellar
appearance remains approved and its original native is unchanged. This round
changes only the right cuff fit; it does not promote a complete outfit/action bank.

Source: R102 native `c43263d2…`. Candidate: `scene_receipt.json`, native `c5a5ec5d…`.
The fitted R101 scale outfit and every earlier source/approval remain preserved.

## Selected correction

Use `fit_join.py`, then `build_final.py`, `render_final.py`, and `compose.py`.
The numerous earlier probes in this folder are **excluded**, including `build.py`,
`build_reuse.py`, radial/profile expansion, original-wrist visibility removal,
copied cuff overlays, simple axial pullback, and center-only fitting. Never choose
the highest numbered probe or use its numeric pass as approval.

The actual original bracer opening is offset about 20 mm from the native wrist's
radial center and reaches onto the hand. Its existing 23-point physical opening
is fitted as a coherent rim at wrist station +6 mm, with 6 mm radial allowance around
the actual hand section. A harmonic field fades the fit into the protected
proximal bracer. Separate studs/plates follow that measured field.

The existing shirt cuff is centered/narrowed beneath the opening and ends at −8 mm,
with 3 mm profile allowance. Source garment indices remain unchanged. Only 602
bracer and 173 cloth-cuff raw points move. No added mesh, hand deformation, hidden
glove points, pose/rig/finger/weapon or material change.

## Repeatable anatomy and preservation checks

- Bracer object is the truncated name
  `Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo`; it also contains
  boots and the opposite bracer. Identify the right wrist physically first.
- Its dominant skin control is `CAT_R1_ARM_R_Twist`, not only `lowerarm_r`.
- Existing lining is `Mameluke_R102_Lamellar_Mameluke_Dark_Metal_Lamellar_R8`.
  It has an Armature followed by two belt-removal Masks. Raw and rendered indices
  differ. Temporarily disable only these masks for raw measurement, restore their
  exact state, and require the actual inverse skin to reproduce the original point.
- `intake.json`, `coat_intake.json`, `visible_surface_owners.json` and
  `mesh_delta_final.json` identify the source regions, real rendered owners and
  original/final coordinates. Never infer anatomy from a material's name.
- `build_final.py` selects every original polygon incident on the altered points;
  a temporary FACE ID preserves that scope through the masks. Test those actual
  rendered triangles against the **whole hand mesh**, not a moving spatial subset.
- Raw topology, UVs, skin weights, modifiers and all 126 unrelated original meshes
  remain exact. All 478 original material graphs, 116 packed images, 28 actions and
  three rigs' rest/constraints remain protected. Original hand geometry/visibility,
  every finger, held grip, rider/horse pose and relative kit retain source state.

## Actual coverage and limits

289 half-frame phases across the existing complete 3.6-second attentive saber idle,
then289 repeated on the saved/reopened native. Every altered bracer/hand crossing
count is 87 in source and 0 in candidate. Lining counts are 174 in source and 170 in
candidate. The latter is a broad count comparison; remaining internal overlaps
are **not** certified as physically correct or proven to contain no new pair IDs.
Rendered face/vertex counts stay unchanged. Original hand surface error is0.

Seven saved-native Cycles proof images cover wrist, oblique, side, whole mounted
quarter/back and idle start/middle/end. Still/phase inspection is self-review,
not independent review or full video playback. Author must review this local fit.
The original side underarm opening remains open. Other actions, styles/teams/
horse coats/loadouts, mounted bow banks, sprites and game acceptance are separate.

Use headless Blender4.4, one process/two threads via `run.ps1`. Inputs are hash-pinned.
Source-motion cache may be reused only when its source/scope/protection hashes
match. It lives in the owned CodexArt work area, not Downloads. `scene_receipt.json`
and the final media/backup receipts identify the portable artifacts.
