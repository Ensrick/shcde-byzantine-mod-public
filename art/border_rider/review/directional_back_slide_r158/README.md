# R158: far-right and rear carried-lance source review

**Current result:** the rear D source passes sampled hard lance/body/horse checks.
The far-right J source remains **FIT-FAILED**: 25 quarter-phase Upper outfit
crossings and maximum measured torso separation 194.7mm. Its full clip is a
motion diagnostic for author review, not a promotable equipment source. All
source/export/install gates remain closed for that failure.

Author 2026-10-13: "Good, now show me the far-right and rear shots with the lance
sliding naturally along his back."

The forward R157C verdict remains frozen in its own approval receipt. This round
adds isolated source previews for standing_aim_3 (far-right/rear-right, +135 degrees)
and standing_aim_4 (rear, original opposite turn retained). Claude remains the
general Border Rider owner. No active bank, sprites, runtime, installation or
game/desktop change.

## Source and protected details

case.json binds the approved forward source, original R147 directional sources,
and actual recipe/helper hashes. Each directional source has 208 original meshes,
78 materials and 34 action records. They differ from the forward assembly;
coverage is compared against each actual source, never an assumed shared count.
Original rider/fists, horse, shield, cape, bow, UVs, material bindings, host states,
action curves and nine complete evaluated poses are protected. Only new guide,
rigid carried lance and fitted sling/cuffs are added.

The full shaft retains the RIGHT saddle-side bearing. Its extra lower length can
pivot down the right flank; the butt is not bolted to an invented mount.
The sling is fitted geometry, not free rigid-body or cloth simulation.

## Failed trials and corrected rule

FITTING_FAILURE_A.json preserves the direct-copy angle-wrap failure and saved
trial scenes/caches. TOOLING_FAILURE_B.json records the separate metadata/path
and source-count errors. All failed headless logs remain local; no failed stage
is promoted on a process exit alone.

B removed the yaw wrap but retained a world-Y silhouette constraint. Its far-right
saved audit found 120 quarter phases with shaft/outfit crossings. Anatomical
identification found zero torso-selected vertices at those crossings: the shaft
crossed sleeve geometry as the rider turned. crossing_identification_B.json and
saved_audit_standing_aim_3_B.json preserve the exact failure. The rear B source
had no hard crossings; that narrower result did not certify the far-right action.

C uses local_back_path.py: continuous unwrapped torso yaw and one smoothly bounded
back-hemisphere contact rule. The full torso support envelope is calculated in
the actual captured torso coordinates, including its entire height. Smoothing
is applied across the complete valid action, then a single global support margin
is measured. The elbow, loose cape and per-pose alternate-axis choices do not
drive the shaft. The original source actors never change.

## Review and reproduction

Use hidden headless Blender 4.4 through ../rested_carry_r149/run_local.ps1, fresh
log tags and two threads. Run build_standing_aim_3_C.py and
build_standing_aim_4_C.py, then their audit scripts. A complete saved-source audit
is required before promoting a candidate to author review. The 120 authored
poses are 691..810; the original reset sentinel at 811 remains excluded, as in
R157C. A saved audit checks 477 valid quarter phases, all nine hard guard meshes,
every visible original gear mesh, rigidity, saddle bearing and back distance.

The selected sources for author review are the far-right J candidate and rear D
candidate. D's far-right source remains failed: its lower shaft crosses lower
outfit/horse geometry. E/F delayed-angle and G/H body-offset probes did not clear
all ten diagnostic poses. I's sliding bearing also remained failed; it is not
the selected attachment. The approved RIGHT saddle-side bearing stays fixed in
both selected sources.

J preserves the continuous B path and adds one smooth rearward back slide driven
by sin squared of half the unwrapped torso yaw, with a 0.15m maximum at the upper
guide reference. The constant choice was tested as a whole-action parameter,
never per-pose alternate axes. The ten-pose probe is only preliminary; the saved
477-quarter-phase audit and complete native review remain the actual gates.

Run build_standing_aim_3_J.py and build_standing_aim_4_D.py, then their corresponding
audit/render scripts. For composition use compose.py J standing_aim_3 and
compose.py D standing_aim_4. It makes full and close 40-frame complete draw/release/recovery
loops in three views. Inspect every decoded sheet and the phase sheets before
sharing. Image layout preserves aspect ratio; no textures or model pixels are
repainted. The final review manifest binds the scene, audit and media hashes.

Raw material fingerprints contain host-image paths and stay locally preserved.
Portable summaries keep all original mesh/host/action/evaluated-pose fingerprints
and all original material identities. Saved-source audits can compare every
actual source material directly when the raw receipt is absent.

Replay renders/audits in a fresh sibling review folder with these scripts,
portable records, support recipes and local_back_path.py. Keep referenced frozen
sources unchanged. Existing scene/media paths refuse replacement.

Author verdict, recorded sling/cape/gear contacts, other aims/riding/independent
horse clocks/coats/shields/facings/layers/joins/export/runtime/install/live QA
remain separate gates. This is not whole-unit or game-ready acceptance.
