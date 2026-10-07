# R110: full javelin throw reopened

Author, 2026-10-07:

> The javelin throw his arm has the elbow twisted too far inward and he weirdly has his hand come down excessively slow when he releases it. We should fix that

> Have him also take wider stance in the legs to support himself when he steps back. His legs/feet are too close together

This is rejected **3D motion review**, not a failed game installation. R109
(commit 9049ff89, SHA256 e95efa41f2b37d5902f603f4ba4f1163dcef0c01a977aa1cdf6138839e7d3aba)
is frozen and remains reproducible. No deployment or game log was produced by
this round. Earlier R105 spare-grip and R108 attentive-idle approvals remain.
Older R84/R85 approval is historical; it does not override this correction.

## Requirements and evidence

| Requirement | Baseline | Candidate gate | Remaining acceptance |
|---|---|---|---|
| Elbow further outward while loaded | Whole-chain observations in baseline.json; visibly inward per author | Calibrated hinge solve at unchanged palm point/shaft aim; outward gain, restrained source-relative axial change, wrist check | Author multi-angle verdict |
| Quicker lowering after release | R84 timing stretches frames 58–98 over 1 second | Coupled body/prop mapping reduces interval to 0.45 second, continuous time-map derivative | Author cadence verdict |
| Wider braced backstep | Actual world ankle spacing approximately 0.212m | Rear foot gains 0.14m lateral travel during lifted backstep, held through throw; full fixed-length leg chain | Author stance verdict |
| Preserve original hands and equipment | R109 corrected actual wooden shafts, protected left guard | Original mesh/UV/weights/material slots, finger bases, left guard, equipment/socket transforms and shaft seating compared at mapped times | Visual contact review |
| Complete action and recovery | 121 frames at 40fps | Complete candidate ends at 101 at 40fps; fixed-camera material review, no missing recovery | Author review before export |

## Why prior checks missed it

R109 was scoped to spare translations and verified exact body preservation.
Its preservation gate necessarily retained the previously approved slow
lowering and narrow global lateral stance. Zero calibrated elbow-hinge error
does not establish a pleasing outward elbow position. The previous visual
self-review did not catch those complete-action shortcomings. Contact and
preservation tests must be supplemented by explicit phase timing, world-space
support geometry and source-relative arm orientation comparisons.

## Production path and findings

The current action plays on the separate 66-bone display FK rig; the original
native rig is retained. R85 body motion descends from Quaternius UAL2
`OverhandThrow` (CC0), with full-body equipment adaptation. R109 changes only
the separately animated left spare shafts. A palm socket and Copy Transforms
constraint hold the right projectile until frame 58; independent preview flight
then hides at frame 62. Any arm correction must rebase that flight, and any
timing correction must resample all independent equipped-object actions.

- Reproduced: one-second lowering is encoded in R84's timing map (high confidence).
- Reproduced: ankle lateral spacing stays near 0.212m throughout the backstep
  despite torso-relative distances appearing wider (high confidence).
- Observed: author finds inward elbow unacceptable; the existing hinge metric
  cannot determine this artistic requirement (high confidence in report).
- Unknown: native export/event mapping and in-game appearance. This candidate
  is neither exported nor installed.

## Bounded correction and rollback

Use a separate R110 blend, original full source action and equipment. Solve the
right arm as a complete fixed-length chain with calibrated hinge and restrained
axial rotation. Keep the actual grasp/shaft trajectory, not a guessed hand
origin. Widen the right foot's lifted backstep while the left foot stays planted.
Compress only post-release timing with continuous first derivative; carry the
same map through independent spare actions. Do not edit fingers, stretch limbs,
move the shield, replace the outfit or overwrite an approved source.

Fresh saved-file regression and full Cycles material review are required. Numeric
proxies are not universal anatomy, continuous collision proof or author approval.
R109 remains the rollback source; no game rollback is needed because no game
files are touched. This is a self-audit by Sol, not independent certification.

## Internal saved-regression failures

Coarse quarter-frame sampling first failed protected channels (0.00416 maximum
local-matrix error). Dense sampling with source corners still failed at 0.000926.
The direct-channel probe found Blender's nearby-key merge retained frame 56.4923
with the value evaluated at 56.5. Avoid adding samples near source corners and
re-evaluate every surviving key at its actual coordinate after `update`; assert
those values before saving. Both failed receipts remain beside the corrected
check. No failed candidate was exported/installed or approved.
