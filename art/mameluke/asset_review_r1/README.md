# Mameluke — equipment selection, 2026-10-02

Author brief: powerful Arabian heavy cavalry, strong against Bedouin camels and
European crossbowmen; nearly European Knight strength in melee and stronger
than the Cataphract. Saber or lance, evenly balanced 50/50 loadouts. Medium round
shield and suitable helmet. No stat numbers or recruitment costs are set here.
This round only identifies downloaded gear; no unit, rig, sprites or runtime edits.

## Local previews

- `shortlist.jpg`: suggested helmet/shield and two simpler helmet alternatives.
- `helmets_comparison.jpg`: seven downloaded helmet candidates in two views each.
- `shields_comparison.jpg`: two round shields and rejected non-round options.
- H4/H5/H3 and S1_2/S2 full-resolution PNGs: original textures/materials where supplied.

H4 (`helmet-mask.zip`) is the strongest distinctive heavy-cavalry silhouette:
pointed/fluted crown, face mask and mail curtain. Preview uses the author's GLB,
which packs its material maps correctly; the supplied Blender scene had broken
external paths and unresolved scene behavior. H5 (`helmet-test.zip`) is a plain
nasal helmet suitable as a simpler foundation, with mail/fitting to be added.
H3 has a useful pointed crown/mail form but a noncommercial source license.
H1 reads as Chinese-style equipment; H2 carries European crosses; H6 is a
Roman-style helmet plus kite shield/mace pack; H7 is a Slavic nasal/mail design, with its source fitting head shown in green.
They are included for identification, not recommended as unchanged Mameluke kit.

S2 (`VikingShield.fbx`) has a plain round face and single boss, a useful geometry
foundation to resize and refinish for this unit. Native diameter is about 86 cm;
a proposed medium cavalry size is 55–65 cm, pending rider fitting. S1_2 (the
`Round shield` in `Medieval+shields.blend`) is about 50 cm and has a central metal
reinforcing strip. These sizes are source measurements, not historical claims.
Neither has yet been attached to a rider. Independently normalized preview
images do not show their relative size on a person.

## Source records

`inventory.json` records original Downloads paths and archive SHA-256s.
`source_pages.json` records primary Sketchfab API author/license/page metadata.
The Windows download metadata identifies each model UID. Raw downloaded models,
textures and extracted copies remain in ignored `_source/`; only rendered review
images and recipes belong in Git. No Downloads original is changed or saved over.

| ID | Author / license from primary model metadata |
| --- | --- |
| H1 | ghostnoface / CC BY 4.0 |
| H2 | Gnossiennes / CC BY 4.0 |
| H3 | patrakeevasveta / CC BY-NC 4.0 |
| H4 | Monsoon Guy / Free Standard |
| H5 | Faolan / CC BY 4.0 |
| H6 | sheffrator / CC BY 4.0 |
| H7 | SebastianSosnowski / CC BY 4.0 |
| S1/S2 | CGTrader Downloads; exact creator/page/license not yet identified for these files |

Shield textures were separate Downloads: S1 uses `textures.rar` (exact map
filenames); S2 uses `VikingShield_Textures_1k.rar` (supplied `Viking_Shield_1_*`
maps connected to the source material's corresponding channels). UV alignment
is visually consistent in the review; an original creator page remains to be
identified before choosing these files for a distributable asset.

## Verification and reproducibility

The reviews are actual headless Blender 4.4 Cycles renders, 12 samples, using the
Hoplite sprite configuration's lighting/Standard color transform. Only temporary
display transforms, missing image relinks and provided PBR connections are used;
mesh topology and originals are not edited. H2 excludes one detached decoration
far outside the helmet, so the real helmet can fill its preview. H4's helmet
faces source -X; its cameras were corrected accordingly. H6 lacks source base
color maps and is shown as the original neutral material pack. These are gear
previews, not an assembled/model-fitted unit or an animation quality verdict.

`render_manifest.json` lists the selected source, meshes/materials, native bounds,
provided map relinks and unresolved images. Prior import attempts are superseded
by the final displayed views. Source hashes are checked before/after each build.

```powershell
python art/mameluke/asset_review_r1/prepare_sources.py
pwsh -NoProfile -File art/shared_gear/run_blender.ps1 -Script art/mameluke/asset_review_r1/preview_assets.py -Tag mameluke_gear_r1
python art/mameluke/asset_review_r1/compose_review.py
```

The exact textures/archive files must exist in Downloads; `prepare_sources.py`
accepts `--downloads <folder>`. Pillow packaging uses external Python. Blender
runs headlessly with two threads, never opening the desktop or game.

Historical shape reference: the National Museum of Damascus describes a pointed
helmet with nasal/neck/cheek protection used by Mamluk soldiers:
https://virtual-museum-syria.org/damascus/helmet/ . The Met's overview documents
mail protection and usually round metal shields:
https://www.metmuseum.org/es/essays/islamic-arms-and-armor . Those establish broad
shape context, not that these modern 3D models are exact period reconstructions.
