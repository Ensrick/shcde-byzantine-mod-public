# Cataphract: Varangian rider torso and native cloak

Author requests: “let's use the Varangian torso” and “Make sure we have blender
cloth physics for the cloak.” This separate candidate changes the rider torso
and cloak. The rider interpretation was stated while an optional horse-barding
clarification remained unanswered. Barding R3 is retained for preservation and
collision testing; its appearance is not approved. No sprites or game files change.

## Preserved source and donor

Source: art/outfits/outfit_cataphract.blend, current Kenchoo posing with pinned
B3 common code f7cb2e0398c97b33f2be745f20546af10d6e936c. Source idle fingerprint:
85ee8e4b38e54a4a40fd5fc8a553f61bb6228b3577b8fa44eecbbd2dbdceede1.
Existing idle cache is copied into this candidate's private directory.

Donor: art/varangian/composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend,
SHA-256 f601c05eb9771b3084c712abb931a94a7984714fc44b391e792dc90e16944b8e.
Only Varangian_Armour_Torso is appended: 4,304 vertices, 6,897 faces and 960
team-colored faces. Its actual weighted rest matrices match the shared skeleton;
its pose, helmet, hands and boots are not copied. Packed texture maps, gold
fittings and quilt team material remain intact. This is nordwar's Viking lamellar
armor, CC BY 4.0, already attributed in CREDITS.md. Original Cataphract coat,
plates, padded sleeves and buckle are hidden. An arm Mask hides the covered
upper-arm underlayer, preserving forearms and hands, with unchanged vertices,
weights and finger poses. The first hand-only mask left holes and was rejected.

Original horse, rider bones, hand geometry, shield, weapons, helmet, pants and
boots are protected. All twelve complete mace resting-idle pose bases are checked.
The inherited 28.7 mm shield/rein-arm target shortfall is outside this correction.
Horse geometry is Kenchoo CC BY-NC-SA; Quaternius motion is CC0. See
art/cataphract/b3/KENCHOO_CANDIDATE.md for provenance. No assets were downloaded.

## Actual Blender Cloth

native_cloak.py creates a separate 19 × 15 quad mesh, 285 vertices. Fifteen
vertices along the sewn shoulder edge follow the preserved source motion.
The old cloak supplies only initial garment geometry and attachment motion.
A separate flat tailoring shape key supplies native spring rest lengths:
1.17 m length, 1 m hem width, measured 0.676 m shoulder-seam arc length.
Initial layout fitting occurs before simulation. Native output receives no
pushout, inflation, interpolation correction or loop fitting.

The actual Blender 4.4 CLOTH modifier runs with gravity, self collision and
moving rider, helmet, horse, barding, saddle, shield and weapon/rein colliders.
All collider modifiers are explicitly enabled during simulation; inherited
Collision modifiers are disabled to avoid duplicates. Internal overlapping armor
layers are represented by single exterior back/top contact surfaces. These are
real Blender Collision meshes, sampled from the evaluated source, carried with
four-nearest-source displacement weights. Their explicit outward orientation is
preserved. Shield and weapon/rein proxies use direct evaluated meshes.

Native linear shape-key F-curves carry all twelve full-body source samples,
three simulation frames per sample. There are no executable drivers. The first
two seam rows are excluded from contact; only the first row is pinned. Wind,
turbulence and all external force fields are disabled. native_cloth.json
records the exact solver settings and enabled collider inventory. Per-vertex
mass is 0.9 kg / 285, keeping total garment mass explicit.

Eight 1.8-second settling cycles at 20 fps precede the recorded cycle. The raw
37-frame native result and its end-to-start difference remain separate in
_work/native_cloak_idle_raw.npz. Thickness and subdivision follow Cloth.

The LIVE .blend retains enabled native Cloth, moving colliders, pin curves and
the flat rest shape key. It can be simulated from frame one. Its visible source
rider and horse are phase-one fitting references; the collider keys carry the
source cycle. The render recipe poses the visible assembly for every sample.
The PROOF .blend
displays exact baked positions with physics disabled and pin keys removed,
preventing a second solve during renders. A frozen proof is not live physics;
reproduce or use the LIVE scene to change the simulation.

## Diagnostic lessons from this candidate

These are local findings, not proof that every action is correct:

- Dense overlapping collision layers and folded initial geometry produced
  bunching. Stable exterior contact surfaces avoid duplicate layer impulses.
- Re-tracing height fields each pose made hit/miss boundaries jump. Reference
  topology plus source displacement weights removes that boundary popping.
- Recalculating normals on an open back grid reversed its intended outward
  direction. Explicit anatomical winding is retained for open fields.
- Blender's mass is assigned to each cloth vertex, not the whole garment.
  See [Blender 4.4 cloth source](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc).
- Starting the cloak as a raised sheet produced a sail-like shape even with
  zero measured contacts. It was rejected visually; numerical clearance is
  insufficient evidence of a convincing drape.

## Reproduce

Run from the repository root with the preserved source cache available:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/outfits/outfit_cataphract.blend `
  -Script art/cataphract/candidates/varangian_torso_r1/bake.py `
  -Tag cat_varangian_native_bake
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/outfits/outfit_cataphract.blend `
  -Script art/cataphract/candidates/varangian_torso_r1/render.py `
  -Tag cat_varangian_native_review
python art/cataphract/candidates/varangian_torso_r1/compose.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/cataphract/review/varangian_torso_r1/_work/cataphract_varangian_native_cloak_PROOF.blend `
  -Script art/cataphract/candidates/varangian_torso_r1/verify.py `
  -Tag cat_varangian_native_reopen
```

Use the runner's -ScriptArgs '--probe' for contact checks and four close views
before a full render. The runner is hidden, headless, two-threaded and BelowNormal.
_work/cancel_native_bake cancels only this bake at its next frame. The job's
own PID is recorded for diagnosis. No desktop or game control is involved.

Shareable reviews and JSON checks live in art/cataphract/review/varangian_torso_r1.
Blends, raw caches and frame PNGs are ignored local intermediates. See its README
for the current visual outcome. Coverage is mace resting idle only. Lance,
movement, combat and deaths require separate bakes and reviews. Author approval
is pending; this candidate is not installed.
