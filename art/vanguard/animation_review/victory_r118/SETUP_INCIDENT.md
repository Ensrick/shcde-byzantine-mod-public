# Offline checker/render entry failures, 2026-10-07

Both mandatory failure-review documents read before correction. Candidate scene
and source hashes remain frozen; failed recipes and diagnostic receipt retained.

Checker failed before sampling: `common` imports `core_common`, which captures a
scene rig at import. A factory-startup checker has no rig yet. Replace that
scene-bound convenience import with the standalone action helper and file hash;
load each actual scene explicitly. No checking tolerances or asset data changed.

Camera check failed before any frames were written. Diagnosis found a `Cube`
outside the active render scene in the global Blender object inventory. Audit
active-scene membership and restrict framing to actual scene objects. Do not
delete model data or widen the camera to include unrelated datablocks.

Run corrected entry points with `--python-exit-code 1`, preserving original logs.
Only complete reopened asset/body/contact checks and full visual inspection can
make the candidate reviewable. No native export, game install or live QA here.
Self-audit by Sol; this local setup fix does not certify the animation.
