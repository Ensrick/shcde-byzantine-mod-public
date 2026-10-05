# R51: quieter cloak and slower, stronger plume wind response

Author corrections: reduce cloak wiggle; make the plume physics more visible
with stronger wind and slower secondary motion. Separate candidate based on
R50's complete walking assembly. R50 is preserved; no game changes.

The exact checked R50 front/rear barding loop serves as moving collision geometry.
New Blender 4.4 native Cloth trials were run for cloak and plume. The cloak trials
were rejected for unstable drift; the final cloak uses the stable R50 native bake
with separately recorded temporal damping. The final plume uses the new native
simulation. The original
horse gait, rider, grips, mitten fists, materials and deep team colors are retained.
Case sources and hashes are recorded in `case.json`.

The attempted constant headwind is 0.30 with zero noise/turbulence. Cloak wind weight was reduced
from 0.45 to 0.10, damping rises from 3 to 25, bending stiffness from 0.08 to 1.20,
mass from 0.9 to 1.5 kg, distributed attachment support from 0.16 to 0.40. Those
cloak settings were rejected, not promoted to final. Plume
wind weight rises from 0.65 to 0.90; its native solver time scale is 0.80, mass
0.14 kg, structural/bending damping 8, bending stiffness 0.22 and internal springs
60. These are local trial values, not a universal physics recipe.

Enabled collisions and original sewn roots are inherited from the actual R50
setup. Four complete gait cycles settle before 33 final samples are captured.
Raw simulation and the explicitly seam-closed/damped loop remain separate. No collision
pushout, sine replacement motion or image repainting is used. Final cloak damping
works relative to the unchanged native carry targets: two cyclic binomial
five-frame passes, preserved mean drape, 45% residual excursion, and all 15 sewn
root vertices unchanged. Maximum geometric difference is 59.37 mm. This is an
explicit edit of baked physics, not a claim of unmodified solver output. Any change to
motion or settings requires fresh complete multi-angle rendering and inspection.

Recipes from R50 are copied into this case by `prepare.py` with explicit output
path/scene-name substitutions. Their preserved internal R50 object labels are
compatibility identifiers, not writes to R50. `simulate.py` preserves all armor
coordinates, and `compare.py` checks that equality after loop closure. It also
reports sampled motion metrics; those do not prove visual smoothness by themselves.

Run headlessly from the repository root:

```powershell
$taskPython='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $taskPython art/cataphract/review/quiet_cloak_r51/prepare.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/simulate.py -Tag cat_r51_secondary -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/select.py -Tag cat_r51_select
& $taskPython art/cataphract/review/quiet_cloak_r51/audit.py
& $taskPython art/cataphract/review/quiet_cloak_r51/close_cycle.py
& $taskPython art/cataphract/review/quiet_cloak_r51/damp.py
& $taskPython art/cataphract/review/quiet_cloak_r51/compare.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/render.py -Tag cat_r51_render -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/plume_close.py -Tag cat_r51_plume -TimeoutSec 1800
& $taskPython art/cataphract/review/quiet_cloak_r51/compose.py
& $taskPython art/cataphract/review/quiet_cloak_r51/compose_comparison.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/build_preview.py -Tag cat_r51_scene
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/verify_preview.py -Tag cat_r51_reopen
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/quiet_cloak_r51/render.py -Tag cat_r51_verify -ScriptArgs @('--verify-only')
& $taskPython art/cataphract/review/quiet_cloak_r51/receipt.py
& $taskPython art/cataphract/review/quiet_cloak_r51/finish_review.py
```

Outputs: `D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51`.
Status: local complete-cycle visual review finished; saved-scene verification
is recorded in the receipts. Author verdict and sprite integration pending.

The main four-camera walk has 128 production frames; the tighter fixed side
camera adds 32 plume frames. All 33 geometry samples have zero rendered
barding/leg triangle intersections. The protected armor arrays remain exactly
equal to R50. Cloak residual step RMS fell from 11.88 to 2.13 mm; residual second
difference RMS fell from 17.73 to 1.11 mm. These are measured motion differences,
not author approval. New plume mean deflection differs by up to 36.54 mm from
R50, with the slower native solver setting; the final visual strength remains
for the author to judge.

- [Cloak before/after](D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51/review/comparison_cloth.gif)
- [Plume close-up](D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51/review/plume_close.gif)
- [Full walk](D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51/review/cataphract_heavy_walk_side.gif)
- [Animated scene](D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51/Cataphract_Quiet_Cloak_R51_Preview.blend)

Rejected first trial: the lower damping/support setup left a 140 mm cloak seam,
which the unchanged loop-closure threshold rejected. Its raw cache and settings
are retained under `rejected_first_trial` on D:. No larger seam tolerance was
introduced to force that result through.

The second stronger-support trial was also rejected: 169 mm cloak seam and
163 mm maximum raw frame step. `rejected_second_trial` retains its raw arrays,
settings and audit. `select.py` takes only its plume and restores original R50
raw cloak/barding before loop closure. The selection itself leaves R50 untouched.
