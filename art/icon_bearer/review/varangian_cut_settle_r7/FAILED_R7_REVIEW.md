# R7 native cloak boundary rejected

The accepted complete pose path and original grips are protected. Whole equipped
retiming compares with zero matrix difference; the reopened body audit passes.
The fresh R7 air12 bake still fails the actual recovery boundary. Source and
logs remain in D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r7 and
art/varangian/_scratch/logs/ib_cut_settle_r7_*. The report is preserved here as
rejected_r7_settle_audit.json.

At actual recovery (f255), R7 cape differs from entry by 79.58 mm RMS / 271.42 mm
maximum, with runtime RMS velocity 700.90 mm/s. At the later original held pose
(f280) it is still 42.66 / 156.05 mm. Both are rejected by the unchanged local
25 / 100 / 100 review guards. R6 at active recovery was 363.07 / 1076.82 mm and
984.91 mm/s. Slowing reduced lag but did not establish a settled final frame.

Inspection of the production recipe shows that --settle-drag reintroduces
native air12 at recovery, while Cotton defaults to air1. R7 used constant air12.
Hypothesis for R8: this velocity drag delays gravity-driven return on an already
slower body. R8 retains the identical passing R7 body and wind/cloth/colliders,
restores native constant air1 and forbids recovery drag keys. Test against the
same actual evaluated-mesh gate; do not loosen it or append a standing pause.
No geometry filtering, cloth blending, sprite/runtime writes or author approval
is claimed. Art reviewer is the implementing Codex session, not independent.
