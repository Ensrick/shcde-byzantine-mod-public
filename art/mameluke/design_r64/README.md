# R64 descending saber follow-through

The author approved the R63b upswing on 2026-10-08, but requested a fuller descending follow-through. The exact quote and protected source hashes are recorded separately in `../design_r63/AUTHOR_UPSWING_APPROVAL_2026-10-08.json`. R63/R63b files and receipts remain immutable.

This candidate keeps the entire existing full-body source action. Between source frames 28 (contact) and 42 (start of the approved upswing), a smooth complete-pose blend extends the descending finish toward the source's own low-drop pose. Torso, head, guarded arm, clavicle/pelvis travel and seated-leg compensation follow the same existing complete-action recipe. No original fingers, mesh weights, hand locations, gear dimensions, materials or horse action are edited. Frames 42–71, and the initial stroke through frame 28, must equal the original replay exactly.

The deficiency is an author-reported early rebound/incomplete follow-through, not a clearance-test failure. Existing zero-contact receipts do not constitute artistic approval. This is a separate review candidate; it is not exported or installed. Verify all 72 native samples, inspect the low finish from two angles, then render the complete 1.8-second action for author review. Save/reopen checks must precede delivery of a playable Blender scene.

Headless entry point: `melee.py action=uppercut mode=probe` (finite checks plus four key poses); `mode=review` renders the full action at the same cameras and timing as R63b. Sources are the actual hashed R63b adapter and Cataphract R56e action, locally AI-authored and author-approved for reuse, not a human motion-capture reference.

## Reproduce the review

Run from the shared repository using `art/varangian/gear/run_blender.ps1`, with the absolute private script path and a unique `-Tag`. Wait for its confirmed process exit before launching the next Blender job. Use `-ScriptArgs action=uppercut,mode=probe` for `melee.py`. Once all checks pass, `render.py` with `action=uppercut,mode=review` renders the complete action without duplicating the expensive checks. Run `compose.py` with the configured Python runtime to assemble the untouched PNGs. It preserves the source's 1.8-second timing: 36 images, 50 ms each.

Then run `bake.py action=uppercut` headlessly. It first opens the actual approved R63b playable scene and checks all 30 protected upswing samples against the candidate. It captures the complete 72-frame action plus the repeated endpoint, saves the native candidate, reopens it, and compares rider/horse bases, rider/saber world matrices, the right-hand matrix and the appended live coverage vertices at every sample. Original horse armor is not modified by this bake. The resulting JSON receipt is required before claiming the playable scene verified.

Current outputs are in `D:/CodexArt/shcde-mameluke-design/design_r64/`. This round corrects the overhand-plus-upswing combination. The older R63 two-overhand combination is historical and has not received this correction or author acceptance.

## Review evidence

All 72 native samples pass the existing guarded-arm, fixed-grip, original-finger/left-control and selected saber-surface checks. The 59 source samples outside the adjustment interval match the original replay exactly. All 30 PNG pairs in the upswing portion (15 frames from each camera) have identical pixels to the approved R63b renders. These are finite, action-specific checks, not a universal anatomy or continuous collision guarantee. The new descending stroke still requires the author's visual review.
