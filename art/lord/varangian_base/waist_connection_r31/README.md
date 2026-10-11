# Lord R31 waist attachment

The author reports that the R30 body and donor arms are improved, but the stiff
waist still pushes the leg armor outward while stepping. This round changes
waist/armor skin only. No original shape, dimensions, UVs, textures, materials,
arm rig, original fists, mace grip or animation curves are redesigned.

The selected saved native and completed media are pinned in
`PROPOSED_REVIEW.json` and `FIT_AUTHORITY.json`. Author review is separate from self-review. Old capes are
preserved/hidden during fitting; a fresh equipped cape bake follows accepted
fitting. No sprites, deployment or game launch are part of this round.

The saved weight-only audit passed 241 half-frame phases of the full carry walk.
All 180 rendered frames across quarter, side and rear were inspected; the author
fit verdict is pending. Preview media are in
`C:/Users/danjo/Downloads/Lord_Waist_R31/`. The immutable native is
`C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend`,
SHA256 `6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`.
The front plate's measured forward excursion decreases about 15%; a stronger
trial caused a knee penetration and was rejected. The rear retains source
trimmed-panel irregularities and the narrow shoulder strip; this round does not
repair those. Exact scope and review limits are in `VISUAL_REVIEW.json`.

## Method

1. Pin the R30 native SHA and full canonical signature. Preserve the rejected
   source and all earlier proposed model versions. Freeze baseline raw surfaces
   and actual motion before changing weights.
2. Identify the real waist by anatomy. The original CC0 Quaternius outfit's belt
   component has1424 exported vertices and1408 triangles. Its current native
   source IDs1450..2873 have identical original skin and oriented triangles.
   `audit_waist/pristine_belt` records original glTF/BIN hashes, decoding,
   correspondence and ownership. Do not sample the nearest whole-body surface.
3. `audit_waist/source_belt_field.py` samples a periodic angle/anatomical-height
   chart on those original belt triangles. Select its actual exterior sheet,
   interpolate full named weights, then normalize pelvis/spine_01/spine_02.
   Apply the same spatial field to neighboring layers. Source coverage varies
   with angle; clamp outside it and record every extension. In particular, the
   lower padding/skirt is outside the pristine belt's support. The extension is
   an explicit proposed fit, not an authored armor rig or physics simulation.
4. Replace the previously added upper-skirt target using the pre-attachment
   seed. Never blend the R29 blend a second time. Keep upper torso at/above1.12m
   exact; transition back to its original skin over1.08..1.12m.
5. Use exact original plate UVs and validated same-side plate triangles to select
   the front sector and matching trim. Full front support applies through
   sourceU0.4706; fade continuously to no added support by0.546814. The tested
   candidate adds15% waist support there, preserving at least85% original lower
   thigh signal. Keep lateral/rear lower skin exact. Preserve raw plate geometry,
   scale, texture coordinates and dimensions. `reference_review` contains source
   topology proof, declared IDs, mapping failures and independent negative tests.
6. Freeze exact prescribed weight dictionaries and IDs in `PLAN.json`. An
   allowed vertex is bound to that recipe, not exempted from verification.
   `audit_preservation/scoped_guard.py` rejects destructive shrinking, broad
   thigh suppression, scope widening, arm/hand changes and altered source curves.
7. Reopen the exact source and candidate, compare whole model/rig/material and
   supplemental shape/image metadata, then sample241 half-frame phases of the
   complete240..360 carry walk. All protected vertices, original palms and mace
   must retain the inherited1e-6m/matrix bound. New fit still requires visible
   review; scalar improvement is insufficient.
8. Render the complete2-second carry walk with identical production lighting
   from quarter, side and rear. Package all60 frames per view, full loops and
   labelled all-frame sheets at the unchanged timing. Inspect every rendered
   phase before selecting a proposal for the author.

## Reproduction and sources

Run the checked headless runner from the repository with exact saved scene,
SHA256, owned recipe, a fresh absolute output directory and unique log tag:

```powershell
pwsh -NoProfile -File art/lord/varangian_base/donor_arms_r30/run_checked.ps1 `
  -Scene <exact native file> -SourceHash <selected SHA256> `
  -Script art/lord/varangian_base/waist_connection_r31/build.py `
  -Out C:/CodexArtBackups/lord-varangian/waist_connection_r31/<fresh fit> `
  -Tag <unique tag>
```

The wrapper validates source SHA before dispatch and snapshots the recipe. Helper
and data hashes are also part of the receipts. Keep helper bytes unchanged while
a job is active. Use `audit.py` on the selected saved candidate; `render.py`
expects an output name ending `_quarter`, `_left_side` or `_rear`. `package.py`
verifies source/frame hashes and complete timing before writing review media.

Original body/outfit/animation: [Quaternius CC0 outfit pack](https://quaternius.com/packs/modularcharacteroutfitsfantasy.html).
The Chinese skirt is a static donor; no authored donor animation is claimed.
Existing Chinese armor, Fantasy Scaled arms and lamellar attribution in
`CREDITS.md` remains applicable. No new licensed mesh was added here.

[Blender's Armature modifier documentation](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/armature.html)
describes vertex-group deformation and preserve-volume mode. The installed
runtime is4.4.0; the online latest manual can differ. This candidate keeps its
existing linear skin mode. The proposed mounting/skin recipe is engineering
inference tested on this asset, not an armor method specified by Blender.

`FAILURE_REVIEW.md` distinguishes preserved controls, failed probes, selected
scope and preventive checks. Raw geometry preservation is necessary, but it is
not proof that the original AI-generated skin is mechanically correct.
