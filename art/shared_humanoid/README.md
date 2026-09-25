# Shared humanoid starter

This is the common CC0 body and outfit for future units. It is **not a Hoplite** and has no armor, spear, shield, or unit-specific logic. The scene assembles a complete `Male_Peasant` tunic, sleeves and hands, trousers, and boots with the head and eyes of `Superhero_Male_FullBody`. The base body's torso and limbs are removed to avoid clipping under the clothing. The original tunic skirt is lengthened to form an upper layer with its existing dark hem trim. A straighter lower layer continues to just above the knees; only the original bottom hem arcs are extended, so no new faces cover the original skirt's side or front-slit edges. The lower front split ends in square corners. The source diamond buckle is replaced by a conventional rounded rectangular metal buckle. These changes are made by local build modules; the CC0 source files remain unmodified. The source skin and brown-eye atlases are applied to the head's existing UVs; the eye texture is not a face texture.

The 65-bone Peasant rig has a retargeted source idle and walk, plus two posture-adjusted copies and a soldier-style idle. Directly assigning Universal Animation Library actions distorts its shoulders because that library's rest transforms differ from the outfit's. `build_shared.py` copies animated local rotations and pelvis motion while retaining the outfit's rest positions. `DEFAULT_POSTURE_OFFSETS` near the top of the script controls the adjusted posture in one place. The upright actions add -8 degrees on local X at `spine_02` and `spine_03`, +8 degrees at `neck_01`, and no correction at `Head`. The soldier idle squares the pelvis and legs, angles each thigh outward 1 degree, and lifts the neck 8 degrees from the upright variant. Its knees and toes point forward, the boots have a modest gap, and the gaze is level. The chest and arms retain their animated local rotations, though their absolute orientation shifts slightly with the neutral pelvis. The original retargeted and upright actions remain available for comparison. The saved scene opens on soldier idle frame 16 with the playback range set to that action's length. The walk action is unchanged by the soldier-stance adjustment. `Shared_Humanoid_Height` is a parent control scaled to 90% on Z only; the armature keeps unit scale, and all its skinned meshes inherit the same height change. The review ground plane is at Z=-0.004 m, and the parent is positioned so the standing boot soles meet it.

## Rebuild and inspect

Run from the repository root with Blender 4.4 in background mode:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/shared_humanoid/build_shared.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/shared_humanoid/shared_humanoid.blend --python art/shared_humanoid/validate_saved.py
```

The builder reads only this directory's `assets/`, applies `buckle_replacement.py` and `tunic_extension.py`, writes `shared_humanoid.blend`, and renders comparison PNGs under `review/`. The tunic extension uses the source material and UV atlas and adds skinned hem rows to the existing body mesh; the buckle follows the same rig as the belt. For matched cameras and frames, compare `idle_upright_front.png` with `idle_soldier_front.png`; both also have three-quarter, side, and back views. `walk_frame8.png`/`walk_frame20.png` and the corresponding `walk_upright_` images show the separate walk adjustment and the tunic in motion. A head close-up verifies the facial texture. Source images are packed into the `.blend` for portable inspection. Rebuilds are headless; they do not open the game or control the desktop.

The [animation inventory](ANIMATIONS.md) lists the 43 actions in the free Standard library. Only idle and walk have been retargeted and visually checked here. Future units may share this skeleton and outfit, then add their own clothes, equipment, and animations in separate projects. A future body or animation change should be reviewed against all units that depend on the shared base.

## Local source dependencies and licenses

`assets/` contains only the source files this scene imports, the texture references required by those glTF files, and three copies of the source archives' embedded license text:

| Source archive and license | Files used here |
| --- | --- |
| [Modular Character Outfits - Fantasy](https://quaternius.com/packs/modularcharacteroutfitsfantasy.html), `LICENSE_Outfits.txt` | `Male_Peasant.gltf`, `Male_Peasant.bin`, its `T_Peasant_*` images, and the `T_Regular_Male_*` image references embedded in its glTF |
| [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html), `LICENSE_BaseCharacters.txt` | `Superhero_Male_FullBody.gltf`, its `.bin`, `T_Superhero_Male_Dark.png`, and `T_Eye_Brown.png` |
| [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html), `LICENSE_AnimationLibrary.txt` | `UAL1_Standard.glb` |

The three embedded license files identify these downloaded free Standard assets as **CC0 1.0 Universal**. The project-authored Python scripts and assembly decisions are separate from those source-asset licenses. No paid archive parts are included.
