# Vanguard javelin arm-plane correction, R111

Author rejected R110: "Exact same issue with the arm". Full action1..101 at40fps,
2.5seconds, release58/hide62, original three-javelin kit. Review-only candidate;
no native migration, sprite export, installation or game launch.

The whole right chain cocks farther outside/back, then drives forward into a
free-hand follow-through. The previous protected palm target kept the elbow
forward and prevented extension. Right-hand fingers, true shaft mount and
all R110 body/wider-step/guard/spare/appearance channels remain protected.
Held release retains its original palm position and aimed shaft; bare-hand
extension follows release, avoiding a fictional held-weapon constraint.

Human source: original Quaternius UAL2 CC0 OverhandThrow, installed under
art/shared_humanoid/assets, original fixed-view evidence in
art/reference_workflow/cases/vanguard-javelin-r74-donor. This is a shield/shaft
adaptation; do not copy raw retarget rotations as anatomical ground truth.

## Reproduce

Use headless Blender4.4 through `../victory_dig_r70/run.ps1`, loading the R110
scene frozen in `manifest.json`. Run `build.py`; it refuses changed source hashes
and writes to `D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-arm-plane-r111`.
`solved_motion.json` checkpoints the complete solve before curve serialization.
Reopen the saved scene for `verify.py` and `arm_contact_check.py`.

Run `render.py` with script arguments `proof front_quarter`, `proof sword_side`
and `proof rear_quarter` for fixed paired production close-ups. Run with
`full front_quarter`, `full sword_side`, `full rear_quarter`, `full game` for
complete clips. Pass actual argument arrays directly to the PowerShell runner.
Run `compose.py proof ...` / `compose.py full ...` with bundled Python.

Compare all decoded phases and the release/recovery, not the first GIF frame.
Receipts must match the latest scene hash; older trial images are diagnostic only.
Numerical hinge/grip/position checks do not certify human motion. See
`FAILURE_REVIEW.md` for bounded trial failures and why R110's gates missed the
author's complaint. Approval, native count-kit mapping and game timing remain open.
