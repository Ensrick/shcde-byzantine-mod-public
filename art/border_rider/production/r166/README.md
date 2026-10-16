# Complete Border Rider appearance bank

Author: “Keep going with the Border Rider, and make sure all the horse colors
and shield variants are included before we test it in-game.” No base-only test
build is authorized as the next deliverable.

The existing approved appearances are unchanged:

| Horses | Sentinel round shield patterns |
|---|---|
| Bay | Chi-Rho |
| Black | Flower border |
| Iron Grey | Crescent and star |
| Chestnut | Tetragrammatic cross |
| Palomino | Four discs and cross |
| White | Scalloped star |
| | Diamond ring |

Exact source approvals, seven donor scene hashes, texture hashes,29 approved
equipped action scenes and all recipes are frozen in `plan.json`. The new
material adapter reuses the approved R140/R141 recipes. It checks original mesh
and shape-key coordinates/transforms and unrelated material slots before/after;
it never saves or changes the source model or its motion. Team masks are actual
3D material-ID renders, including the painted shield, not hand-painted sprites.
Original surface textures/UVs and roughness remain intact.

Six lower horse layers and seven upper rider/shield layers support42 independent
combinations per action. The Bay lower and Chi-Rho upper reuse their exact base
layers. The other319 layers are rendered separately across all29 actions and
eight horse facings, including all eight relative shooting aims. This avoids
rendering/caching42 duplicate complete horse/rider banks. Base geometry shadows,
seat anchors and pivots are reused from the same verified action. Changed
appearance cross-layer indirect lighting is not recomputed for every42-way
pair; compare extreme light/dark combinations during assembled visual review.

`render.py` derives the frozen R164 exporter without modifying it. Every
variant must have identical alpha, bounds, frame table and page layout to its
base. `finish_pack.py` checks every color/mask crop after packing; a distinct
variant that changes no RGB pixels is refused. `assemble.py` checks every layer
before creating a fresh package under the owned runtime component. It writes
377 catalog entries, a complete manifest/contract and hashes. It never installs.

`run_variants.py` waits for R165's complete29-action/zero-duplicate-layer audit,
then runs one hidden Blender worker with two CPU threads. It uses the same
12GiB stable30s launch floor (R167 recovery),3GiB CPU finishing floor,2GiB live RAM reserve and
25GiB disk reserve. Initial full variant export requires50GiB free disk. It
preserves and retries only its own proven memory-guard stops, bounded twice per
job; other failures stop for review. The total queue wait/run is bounded48h.
It cannot silently adopt partial output. No foreign process is stopped.

Live state is `_work/progress.json`; the base's current state is
`../r165/_work/resume_status.json`. A waiting process is not a render in progress
and no elapsed-time estimate certifies completion. The base's measured forward
pilot took575.8s for512 pairs; changed-layer timing is not yet measured and319
jobs can take many hours. A complete receipt exists only after all native jobs
and pixel/layout checks finish.

Remaining gates before an in-game test: full native export; assembled visual
review including extreme coat/pattern pairings, team colors/shadows and shot
layer alignment; actual atlas residency/performance measurement; committed
package/source build, ABI/coexistence and guarded deployment; author live QA.
The separate R164/R165 and earlier animation approvals retain their exact scope.
No new art approval, installation or game acceptance is inferred here.

Start (once, after checking no owned worker lock/process is active):

```
python art/border_rider/production/r166/run_variants.py --blender "C:/Program Files/Blender Foundation/Blender 4.4/blender.exe"
```

Do not edit frozen recipes while either producer is active. Preserve failure
logs/partials before making a separately documented correction.
