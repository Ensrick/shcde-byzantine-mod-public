# Mameluke mounted design R1 — 2026-10-03

Author: "I hope we can branch the Cataphract and maybe work on the design now
so we don't fall too far behind." This branch develops the appearance while
Cataphract and Border Rider animation work continues in the original checkout.

Branch: `art/mameluke-design`, checkout `C:/Users/danjo/source/repos/shcde-mameluke-design`.
Base commit: `0bfd910f`; actual art baseline is the separate hash-frozen current
Cataphract R26 round-shield scene, not merely that commit's older outfit.

## Current review

- `review/mameluke_design_four_views.jpg`: front, side, rear, three-quarter.
- `review/armor_and_team_color.jpg`: armor/helmet detail and blue team preview.
- `_work/Mameluke_Design_R1.blend`: local editable design scene with packed textures.
- `review/game_scale.png`: 30-degree game camera at 57.30 px/m, transparent.
- `manifest.json`, `source_receipt.json`, `saved_checks.json`,
  `review/media_receipt.json`: exact sources, candidate and review fingerprints.

This is a **static appearance prototype, awaiting author review**. All renders
are actual headless Blender Cycles outputs with production `hoplite-b` lighting
and Standard color transform. Compositions arrange renders only; no generated
concept art or painted unit pixels are used as fitting evidence.

## Changes and protected scope

The current Cataphract supplies the mounted body, original hands, pose, horse,
fitted Varangian torso/shoulders, limb armor and tack. These are checkpoint
sources, not proof that every inherited joint/contact is correct.

The copied torso retains its geometry, UVs and weights. Rounded, staggered scale
relief replaces the rectangular lamellar pattern only in the verified chest/back
and shoulder atlas islands, using procedural shader nodes. The original leather,
gold buttons, straps and their normal map remain outside that bounded mask.
Scale appearance is a material prototype, not individually articulated plates.

An initial separate 404-plate mesh looked uneven and fragmented on the donor.
It remains **hidden and rejected visually** in the private candidate for diagnostics.
The active preview uses the continuous original armor surfaces. Do not promote
the hidden geometry experiment into the unit's final loadout.

The original waist belt and hanging waist fittings (504 vertices in named donor
components) are masked only on the copy. A real folded cloth wrap replaces their
visible shape, with pelvis skinning and thickness. Shoulder straps are retained.
The original cloak is hidden on the Mameluke copy; cloak choice is undecided.

The Seljuk eagle helmet uses its original mesh, proportions, color/roughness/normal
maps, and a native Head-bone parent. Eye/mail fit needs author review. A plain
round shield retains the source forearm mount without a Byzantine motif.
Sleeves retain the donor's textured team material; sash and shield have named
model-side tint controls. Blue is a review visualization; native mask/export is
not implemented by this appearance prototype.

**Provisional:** the inherited mace is a placeholder for inspecting the existing
hand/pose, not a change to the confirmed saber/lance 50/50 brief. Current horse
barding, bridle and limb armor are inherited for review, not final Mameluke choices.
No source-unit edits, new motion, sprite export, recruitment/stats or deployment.

## Checks and limits

Saved-scene audit compares all 91 original mesh coordinate/topology/UV/weight
fingerprints and both rigs' rest/pose matrices to the frozen Cataphract. It checks
packed/reachable images and the helmet's native parent. The hidden plate experiment's
404 center-to-backing samples are reported separately, never as active armor approval.
See `saved_checks.json` for actual numbers and candidate identity.

Static preservation is not motion acceptance. Complete lance/saber actions,
continuous contacts, shield-arm baseline reach, mail movement, sash skinning in
motion and native team mask export still need fitting on the final mounted body.

## Sources and licensing

Raw source assets and packed private scenes are excluded from Git.

| Component | Source / author | Recorded terms |
|---|---|---|
| Torso/shoulders/limb armor | [Viking lamellar armor, nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4) | CC BY 4.0; existing credits retained; scale material and waist appearance modified here |
| Base human and underlying horse motion | Quaternius, existing shared-body/horse registry | CC0; original source records remain in repository |
| Current horse geometry | [Horse, Kenchoo](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c), crediting Sid Ahearne basemesh | CC BY-NC-SA; private candidate, preserve its attribution and share-alike scope before distribution |
| Helmet | [Seljuk helmet eagle, bilaleraslan](https://www.cgtrader.com/free-3d-models/military/armor/seljuk-helmet-eagle) | Download recorded under CGTrader Royalty Free (no AI); original maps preserved; no model training or image-generation use |
| Round shield and inherited gear | Frozen Cataphract R26 / Sentinel source assembly | Existing source receipts and credits; final Mameluke shield choice still open |

Helmet source archive SHA-256:
`e5b0d86df6f0b745c9e8fcc43f3139e9d290bb9d65191cf7d0a2776cec5629c2`.
Cataphract scene SHA-256:
`62053317d75e1c96a8edbc85f112ce3745dcb279cecb3e86a3c745b929b42ea4`.

## Reproduce locally

The original checkout must contain the recorded Cataphract R26 private scene
and reviewed Seljuk extraction. `prepare.py` copies them only when absent and
refuses changed source hashes; copied files stay frozen as the original chats work.
The receipts bind every imported helmet file before building. Python below means
the configured runtime with Pillow; Blender 4.4 uses two CPU threads BelowNormal.

```powershell
python art/mameluke/design_r1/prepare.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r1/probe_regions.py -Tag mameluke_regions
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r1/build.py -Tag mameluke_design_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r1/render.py -Tag mameluke_design_render
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r1/audit.py -Tag mameluke_design_audit
python art/mameluke/design_r1/compose.py
```

Next: review this appearance, then fit the chosen saber and lance to the unchanged
palm socket. Rebase/adapt onto the author-approved final Cataphract/Border Rider
assembly only after those source units are ready; inspect complete actions again.
