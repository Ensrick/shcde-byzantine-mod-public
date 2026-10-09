# R128: all nine retained Vanguard shield variants

Status: **3D preview, author verdict pending; not exported or installed.**

`all_nine_shields.png` contains only current candidates, not comparisons with old
bossed cross shields. Each entry shows the equipped model and a face-normal
shield close-up. Four stripe/chevron paints retain their bosses. The four-B and
four-disc crosses, moon/star, flower border and gold-only Chi-Rho have no boss.
The two cross textures are the exact R125 top-row images requested by the author;
R127 projection preserves their larger, lower, unstretched proportions. White
Chi-Rho, diamond, eight-point and duplicate stretched cross variants remain absent.

Source/projection/material/boss authority: `../appearance_r127`. The R128 recipe
reuses that actual adapter, checks all nine evaluated boss results and preserved
body/rig/material-index data, and renders every retained design. It changes no
poses or game files. The receipt records eighteen images and check results.

Reproduce with headless Blender 4.4:

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/appearance_r128/render.py -- --out $reviewDir
python art/vanguard/appearance_r128/compose.py $reviewDir art/vanguard/appearance_r128/all_nine_shields.png
```

`$reviewDir` is a separate output folder. The committed sheet is a layout of those
actual Cycles renders, with no painted edits to the model. Remaining-pool spawn
cycling, all-action palettes/masks and sprite export remain separate unfinished
steps. The current installed model is unchanged.
