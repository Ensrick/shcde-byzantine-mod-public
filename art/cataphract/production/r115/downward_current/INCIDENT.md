# Downward clasp A: saved contact gate rejected the fitted trial

2026-10-14, agent self-audit. No author or live-game failure; nothing installed.

Contract: carry the approved cuff/shoulder/helmet appearance and shallower clasp
through the original complete downward action, without changing hands, source
motion, armor texture/UVs, horse, cloak or plume. The rigid clasp must not cross
the actual chest surface at the checked phases. Whole-action material review and
author verdict are separate from this numerical gate.

Failed native A: `be8455bdf770ee1a707d9a9703a94003e3923f2fe008f9f1f140f669d484ce2c`.
The exact scene is retained in `_work/Cataphract_Downward_Current_A.blend`;
`_work/failure_A/preserved_manifest.json` hashes the retained runner, recipe,
receipt, failed check and logs. No files were overwritten to hide this failure.

Observed: all original-data preservation gates passed, but the fresh saved
401-quarter-frame gate found 16 phases with intersections, maximum 13 triangle
pairs at frame26.25. Minimum actual sampled back clearance was -1.456mm. The
49-anchor/ray fitting proposal therefore did not certify the full rigid disk.
This is why fitting and actual saved geometry remain separate operations.

Reproduced: `diagnose_contact.py` reopens A and repeats its actual body/clasp
BVH query at ten diagnostic phases. `contact_diagnosis.json` records RED at the
original transform; a 2mm outward normal displacement clears all ten probes.
The same current armor/materials were rendered at26.5,65,67 for front, quarter
and full-horse views before correction. Sparse anchor/ray coverage is an
insufficient contact certificate on this curved engraved surface. The specific
unsampled surface feature is not claimed independently identified.

Narrow proposal B: add that measured 2mm seating allowance to every native clasp
key, preserving its approved diameter,4mm depth and orientation. A constant
allowance avoids a collision-reactive pop. Keep A and the measured failure.
Use the unchanged 401-phase actual saved geometry gate on B, then inspect the
complete production-material action. A constant allowance is not a general
cloth/attachment algorithm and will not be applied blindly to other actions.

Review status: B saved gate, full visual review and author verdict pending.
Continuous collision, every future appearance and game rendering remain outside
these finite source checks. The first complete one-appearance/both-weapons game
test and final unit acceptance remain open.

B result: fresh saved401-quarter-frame gate GREEN, zero actual clasp/torso
triangle pairs; original downward body error0 and transform error5.04e-7.
All nine decoded chronological pages and native close-ups were inspected.
Finite back clearances0.54..23.49mm are disclosed; no zero-gap flushness claim.
Author verdict remains pending. No game installation.

Preview-only follow-up: the initial whole camera cropped the full-reach lance.
All original raw/encoded media and render metadata remain retained. A fixed
camera fitted to evaluated bounds across all51 phases gives43px minimum alpha
margin. The initial framing helper lacked Blender PIL; its source/logs remain
in _work. Native image reads fixed that tooling failure without an install.
