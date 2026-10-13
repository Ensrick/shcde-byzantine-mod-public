# Cataphract R109 — current-outfit relaxed idles

Proposed native fitting review. Author approval, sprite export and game
installation remain separate. See progress.json and the actual owned job receipt.

Two complete3.6-second clips retain the original R46/R48 motion: gentle horse
head turn and a separate rare lift/shake/lower. Rider motion remains3.6seconds;
horse body tempo remains1.8seconds. One steel scale outfit is used throughout,
with mace, small round white-flower shield and darker Black horse. The helmet
uses exactly the two R108 brighter textured steel shaders approved by the author.

## Current method N

Fresh native Cloth trials A-M failed and are excluded. Their setups, recipes,
logs and completed raw cycles remain local; INCIDENT.md records the findings.
Do not start another long fresh solve simply by increasing warmup or damping.

N fits the approved R90 static hanging drape through the current chest frame,
then retains every original chest-local idle displacement. The sewn15 points
stay unchanged; the next15 transition the fit. Original cloth topology, UVs,
team shader, thickness/smoothing and flat tailoring key remain. This is fitting
an existing secondary-motion cache, not a new cloth simulation. It preserves
the complete original body action and closes at the original loop endpoint.

The plume uses idle-specific damped length-preserving original rings, fixed
native roots and actual helmet contact. It is a spring-chain solver, not Blender
Cloth. Both source plume and helmet samples match at all145 native phases, so
one plume cache is shared honestly between the two separately saved actions.

## Checks and visual review

Saved scenes are reopened. Each R97 idle protects103 original meshes/UVs/weights/shapes,
98 original material graphs,85 image signatures (packed payloads where present),18 original actions,
2 rest rigs, all original attachments/visibility and145 original rig poses.
Actual equipped half-phase checks cover289 phases per clip, including recovery
and loop join, with the original arm guard and original shield elbow range.

Check the complete rendered cloth after original Solidify/Subsurf, against
actual current torso, boots, horse, rear armor, tail closure/lining, saddle,
hands, shield parts, helmet, mace and reins. The exact native R90 tucked shoulder
seam polygons and fully weighted original sewn-neckline exclusion are the only
allowed contact region. Existing shoulder-fold
contacts are reported explicitly; no zero-contact or continuous-collision claim.
Blender may change a deformed quad diagonal, so stable evaluated polygon identity
is used for the seam region, with native topology verified. Original exclusion
weights are read from the actual source: each evaluated polygon vertex must
have weight exactly1. The exact-static-only gate was too narrow for a moving
fold; its RED report remains intact. All28 new torso-contact polygons have
original sewn weight1 throughout. No height/distance allowance is enlarged.
The earlier invalid triangle-equality gate and its log are preserved.
New/free-cape contacts fail. `classify_seam.py` records classification separately
from the unchanged full native observations; it does not erase shoulder contacts.
Report-guard fault injection accepts the actual complete native observations and
refuses missing phases, omitted equipment, new horse contact and changed source
topology. This tests the classifier, not new motion or in-game behavior.

Three fixed cameras show each entire action; four closeups show the rider.
Native Cycles16/OptiX uses established Hoplite sprite lighting. Every decoded
video frame must be inspected from all cameras. Composition adds neutral backing
and labels only; no image painting or scene-hierarchy rotation is involved.
self_review.json records actual agent review, separately from author acceptance.

## Reproduction

Preserve this case and its outputs. For a deliberate reproduction, copy only
its Python scripts/run.ps1 and head_turn_setup_receipt_M.json to a fresh sibling
review directory. The latter supplies the current actual collider names only;
no M simulation/setup is executed. All pinned original native sources must be
available at their original repository paths, restored from their verified
private archives where needed. Run the following stages from the repository root,
substituting the fresh sibling directory for relaxed_idle_r109:

```powershell
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script capture_inputs.py -Tag inputs
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script fit_preserved_motion_n.py -Tag fitted_motion
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script plume.py -Tag plume -TaskArgs head_turn
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script source_seam_zone.py -Tag source_seam
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script finalize.py -Tag turn_native -TaskArgs head_turn
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script check.py -Tag turn_check -TaskArgs head_turn
& art/cataphract/review/relaxed_idle_r109/run.ps1 -Script render.py -Tag turn_views -TaskArgs head_turn
py -3 art/cataphract/review/relaxed_idle_r109/compose.py head_turn
```

Repeat finalize/check/render/compose with head_shake, retaining distinct logs.
No source file is saved. The runner permits one owned hidden bounded job at a
time,2CPUthreads and one scoped existing OptiX device. No dependencies/settings
are installed or changed. Intermediate frames remain in the owned ignored work
area; Downloads is not scratch. Private final backup includes actual final native
files/caches/review evidence and verifies every archive entry after reading it.
Failed native/raw files remain local with a hash inventory instead of repeated ZIPs.

## Remaining scope

Author verdict on these complete current-outfit idles is pending. Lance carry,
other shields/outfits, full facings/team masks/variants, native timing/routing,
sprite bank and game acceptance remain separate. The earlier prepared rare-idle
selector is an offline reference (one shake per eight choices, at least four
gentle choices between shakes), not installed behavior. Preview looping does
not imply frequent in-game head shakes. No game/Steam/desktop operation here.
