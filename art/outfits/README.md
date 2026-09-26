# Night-shift placeholder wearables

Each `outfit_<unit>.blend` is an editable uniform-scale shared body with that unit's temporary clothing and helmet. The shared body, gear manifests, and Hoplite source were read only. `outfit_common.py` builds the variants from the uniform-scale candidate; `assemble_lineup.py` combines them for review. The review contains one labelled lineup sheet at facings 1 and 3 and three-quarter, plus one 40 fps MP4 using an upright layer of UAL2 `Idle_Shield_Loop` retargeted in world space.

| Unit | Placeholder wardrobe |
|---|---|
| Hoplite | Original wearable materials and geometry |
| Vanguard | Bright steel lamellar coat and steel helmet |
| Sentinel | Hoplite wearables |
| Cataphract | Dark steel lamellar coat and helmet; rider wardrobe only |
| Varangian | Steel lamellar coat and the source helmet's mail skirt |
| Fire Siphoner | Brass lamellar coat and helmet, enlarged deep-brown hands |
| Icon Bearer | Simple blue-gray cloth and a cloth cap |
| Border Rider | Unarmoured tunic and felt cap, no shield |

The fitted lamellar coats run from the chest to the upper hips, with 90 broad plates in nine readable rows and small metal shoulder guards. The coat shells follow the torso and have at most four bone influences per vertex. Gear and attack props belong to the later unit items. The lineup intentionally hides the source spear and shield so wardrobe differences can be compared.

Build from the repository root, one Blender process at a time:

```powershell
pwsh -File art/outfits/run_blender.ps1 -Script art/outfits/build_outfit.py -Tag vanguard -ScriptArgs Vanguard
pwsh -File art/outfits/run_blender.ps1 -Blend art/outfits/outfit_hoplite.blend -Script art/outfits/assemble_lineup.py -Tag lineup
py -3 art/outfits/compose_lineup.py
pwsh -File art/outfits/run_blender.ps1 -Blend art/outfits/outfit_lineup.blend -Script art/outfits/validate_outfits.py -Tag validate
```

`run_blender.ps1` sets a private Blender resource directory and below-normal priority. The assembled `outfit_lineup.blend` and intermediate frames are local rebuild outputs and are ignored by Git.
