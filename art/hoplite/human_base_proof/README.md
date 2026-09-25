# CC0 anatomical base and animation proof

This is a **standalone anatomical reference**, not yet the Byzantine Hoplite mesh. It tests whether a ready-made human figure supplies better knee, ankle, elbow, shoulder, and hand proportions than the current procedural Hoplite body, and whether a free action library can drive it.

## Sources and license

- [Quaternius Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html): `Superhero_Male_FullBody.gltf`, `.bin`, `T_Superhero_Male_Dark.png` and `T_Eye_Brown.png` from the Standard archive. The included archive license is [LICENSE_BaseCharacters.txt](assets/LICENSE_BaseCharacters.txt) (CC0 1.0; models by Quaternius).
- [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html): `UAL1_Standard.glb` from the Standard archive. The included archive license is [LICENSE_AnimationLibrary.txt](assets/LICENSE_AnimationLibrary.txt) (CC0 1.0; models by Quaternius).

The `Superhero_Male_FullBody.gltf` copy here has only its material, texture, image, and sampler JSON removed; the vertex data, UVs and skin weights in its `.bin` remain unchanged. The animation `.glb` is unchanged. The two original atlases are retained separately for the [plain tunic body](../plain_body_proof/README.md), which reconnects them to the head and eyes. The original downloads and license files identify the model as CC0, rather than MIT. CC0 satisfies the need for a freely modifiable, redistributable starting body.

## Rebuild and inspect without opening the desktop

From the repository root, run Blender 4.4 in background mode:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/human_base_proof/build_proof.py
```

The script writes `human_base_proof.blend` plus PNGs in `review/`. It creates two baked actions on the body rig: `Idle_Loop_HumanBase_Retargeted` (frames 0–60) and `Walk_Loop_HumanBase_Retargeted` (frames 0–32). The saved file has the walk action active at frame 20. The source mannequin and all other animation clips are removed from the saved proof after baking. The model rig and action rig each have 65 matching bone names.

To verify the saved file without opening Blender's UI:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/human_base_proof/human_base_proof.blend --python-exit-code 1 --python art/hoplite/human_base_proof/verify_proof.py
```

Review images:

- [Exact front, rest pose](review/base_front.png)
- [Three-quarter, rest pose](review/base_rest.png)
- [Idle frame 16](review/idle_frame16.png)
- [Walk frame 8](review/walk_rotation_only_frame8.png)
- [Walk frame 20](review/walk_rotation_only_frame20.png)

## Retargeting finding

Simply assigning the library's `Walk_Loop` action to the base model visibly distorts the shoulders because the two compatible-by-name skeletons use different bone positions and somewhat different rest orientations. `build_proof.py` samples the action frame by frame, transfers the local bone rotations, retains the *target* rig's bone lengths and joints, and copies only pelvis translation. This removes the obvious arm and leg detachment from direct assignment while preserving an animated human silhouette.

This is a proof, not a production retarget. The bare base mesh has angular shoulder contour even with preserve-volume deformation; a clothed soldier should use an outfit mesh weighted to this rig or replace the torso/arms. The supplied free model has superhero proportions, so evaluate it as a *rig and anatomy reference* before committing it to Hoplite art. Finger geometry exists on the body, but may be hidden or covered by a single mitten-style glove. No Byzantine armor, spear, shield, helmet, game sprite render, or equipment attachment has been moved to this rig. Each action would still need visual QA and adjustments for weapon holding, feet, cloth, and shadows before game use.
