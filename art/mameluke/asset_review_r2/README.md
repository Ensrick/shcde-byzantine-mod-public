# Mameluke equipment review R2 — 2026-10-02

Author direction: S2's round shield is acceptable; show other round shields.
H3 and H5 are rejected. Show H4 without its face mask and other downloaded helmets.
The author subsequently downloaded `kulah-khud-mughal-helmet-top.zip`: H13.
No helmet is selected or fitted to a rider in this review.

## Review files

- `helmet_candidates.jpg`: new H13 and H4 with its face mask removed.
- `pointed_helmet_mask_removed.jpg`: matched H4 before/after, two angles.
- `round_shields.jpg`: accepted S2, reinforced S1_2, and additional S3.
- `other_helmets.jpg`: H8 guard, H9 fantasy scale armor, H10 Chinese armor,
  H12 existing prepared Varangian helmet. These are alternatives for inspection,
  not claims of Mamluk historical accuracy.
- Individual PNGs retain the 560-pixel render resolution and transparency.
  H13 additionally has true-side C and rear D views.

## Sources and credit

| ID | Source | Creator / license |
| --- | --- | --- |
| H13 | [Kulah Khud (Mughal Helmet Top)](https://sketchfab.com/3d-models/kulah-khud-mughal-helmet-top-ed02f0b634e141ae95a31bdb736ef2e7) | Akbar / [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| H8 | [Medieval Guard](https://sketchfab.com/3d-models/medieval-guard-ca548172f0984660bc4213b9404284fa) | Taylor / CC BY 4.0 |
| H9 | [Fantasy scaled armor](https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276) | nordwar / CC BY 4.0 |
| H10 | [Procedural chinese armor test 4](https://sketchfab.com/3d-models/procedural-chinese-armor-test-4-e8a284dadb6a4aa09491b5735a9b0a7d) | ghostnoface / CC BY 4.0 |
| H4 | [Helmet mask](https://sketchfab.com/3d-models/helmet-mask-df1a0f98d4424202b609f3b96c6e4edd) | Monsoon Guy / Free Standard; metadata retained in R1 |
| S3 | [Viking Shield](https://www.cgtrader.com/free-3d-models/military/melee/viking-shield-0c23d849-d0c4-4bc5-b7c9-724ee3ef1c20) | IChikiBrikiI / CGTrader Royalty Free; existing source from `Blend.zip` |
| H12 | [Medieval Helmet](https://www.cgtrader.com/free-3d-models/military/armor/medieval-helmet-b68716a9-a16f-4c83-bc6f-3cd5588f147f) | mayconcorreia67 / CGTrader Royalty Free (No AI); existing Varangian prepared file |

Primary Sketchfab model metadata for H8–H10 and H13 is in `source_pages.json`.
Existing S3/H12 provenance is in `art/varangian/gear/NOTES.md` and the repository
credits. S1/S2's original creator page still requires identification before use
in a distributable unit. All downloaded meshes/textures and private candidates
remain git-ignored. These files contain renders and reproducible scripts.

## Actual changes, checks and limits

All author-facing images are headless Blender 4.4 Cycles renders through the
Hoplite sprite lighting/configuration, at 12 samples. Display framing normalizes
each gear item independently; these comparisons do not determine final rider fit.
Source download hashes are checked before/after each render. The final manifest
records sources, meshes, bounds, map relinks and unresolved image references.

H4: isolated-part diagnostics identify `Plane` as the face shell, `Circle` as
its moustache, and `Lips_Jan 27` as its lips. Only those three objects are removed
in the private `_source/H4_open.blend` candidate. The five crown/band/nasal/mail
fitting meshes, their UVs and embedded PBR textures are retained. Eight imported
object animation tracks are frozen at the assembled imported frame for static
gear review. Otherwise render-time frame evaluation undoes display transforms,
producing a large displaced spherical fitting. The initial bad previews were
superseded; matched final renders show the assembled fitting correctly.

H8: the FBX lists an unused named helmet material slot. The actual helmet shell
uses slot 4: 5,230 faces. It is isolated on the render copy only, with its supplied
diffuse/specular/gloss/normal maps; gloss is inverted to roughness. No character
source file is saved over. H9 faces source +Y; front cameras are corrected. H10's
`concrete` material uses exact-prefix maps, not the distinct `concrete1` set.
H12 uses the existing prepared metal/leather appearance, rather than white
intermediate import materials; its existing Varangian geometry/fit is untouched.

H13: separate crown (`Plane.001`, 6,876 vertices/9,276 faces) and mail
(`Retopo_Plane.016`, 296,068 vertices/196,776 faces) have supplied albedo, metallic,
roughness and normal maps. Assimp's DAE zero-transparency import sets Alpha=0 in
Blender: repaired to opaque on the review copy. Both albedos are JPEGs, and mail
holes are geometry. No mesh reshaping, unit fitting or performance reduction yet.

Author review pending. No equipment enters a unit, sprite atlas or game install.
Head/eye clearance, rigging and animation checks have not been performed.

## Reproduce

From the repository root with Blender 4.4 and Pillow available:

```powershell
python art/mameluke/asset_review_r2/prepare_sources.py
pwsh -NoProfile -File art/shared_gear/run_blender.ps1 -Script art/mameluke/asset_review_r2/preview_assets.py -Tag mameluke_gear_r2
python art/mameluke/asset_review_r2/compose_review.py
```

This reuses R1's import-safe rendering helpers and existing Varangian private
gear sources. To prepare only the new helmet: `prepare_sources.py H13`.
Probe scripts are internal diagnostics; Workbench probes are not author previews.

