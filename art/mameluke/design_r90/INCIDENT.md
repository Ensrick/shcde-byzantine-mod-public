# R90 neckline fitting review

Author report, 2026-10-10: “It looks like the neck is sitting outside the armor
and there's an open bit below he neck. I think the scale might be a bit small”.
R89 is frozen at 2d3e436e, native SHA256
db00b5206c026c356da24b050025923e6ebdc6cf8e3eba491af0b5bdade679fc.
Its verified Downloads archive, scenes, renders and receipts remain unchanged.
This is a native art review failure; nothing from these trials was installed.

## Findings and contract

Actual head-only source includes a broad, jagged lower neck/shoulder edge.
The fitted Nordwar padded collar ends below/inward of that edge. Isolated
actual head/coat Cycles views reproduce the front opening and exposed lower
neck edge. Overall suit size is not established as the cause. Root confidence:
high for the local mismatch, untested for complete-action fit.

| Requirement | Candidate evidence | Acceptance |
| --- | --- | --- |
| Cover lower-neck opening and seat neck within collar | Matched front/side/back/quarters and 12 actual bind-triangle opening rays | Author pending |
| Keep proportions/limbs/waist/boots/head/grips | Scoped upper neckline only; exact other geometry/rig/action checks after reopen | Automated preservation; visual review pending |
| Retain all ten established appearance sets | Original registry, shaders, packed images, bindings preserved after reopen | Automated preservation |
| Keep complete original scale outfit | Same vertex/face counts, UVs, skin weights and topology | Automated preservation |
| No runtime/game/Desktop work | Separate native paths and scripts only | No deployment |

## Preserved trial and correction

`fit_failed_collar_only.py`, `trial_collar_only_preserved.py`, first trial
images and `existing_collar_seat_trial` logs retain the first attempt. It
covered the front opening but lifted the collar away from the upper garment
lip at the rear. That isolated fitting is withdrawn. Current `fit.py` extends
the operation to the adjoining coat/strap neckline, with smooth lateral falloff
and fixed outer shoulders. All changes derive directly from R89, never from a
previous trial. No new neck tube, skin painting or donor remapping.

The first trial runner imported `fit`; to reproduce it explicitly load the
frozen `fit_failed_collar_only.py` as `fit` before executing the preserved
runner. Its raw images are immutable under the private `design_r90/trial` path.
`trial_join.py` renders the corrected local join independently.

The 12-ray regression shows no cloth at the reported front opening in R89,
and cloth on the same rays in the candidate. This is bounded evidence, not a
naturalness metric or a guarantee of every skin/cloth contact. The original
front lacing slit is a separate source detail. Six native idle geometry samples
check finite/non-dropping evaluated geometry only. Other action clearance,
full variant gallery, sprite export, installation and live QA remain open.
Self-review only; no independent reviewer or author acceptance is claimed.
