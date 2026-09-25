# Byzantine Hoplite: source model and review workflow

The Hoplite is an **art prototype**, built from original procedural geometry and textures. The source of truth is [`build_hoplite.py`](build_hoplite.py), supported by [`generate_textures.py`](generate_textures.py). The generated `hoplite.blend` is useful for inspection, but changes made only inside that file will be lost on the next rebuild. [`DESIGN.md`](../../DESIGN.md) records the broader mod plans; this folder describes what the model actually contains today.

The figure faces **-Y**, stands on the **Z=0** ground plane, and uses metres. Its left side (+X) holds a tall oval shield; its right side (-X) holds a spear. The reusable body is separate from the mail hauberk, short brown padded coat, brown quilted/leather cuirass, belt, helmet with mail aventail, and boots. The spear and shield are separate meshes. The shield face uses a weathered red sample in a distinct `team_colour` material; **team-colour remapping is not implemented**.

`Hoplite` contains the relaxed A-pose source figure. `Hoplite_HoldPose_Preview` contains a separately built guard-pose figure; `Hoplite_Props` contains the spear and shield positioned for it. Both guard-pose collections are excluded in the saved Blender scene, leaving a clean A-pose for the next modeller. The meshes have starter vertex groups assigned by nearest body region. They do **not** have an armature, deformation-ready weights, animation clips, sprite atlas, game import, or implemented movement/combat stats. The guard pose is a static visual check, not an animation. [`stats.json`](stats.json) reports mesh triangle counts and dimensions, not game statistics.

## Rebuild without opening Blender's interface

Run these commands from the repository root in PowerShell. Use Blender 4.4 for the currently recorded build; the texture generator uses host Python 3.13 with Pillow and NumPy installed. Blender's own Python provides NumPy for `render_review.py`.

```powershell
py -3.13 art/hoplite/generate_textures.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/build_hoplite.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/hoplite.blend --python art/hoplite/render_review.py
```

Generate textures **before** the model: the build script requires the PNGs in `textures/`, then packs them into the `.blend`. All seven 512×512 diffuse maps are generated from fixed seeds with no third-party or game image pixels. See [`textures/README.md`](textures/README.md) for each map's surface and UV guidance. The texture generator prints edge-seam checks and fails if a map exceeds its threshold.

The model command overwrites `hoplite.blend` and `stats.json`; Blender may also leave a `.blend1` backup. The final command writes review images under `review/`:

| File | Purpose |
| --- | --- |
| `closeup.png` | Large three-quarter guard-pose inspection. |
| `closeup_draft.png` | Faster, half-resolution closeup when `--draft` is selected. |
| `full_equipment.png` | Full spear and shield at a three-quarter angle. |
| `apose.png` | Front, side, and back of the reusable A-pose figure. |
| `turnaround.png` | Eight guard-pose facings at approximate native unit screen size. |
| `turnaround_4x.png` | Nearest-neighbour enlargement of the turnaround for inspection. |
| `side.png`, `back.png` | Guard-pose diagnostic angles for the grip, shield strap and layered armour. |

For a faster single preview, append `-- --only closeup --draft` to the render command. To inspect how the shield meets the left forearm, append `-- --only side` or `-- --only back` instead. `-- --only full` renders the entire spear and shield. Run the full render command without those options for the normal review set. `render_review.py` uses a fixed **30° elevated orthographic camera** and fixed lights for the eight facing views. The full-equipment view uses a 14° orthographic camera; closeup and side/back diagnostics use perspective cameras. Its pixel-scale choice is an approximate comparison target, not a final in-game calibration.

An optional `-- --native DIRECTORY` on the full render command produces `review/scale_compare.png` beside locally extracted Crusader DE sprites. That comparison includes Firefly pixels: keep it local and **do not ship or commit it**. The normal rebuild above uses only this project's art. It launches neither the game nor a desktop window.

The static shield/forearm contact and curled spear grip have been checked in front, side, and back previews. Next, make and validate an actual deforming rig and animation set; the hand poses must be checked again while moving. Then tune sprite lighting/scale and team-colour masks, build the atlas, and implement and test the unit in-game. Those animation and game steps are not completed by the commands above.
