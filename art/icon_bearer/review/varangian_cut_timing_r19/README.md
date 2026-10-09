# Icon Bearer R19 timing review

Author: “It's still a bit fast”. R18 at90% original speed is preserved as a timing revision, not accepted.

R19 presents the same complete38-frame R17 game/rear review at80% original speed:24 source-phase frames per second, active duration1.531250 seconds. This is11.111% slower than R18. Native scene, poses, materials, grips and frozen cloth samples remain unchanged; this is a review playback setting, not a cloth-only rebake or a deployed cadence change. The original cloak-return guard remains RED/open.

Reproduce in a fresh case/output folder with `py -3.13 art/icon_bearer/review/varangian_cut_timing_r19/package_speed.py`. Exact palette-index mapping preserves every decoded GIF RGB byte. All38 delays and139 decoded90Hz MP4 frames are checked. Final sample is retained once; no standing tail is added. The lossy video is a viewing companion, not the pixel identity proof. R18 source checkpoint:01c41d23dfe7ff92f51a478401ea2537b8c6dbb4; native R17 source checkpoint:bdaf7c9655eff43a811c5d356af358a039bd6bc8.

Timing remains PROPOSED for author review. Prior native contacts and rig/material audits cover the unchanged source, not a fresh velocity/loop acceptance. No source editing, physics bake, atlas export, runtime edit or game installation in this round. Publish only this new case and the four owned ledger rows using `record_review.py` and the shared-index protocol.
