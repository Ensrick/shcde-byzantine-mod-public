# Sword celebration stance adaptation, 2026-10-07

OPEN, corrected source review pending. Internal saved-scene inspection found a
27.476mm vertical drift of the actual boot-sole samples in the first body trial,
SHA-256 `0366fe70878f273d4b1fae2d71a76e9a3988e0c5fda284412ce098389c41e797`.
The author has not seen or rejected this trial. No sprites or installed version
exist. Its scene, builder, manifest, proof images and saved diagnostics are
preserved under `review/sword_celebrate_r1/failed_unplanted_*` and
`Failed_Unplanted_Celebration_Body.blend`. The initial cloak run was stopped
before freezing or complete motion rendering.

Contract: raise, hold and lower the sword on the current R7 actor; retain the
original fingers, native rig, equipment mounts, fitted gear and planted stance.
Full source motion, equipment and fresh cloak review remain required; source
approval and later runtime acceptance stay separate.

Reproduction: 361 quarter-frame native poses, including91 actual integer boot
surfaces, select11 nonempty sole vertices per side in `Varangian_Armour_BG`.
`plant_regression.py --baseline` verifies the retained scene hash and returns
RED against the same4mm action-specific stance preservation gate used for the
corrected scene. This is source-relative footprint tolerance, not clinical
anatomy or continuous collision validation. Earlier prop checks did not measure
the actual sole drift and thus could not detect the failure.

Cause: the older native salute solved its legs around its own guard; multiplying
its per-bone relative transforms into the different R7 guard does not preserve
its world-space foot targets. The narrow correction reconstructs both native
leg chains at the R7 ankle footprints and foot orientations, retaining the
source knee bend planes and segment lengths. Unreachable targets stop the
builder; no bone stretching or source geometry edits are allowed. Current sword
and shield motion are retained. Reopen and rerun the sole gate before cloth,
then after cloth and across all equipped final poses. Preserve the failed trial.

Reviewer: Sol (ChatGPT Codex), self-audit. Complete multi-angle source approval
is still pending. No live test, export or installation is claimed.

## Salute sword/helmet crossing and reporting failure

The complete native surface checks are also RED on the initial salute. At57–79
the sword crosses the helmet mail/coif and, at63 onward, the head/steel/gold.
The first body receipt already contains those contacts. The checker writes its
bounded observations before its final assertions; Blender prints `Blender quit`
even on a script failure. The review mistakenly treated that output as a pass
and continued to cloth. This was a reporting/runner failure, not a passing
contact result. The complete head-crossing assertions did stop the later
pipeline. Preserved failed final scene SHA-256
`b7810bc0755dc213d289ca8fbebbdd2238d7a11513f8b7fed2aa62248cc6dd0b`,
plus `failed_helmet_*` observations and native arm probe.

The actual saved shoulder/elbow/wrist and blade-tip probe locates the raised
grip next to the head: hand(-.050,-.035,1.435m), head(.002,.074,1.399m).
The current R7 grip on the older B3 arm path does not clear this helmet.
A smooth right-shoulder world-Z outward turn transports the entire existing
arm chain50degrees at the salute, fading through entry and recovery. Original
forearm/wrist/fingers and rigid mount remain unchanged. Native elbow flex and
leg footprints are checked separately. This is a candidate fitting change,
not a clinical limit or a certified retarget.

Correction gate: run the complete body, plant and equipped checks before any
cloth bake; repeat them on the reopened fresh-cloth scene before rendering.
`all_passed` stays false until every actual contact/preservation assertion
passes. The serial runner records failed/complete state and completed stages;
the receipt freezer refuses a report without the final positive marker.
The real failed surface report is retained as a negative regression fixture.
Complete multi-angle source review and author acceptance remain pending.

## Corrected saved source, author verdict pending

Final candidate `495ba55518b27c70ba01a67e6a66cb220a1d433e654b875820772a4caf2079bb` reproduces GREEN for the unchanged
plant gate (0.298mm) and full equipped gates before and after fresh cloth.
Both saved reports explicitly mark all_passed; the serial worker completed
every stage. Read-only asset comparison has zero differences for69 original
meshes/53materials/65 native bones, with explicit actual external-image coverage.
All303 final images and all three constant30fps MP4 containers were reviewed.
These correct the observed internal failures; complete action author approval
remains pending. No installed scene exists and no in-game verdict is claimed.
