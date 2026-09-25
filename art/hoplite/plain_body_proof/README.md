# Plain human body and animation proof

This isolated Blender scene is a **starter body**, not a Byzantine unit or an in-game asset. It uses the complete Quaternius `Male_Peasant` shirt, sleeves/hands, trousers and boots on its 65-bone rig. A head with eyes and brows from `Superhero_Male_FullBody` replaces the outfit's missing head. The source skin and brown-eye atlases are connected to the head's existing UVs, preserving painted facial detail. The base body's torso and limbs are deleted so they cannot clip through the clothing. There are **no Ranger pieces, bracers, helmet, armor, shield or spear**. The source Peasant design retains its modest belt buckle and sleeve trim; those could be simplified later if desired.

The scene contains rotation-retargeted `Idle_Loop_Plain_Body_Retargeted` and `Walk_Loop_Plain_Body_Retargeted` actions. Copying the Universal Animation Library actions directly onto the outfit rig deforms its shoulders because the rigs have different rest transforms. `build_proof.py` bakes the animated rotations and pelvis motion while keeping the Peasant rest positions.

The source idle and walk bend the upper spine forward by roughly 10 degrees at each of two spine joints. To test a less hunched soldier stance without losing the originals, the builder also bakes `Idle_Loop_Plain_Body_Upright` and `Walk_Loop_Plain_Body_Upright`. These use the same frames, rig and pelvis motion, with a constant local-X rotation correction of -5 degrees on `spine_02` and `spine_03`, +5 degrees on `neck_01`, and -2 degrees on `Head`. No armature scale, rest pose, or outfit geometry changes. The saved file opens on upright idle frame 16. This is a modest posture candidate, not a finished combat guard; the original actions remain available for comparison. The free Standard archive's full animation inventory and its suitability notes are in [ANIMATIONS.md](ANIMATIONS.md).

## Rebuild and inspect

Run from the repository root with Blender 4.4 in background mode:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/plain_body_proof/build_proof.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/plain_body_proof/plain_body_proof.blend --python art/hoplite/plain_body_proof/validate_saved.py
```

The builder reads the already tracked outfit files under `../assembled_proof/assets/` and the head, skin/eye atlases and animation files under `../human_base_proof/assets/`. It writes `plain_body_proof.blend` and review PNGs under `review/`. Compare `idle_three_quarter.png` with `idle_upright_three_quarter.png` at the same camera and frame, and `walk_frame8.png`/`walk_frame20.png` with their `walk_upright_frame8.png`/`walk_upright_frame20.png` counterparts. Front and back renders exist for both idles. Use `head_closeup.png` to inspect the restored facial texture. The source textures are used unchanged and packed into the `.blend`. No game installation or desktop interaction is needed.

This starter is intentionally neutral. The bald head, stylized hands, Peasant trim and tall boots are still subject to art direction. The upright actions reduce the forward lean; they do not broaden the mesh or change the camera angle, which can also affect its apparent build. The walk is a deformation test; it is not a weapon or combat animation. Byzantine armor, helmet, shield, spear, hand grips and combat actions must be added and tested separately.

## Asset provenance

The Peasant outfit is from Quaternius's [Modular Character Outfits - Fantasy](https://quaternius.com/packs/modularcharacteroutfitsfantasy.html) free Standard archive. Its embedded license, copied at `../assembled_proof/assets/License_Standard.txt`, identifies the asset as **CC0 1.0 Universal**. The head, `T_Superhero_Male_Dark.png` skin atlas and `T_Eye_Brown.png` eye atlas are from the free Standard [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) archive. The animation source is from [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html); copies of their embedded CC0 licenses are under `../human_base_proof/assets/`. The build and validation scripts are project-authored and are not covered by the upstream asset license.
