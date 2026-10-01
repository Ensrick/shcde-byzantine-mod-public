# Border Rider R12: riding quiver and arrow tails

Author: widen the riding quiver, give it an oval open mouth and narrower bottom,
fan the arrows a little, and show shaped fletching rather than long exposed rods.
The author accepted the **visible R11 saddle/blanket appearance** for continuation
("Much better"). That does not approve its hidden contacts or the whole unit.

Baseline: R11 (`d7ab957`), replaying R10 cleanup, R9 forearms, R8 wrist and R6
right arm/materials. Source scenes and original Warrior textures stay untouched.
Only `BR_Quiver` local mesh and its separate leather/lining shader change.
The object, mount origin, hanging transform and accepted 0.4176 m body length
remain fixed. Rider skeleton, hands, fingers, outfit, horse, saddle, bow, helmet,
idle table, and all existing material graphs are protected. Shield remains hidden
for the existing arm review; this round does not fit it anew.

`quiver_r12.py::rebuild` builds a continuous hollow pouch with an oval mouth,
rolled lip, narrowing cross-sections and closed rounded lower end. Proposed
mouth dimensions are 0.096 x 0.170 m, with the long axis along local Y rather
than expanding into the leg. This interprets "a bit wider"; it is not a
user-approved numerical specification. Eight arrow tails fan by seven degrees,
with slight differences in height/roll and three thin tapered curved feather
vanes each. Shafts stay below the mouth; small nocks terminate the tails.
The existing feather/wood material slots are retained. No raster edits.

Semantic face attributes: `R12_role` 0 outer leather, 1 inner lining, 2 rolled
mouth, 3 buried shafts, 4 feather vanes, 5 nocks. `R12_arrow` identifies tails
0–7, or -1 for the pouch. All role selections must be nonempty. Recipe parameters
and measured mesh/manifold results are saved in each manifest. Rebuild once
from R11, never cumulatively on another R12 mesh.

Review: matched right/front-right/back-right/mouth close-ups, whole-rider still,
and existing 32-phase idle contact sampling. Source hashes, protected meshes
and rider material graphs are verified. Geometry counts and intersection pairs
are diagnostics, not an anatomical/visual approval or continuous-motion proof.
Existing R11 hidden tack fit overlaps remain a separate issue. Shooting,
retrieval, suspension fittings, gaits and deaths require later action reviews.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/quiver_r12.py -Tag border_quiver_r12_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/quiver_r12.py -ScriptArgs loop -Tag border_quiver_r12_loop
python art/border_rider/candidates/shared_mount/compose_quiver_r12.py
```

Outputs: `art/border_rider/review/quiver_r12/`. Author review pending.
Preview only: no private Blender scene saved, sprite export or installation.

## Check coverage and process lesson

The first proof has zero quiver intersection pairs with the actual evaluated
outfit, visible hands, horse, saddle/tack, bow or spear across all 32 existing
idle phases. The leather body keeps the original length and mount. Protected
outfit/horse/tack mesh fingerprints and rider material signatures match.
R12 contains 2,354 vertices, eight tails and 24 feather vanes; all six semantic
roles are present. Each closed component has zero nonmanifold edges. The final
recipe also requires positive face areas, keeping finite small feather tips
instead of collapsing their last cross-section to duplicate vertices.

Inspected four matched Cycles angles plus the whole rider. No new motion was
authored; this round uses stills and 32-phase contact sampling, **not a newly
rendered full idle loop**. The optional loop command above exists for later
playback review, but its output is not claimed here. Author review pending.
Contact results cover discrete frames only; they do not approve later gaits,
shooting/retrieval or the inherited R11 hidden saddle interfaces.

Implemented lesson: replacing a capped polygon tube with an open pouch must
separate inner lining, lip and closed lower end. Keep the existing mount frame,
name the surface roles, cap buried arrow shafts, preserve finite vane tips,
and check positive face area as well as edge manifold counts. A manifold count
alone can miss collapsed geometry. This local check is implemented in the
recipe; it is not yet a shared validator for all equipment.
