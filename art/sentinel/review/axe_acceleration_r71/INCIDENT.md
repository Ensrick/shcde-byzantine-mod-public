# Sentinel horizontal preview pace — OPEN

Author: “The side attack appears to decelerate and is slow. It needs to
accellerate and be as quick as overhead”. Clarification: “I'm talking about
from the previews”. This is a failed **preview timing** review. It is not a
new report of in-game failure. R70 / 0.1.50 remains installed and its actual
live acceptance remains pending. Its deployment receipt is preserved unchanged.

Protected evidence: R70's complete horizontal GIF, source/receipt hashes,
current installed DLL/manifest/receipt and existing log are collected under
`D:/CodexArtReviews/sentinel_axe_acceleration_r71/preserved_baseline`.
The tracked baseline evidence records collection time and stability; no new
game session or desktop input was used or attributed to this preview report.

## Contract and findings

| Requirement | Candidate check / remaining acceptance |
| --- | --- |
| As quick as the accepted overhead | Complete horizontal action and recovery 1.6 s, 64 native 40 Hz preview frames, side-by-side with unchanged overhead |
| Accelerate into the strike | Actual equipped bit-centroid speed through source frames 19–31; complete decoded multi-view playback |
| Avoid slow settling pause | Retain source frames 31–43 but compress their 0.4 s to 0.14 s |
| Preserve approved path, steps, fingers and outfit | Whole-action shared mapping, sampled evaluated-rig equivalence, exact endpoints, original fingers, production current-look render |
| Preserve runtime and other unit work | Preview-only files; no installed files, combat/stat/audio/native clock changes |

Observed timing: R70 previews use the complete R53 horizontal action at 2.2 s,
versus 1.6 s overhead. Read-only equipped source sampling finds the blade already
accelerates during delivery (mean speeds 4.0, 6.8, 9.7, 12.8 m/s over successive
three-frame source intervals 19–31). The subsequent 31–43 interval is a long
low-motion settle. This supports a duration/settle correction; it does not
establish that the author's visual impression is a reversed source acceleration.
Source phase/pixel/timing regressions ensured complete playback but did not
compare the two actions' pace or reject excessive settling. Previous R53 source
approval is historical and preserved; the new timing has no author approval yet.

The candidate maps all channels together using a monotonic smooth phase map;
no limb/path edits, omitted recovery or independently sped-up axe. Native
attachment and geometry render follow the same mapped body. The original
Quaternius UAL2 Melee_Hook coordination is the existing motion reference through
Vanguard R69 / Sentinel R53; this is a local timing correction, not a new donor
transfer or claim that the AI-modified checkpoint is anatomical ground truth.

## Retimer implementation failure retained

The first dense-bake attempt failed the existing pose-equivalence gate before
saving: 3.37 mm / 0.406 degrees at the original fast-cut key (source 29.875).
No tolerance was widened. Report/log retained as `failed_near_key_retime.*`.
Blender's FCurve.update can merge nearby inserted keys. The original semantic
key mapped to target 22.55483, less than 0.01 frames from a regular dense key.
A scoped wrapper now gives every original semantic key priority, drops only
nearby numerical samples, and maintains spacing above 0.011 frames. The shared
retimer stays unchanged. The same actual whole-rig equivalence check must pass;
saved/reopened key retention and full native phase inspection remain required.

Self-audit reviewer: Sol (ChatGPT Codex). No independent review was performed.
Pose/timing checks and native pixels do not establish clean continuous anatomy,
real physical collisions or live integration. Preview approval is pending and
the pace issue stays OPEN until the author accepts the corrected result.

## Candidate checks completed

The minimal Blender reproducer confirms the near-key defect: four inserted keys become three after update, and the original semantic value 1 becomes 1.3. Original-key priority retains value 1. The corrected bake passes all 650 channels / 6,083 evaluated samples at unchanged thresholds: maximum position error 0.00001593 m, rotation 0.001948 degrees, scale 0.000001114. Fresh factory-startup saved-scene audit verifies all original semantic keys retained (time error below 0.000001782 frames) and all 40 original fingers (matrix error 0.000001133). Actual baseline timing is RED for 2.2-second duration and 0.4-second settling; candidate is GREEN for 1.6 seconds, 0.14-second settling and increasing delivery speeds. The semantic mesh/material/image/rest-rig preservation tool also passes; its documented simulation/modifier limitations still apply. The original 106 protected appearance/source input hashes remain unchanged. An initial read-only audit launch loaded a broken user addon; its log was retained and the worker was stopped. The successful audit used factory startup. No installed bytes changed.

## Complete review candidate

All 512 native frames/eight facings finished with zero canvas-edge clipping; exact alpha/team masks and independent actual-action/40-digit export pose checks passed. Sol inspected all 64 decoded phases at front/side/quarter/rear, enlarged side delivery 23-30 and the overhead comparison. Full accelerating cut, passing step and recovery remain visible with stable common pivot; no static-pose failure was observed. GIFs contain 64 decoded frames totaling 1600 ms each. Source-look approval and R70 installed receipt remain historical facts; R71 author approval is pending. No sprite package or game installation was changed.

Concurrent runtime observation: another task installed shared runtime 0.1.52 from 305e66129107937bed6d900668c8ed02d2aeceea during R71 preview work. The installed Sentinel manifest still exactly matches the original R70 SHA256 E61A66C89745783DABA726CF88CEA2DB8CE521B6604DD3B3ABFA4674BD87650A. R71 did not replace a runtime DLL, receipt or atlas. Its preserved initial baseline0.1.50 is historical evidence, not a claim that no other task released afterward.
