# R157: sliding lance along the rider's back

Author2026-10-13: “It should naturally slide along his back rather than move out
of the way of his elbow robotically”. Isolated3D source correction only. Claude
remains general Border Rider owner. No active input, sprite, runtime, installation,
game or desktop change.

The selected candidate is **C**. On 2026-10-13 the author approved the shown
complete forward-shot lance motion: "Good, that's right". approval.json binds
the exact source and shown GIF; cape/sling/gear contacts remain open. Its original R147 rider,
fists, horse, cape, bow, shield, model/UVs/materials and action clocks are retained.
The full2.76m rigid shaft stays supported at the R155 anatomical RIGHT saddle-side
bearing. Its extra lower length pivots along the right flank at the same lower
height; the butt is not a rigid bolted mount. No socket, bracket or invented ties.

## Contact and motion

torso_hull.py selects2052 actual outfit vertices through their original source
index and pelvis/spine/clavicle weights. Cloak, elbow and forearm do not drive the
shaft. Torso yaw moves the contact across the **back** hemisphere. The early
counter-rotation sign put the contact on the side/front during the draw; those
probes are retained as failures, not working references.

One global back-contact rule is used throughout the shot, with a measured torso
support line and temporal smoothing. There is no per-frame menu of alternate
angles chosen to escape an elbow. The lower support stays on the right side while
the upper portion can slide across the back. The fitted sling follows the body
and shaft cuffs. This is a geometric contact reconstruction, **not free native
rigid-body or leather physics**.

A is self-rejected: following the loose cape let the shaft drift337mm from the
back despite a zero body-intersection result. FITTING_FAILURE_A.json preserves
that source and media. Earlier R156B also remains failed: discrete fitting
branches snap in recovery and produce quarter-frame body crossings. Its exact
source/clocks/audit/shown media are bound in AUTHOR_CORRECTION.json.

## Actual review gates

build_C_portable.json binds the saved C scene and original preservation fingerprints.
saved_audit_C.json is the authority for477 quarter-frame samples: original
preservation, rigid shaft, saddle-side bearing, complete nine-mesh horse/body
selection, all visible gear contacts and nearest torso-contact distance.
Body/cloth contact failures are never waived by a process exit0. Source approval,
cloth-contact resolution and final bank/game acceptance are separate.

The native render uses existing sprite lighting and materials. Three cameras each
have full and close views over the complete four-second draw/release/recovery.
Two40-frame GIFs, six decoded40-frame sheets and a phase sheet are provided.
Review all frames; the first GIF frame is not action review.

Only **standing_aim_0** is covered. Maximum-right/rear and other aims, riding and
independent horse clocks, coat/shield/facing variants, layers, joins, export,
runtime assignment, installation and author in-game acceptance remain open.
The source carries no whole-unit/game-ready approval.

## Reproduce and hand off

Use hidden headless Blender4.4 through ../rested_carry_r149/run_local.ps1, fresh
log tags and two threads. Existing output paths refuse replacement.

1. build_C.py captures the complete torso-driven path and retains all original
   actors. New equipment keys use source_clock*2.0 for half-frame captures;
   native default key-time floating roundoff is bounded and recorded in R156's
   native probes. The original source clock is untouched.
2. audit_C.py reopens the exact saved source and records actual mesh/contact
   results over the complete clock, including recovery and the cyclic boundary.
3. render_C.py creates240 native PNGs; after actual exit, compose_C.py produces
   the complete GIFs/decoded sheets. Open all six sheets and the phase proof.
4. finish.py freezes the exact reviewed source/media/audit and verified backup.

Keep original source approval and the R155 shown saddle-side placement separate
from approval of this changed full action. Do not install or propagate this trial
until remaining fitting and wider action/variant coverage are resolved.

Process lessons: resolve contact on the anatomical torso, not loose cloth; a
straight shaft needs a support/tangent line, not merely a point near a shoulder;
use a back-facing contact throughout torso rotation; support the shaft at the
saddle side while allowing its extra length to pivot. Check intermediate meshes,
distance from the body, movement continuity and actual source clocks together.

C excludes frame811's source reset sentinel. The120 authored poses are691..810.
The original eval_time curve drops1190->0 across810..811, so fractional sampling
there rewinds the entire source action. That reset must not enter path smoothing
or be exported as another pose. RESET_KEY_FINDING.json and clock_diagnostic.json
bind the finding. C captures239 valid half phases; its477 valid quarter samples
have zero hard lance/body/horse crossings, maximum axis change0.376 degrees per
quarter frame, and at most40.9mm centerline distance from a torso contact in the
upper-back region. This is centerline distance, not shaft-surface clearance.

Raw material receipts have live host-image paths and remain locally preserved
with hashes and a verified backup. Portable summaries retain original mesh,
host/action/pose fingerprints and all80 material identities. audit_C.py can use
the portable record and compare all actual materials directly between the frozen
original scene and candidate. render_C.py also accepts the portable record.

To replay without overwriting review evidence, copy the scripts, portable build
record and back_support_recipe_C.json into a fresh sibling review folder at the
same depth. Keep the source scene referenced by the portable record unchanged.
Run its audit_C.py and render_C.py there, then compose_C.py. Sources, prior media
and historical failure receipts are never replaced. No bank-wide source verdict
or installation follows from this one reviewed forward action.
