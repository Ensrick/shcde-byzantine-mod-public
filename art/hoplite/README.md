# Byzantine Hoplite: source model and review workflow

The Hoplite is an **art prototype**, built from original procedural geometry and textures. The source of truth is [`build_hoplite.py`](build_hoplite.py), supported by [`generate_textures.py`](generate_textures.py). The generated `hoplite.blend` is useful for inspection, but changes made only inside that file will be lost on the next rebuild. [`DESIGN.md`](../../DESIGN.md) records the broader mod plans; this folder describes what the model actually contains today.

The [shared-body standing spearman](shared_spearman/README.md) is a separate, rebuildable preview that combines the approved 65-bone humanoid with this project's Hoplite equipment and fitted clothing. It is the current visual starting point for the Byzantine unit; the procedural Hoplite scene remains the source for its spear, shield, helmet, and armor meshes.

The shared starting point for new Byzantine units is the [CC0 humanoid base](../shared_humanoid/README.md): a bracer-free tunic body with a straighter default posture and retargeted idle/walk actions on a 65-bone rig. The [plain tunic proof](plain_body_proof/README.md), [human-base rig test](human_base_proof/README.md), and earlier [armored assembly](assembled_proof/README.md) remain available as historical comparisons. A separate [spear-carry proof](spear_proof/README.md) attaches the existing spear to the right hand; its generic walk still needs a weapon-specific carry pose. These candidates do not replace the procedural Hoplite source. The shared-body standing spearman now has fitted armor, a shield strap, a 33-frame spear-upright carry walk, and a first underarm thrust action. Death, hit, and block animations and game sprites remain to be made.

The figure faces **-Y**, stands on the **Z=0** ground plane, and uses metres. Its left side (+X) holds a tall oval shield; its right side (-X) holds a spear. The reusable body is separate from the mail hauberk, short brown padded coat, brown quilted/leather cuirass, belt, helmet with mail aventail, and boots. The spear and shield are separate meshes. The shield face uses a weathered red sample in a distinct `team_colour` material; **team-colour remapping is not implemented**.

`Hoplite` contains the relaxed A-pose source figure. `Hoplite_HoldPose_Preview` contains a separately built guard-pose figure; `Hoplite_Props` contains the spear and shield positioned for it. Both guard-pose collections are excluded in the saved Blender scene. The source meshes have starter vertex groups assigned by nearest body region. [`rig_hoplite.py`](rig_hoplite.py) turns those into blended deformation weights and writes a separate [`hoplite_rig.blend`](hoplite_rig.blend) with a 22-bone armature. The saved 72-frame action is a **joint diagnostic**, not a walk or attack animation. The static guard-pose preview and its props are not attached to the rig yet. There is no sprite atlas, game import, or implemented movement/combat stats. [`stats.json`](stats.json) reports mesh triangle counts and dimensions, not game statistics.

The visible arm is one padded-to-mail sleeve surface from shoulder to wrist, with the hand at its end; hidden body arm tubes are culled so they cannot break through during bending. The mail skirt has independent left/right panels anchored at the pelvis with increasing thigh weight toward the hem. The leg and boot cross-sections provide fuller thigh, knee, and calf shapes without changing the approved stance. The helmet point is part of the bowl silhouette so it survives reduction to sprite size. The Man-at-Arms was used only as a visual and rigging reference; no game mesh or texture is included.

## Rebuild without opening Blender's interface

Run these commands from the repository root in PowerShell. Use Blender 4.4 for the currently recorded build; the texture generator uses host Python 3.13 with Pillow and NumPy installed. Blender's own Python provides NumPy for `render_review.py`.

```powershell
py -3.13 art/hoplite/generate_textures.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/build_hoplite.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/hoplite.blend --python art/hoplite/render_review.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/rig_hoplite.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/rig_hoplite.py -- --validate-only
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/hoplite_rig.blend --python art/hoplite/render_rig_review.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/hoplite_rig.blend --python art/hoplite/render_rig_review.py -- --other
```

Generate textures **before** the model: the build script requires the PNGs in `textures/`, then packs them into the `.blend`. All seven 512×512 diffuse maps are generated from fixed seeds with no third-party or game image pixels. See [`textures/README.md`](textures/README.md) for each map's surface and UV guidance. The texture generator prints edge-seam checks and fails if a map exceeds its threshold.

The model command overwrites `hoplite.blend` and `stats.json`; the rig command overwrites `hoplite_rig.blend`. Blender may also leave a `.blend1` backup. The render commands write review images under `review/`:

| File | Purpose |
| --- | --- |
| `closeup.png` | Large three-quarter guard-pose inspection. |
| `closeup_draft.png` | Faster, half-resolution closeup when `--draft` is selected. |
| `full_equipment.png` | Full spear and shield at a three-quarter angle. |
| `apose.png` | Front, side, and back of the reusable A-pose figure. |
| `turnaround.png` | Eight guard-pose facings at approximate native unit screen size. |
| `turnaround_4x.png` | Nearest-neighbour enlargement of the turnaround for inspection. |
| `side.png`, `back.png` | Guard-pose diagnostic angles for the grip, shield strap and layered armour. |
| `rig_armor_bends.png` | Neutral, 70° elbow, and 70° knee bends from front, side, and back, with armor visible. |
| `rig_other_joints.png` | 60° shoulder, 45° hip stride, and 30° wrist tests from front and true side. |

For a faster single preview, append `-- --only closeup --draft` to the render command. To inspect how the shield meets the left forearm, append `-- --only side` or `-- --only back` instead. `-- --only full` renders the entire spear and shield. Run the full render command without those options for the normal review set. `render_review.py` uses a fixed **30° elevated orthographic camera** and fixed lights for the eight facing views. The full-equipment view uses a 14° orthographic camera; closeup and side/back diagnostics use perspective cameras. Its pixel-scale choice is an approximate comparison target, not a final in-game calibration.

An optional `-- --native DIRECTORY` on the full render command produces `review/scale_compare.png` beside locally extracted Crusader DE sprites. That comparison includes Firefly pixels: keep it local and **do not ship or commit it**. The normal rebuild above uses only this project's art. It launches neither the game nor a desktop window.

The rig validator checks every mesh for normalized deformation weights, armature binding, and body or clothing movement at the elbow, knee, shoulder, hip, and wrist. The bend sheets are the visual check for clipping and silhouette. The static shield/forearm contact and fist-shaped spear grip have been checked separately; their poses still need to be transferred to the rig and tested through motion. Then tune sprite lighting/scale and team-colour masks, build the atlas, and implement and test the unit in-game. Those animation and game steps are not completed by the commands above.
