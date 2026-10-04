# R40 — small round shields on the current Cataphract

**Accepted 2026-10-04:** author says "Excellent" and permits any Cataphract shield combination except the actual Hoplite shield shape. All seven shown round appearances are accepted. R41 moves on to horse coat comparisons. Complete-action and deployment acceptance are separate from this static verdict.

The author accepted the white teardrop flower and crescent on 2026-10-04 and requests the round shield too. Reuse the seven previously requested Sentinel small round styles, with the Cataphract-specific R28 white flower and diamond ink. R38's star and blank rejection concerns that teardrop set; no new blank round option is added. The approved teardrop set remains available.

Frozen rider: R36, incorporating accepted R35 carry and restored fist. Append only the three round gear objects from R26/R28; never import their older rider or armature. Retain the original 0.55 m round diameter and carrier-local fit matrix. Hide only the former visible teardrop board/paint. All original rider/horse meshes, poses, equipment transforms and materials stay exact; donor UVs, normals, attributes, paint and native grain stay exact. Only `SHCDE_Team_Color` changes to `0.56 * 0.67 * RGB` for this round shader, retaining its native fixed-art mix and darker star border.

Seven full mounted candidate scenes are saved under ignored `_work/`. `manifest.json` records hashes and preservation checks both before saving and after reloading. `mounted_options.png` and `designs.png` show all options; flower front/side/back proofs show current fitting. `team_colors.png` pairs red/blue. `pixel_checks.json` uses actual model-rendered masks, with the donor's `Sprite_Team_Mask_*` output connected to the red emission channel. Fixed paint and rim remain black in that mask. A plain opaque team flag replacement would incorrectly tint the motifs; future sprite jobs must honor this shader output. No sprites or deployment.

Current static round fitting and color appearance are accepted. This does not certify full animations. The combined `../../shields/current_review_catalog.json` lists nine accepted teardrop appearances plus seven accepted round appearances. Selection remains appearance-only; production variant bags/runtime are not changed during this art review.

Reproduce from repository root with Blender 4.4 and Python/Pillow/numpy:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/current_round_r40/build.py -Tag cat_round_r40 -TimeoutSec 1200
python art/cataphract/candidates/current_round_r40/compose.py
```
