# Foot equipment R2

AUTHOR REJECTED hand/guard fitting,2026-10-08. The bounded PASS below was not a
grasp-clearance check. Failed scene/receipt/media are preserved. Current incident
and proposed correction: ../foot_grip_r3/INCIDENT_2026-10-08.md and README.md.

PROPOSED equipment fit, author review pending. Not completed source animation,
cloth approval, sprite export or an installed replacement.

Author selected the downloaded Oakeshott Type XIV with dark brown leather grip.
Its source and CC BY 4.0 attribution were registered in sword_options_r1 and
CREDITS.md before fitting. Material base is reversible sRGB #4a2816; original
leather normal/roughness and steel maps remain. No image generation.

## Fit

Private trial D, `foot_equipment_r2.blend`, SHA256
a53628e87c4a8087726e0638833edc05fc14c8978f600893e6dab39bf2d9eb66.
Failed R1 remains untouched and hashed in `manifest.json`.

The original purchased sword's disconnected parts identify the original handle
(80 vertices), guard (78), blade (49), and pommel (16). Its measured handle
center, longitudinal grip axis and blade face normal establish the right-hand
frame; the new source grip center is aligned to it. Uniform scale2.692498 is
relative to the one-unit evaluation display, matching the old sword's overall
extent along its grip axis. No source vertex edits or fist rotation changes.
Final visible sizing/contact still needs the author's verdict.

Shield correction is a constant45-degree left forearm pronation about its actual
local longitudinal Y axis. The wrist local, all original finger locals and rigid
hand/handle relationship remain fixed. Shoulder/elbow/wrist positions, head,
torso, legs, right arm and original meshes/actions are preserved. This is a
bounded source audition, not calibrated clinical joint-limit certification.

Reopened half-frame checks:151 poses,16 actual surface phases. Failed R1 has
up to10 shield/weighted-torso segment-triangle crossings; D has zero in the same
nonempty selector. New sword/nonhand-body crossings zero in these samples.
Original mesh/rest/local coefficients preserved; bone sockets zero separation;
physical mount error at most1.05e-6 scene units, grip-anchor error5.13e-7.
Contained/coplanar contacts and skin-to-grip fit are not certified by these gates.

Four full Cycles body views, four grip/detail views, the selected sword and
both final composite pages were opened. Paired native mask alpha was checked
and used for team compositing. Native team1 RGB
comes from the recorded game palette. The shield-back close-up is occluded by
the mantle; the right close-up shows handle/fingers but the forearm strap fit
remains unfinished. No independent review or author approval is claimed.

## Still Open

The existing R1 frozen cloak/mantle are retained, NOT rebaked for the changed
forearm. Their loop join/contact issues remain open. Only phase270 has final
production-material visual review; half-frame geometry/pose auditing is not
complete-action pixel review. The full fitted action and fresh cloth must be
reviewed before animation approval/export. Other shield variants and all new
one-handed combat/movement actions remain future work.

Actual selected media are in Downloads; hashes in `manifest.json`:
`Crusader_Type_XIV_Shield_Fit_R2_Review.png` and
`Crusader_Type_XIV_Dark_Brown_Grip.png`.

`probe_fit.py`, `fit.py`, `audit.py`, `compose.py`, `record.py` are headless tools
with explicit private source/output arguments. Fixed-camera rendering uses the
existing foot_sword_shield_r1/render.py, with Cycles persistent data disabled.
Run the same audit against any next trial; do not close X-ORDERS-03 on these
partial equipment checks. Failures/lessons are in `FAILURES.md`.
