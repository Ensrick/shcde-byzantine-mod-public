# R24: wrist and bow follow the lowered forearm

Author follow-up: accepted this relationship for continuation; requested further
elbow opening and a small additional inward bow tilt for rest. See
[R25](REST_LOWER_R25.md). This approval does not certify shooting or riding.

Author correction: R23 did not keep the wrist correctly attached/aligned to the
arm. It is okay for the wrist and bow to move with the forearm as the elbow opens.

Baseline: R23, commit `8272c3c`, with its hand position, 18-degree extra elbow
opening and absent reins. R23's actor-space hand orientation restore is rejected.
Rebuild from R22 and rotate the whole forearm/hand/digit chain around the same
elbow by 18 degrees. Do not restore the old actor-space hand matrix afterwards.
Keep the R22 hand-to-forearm relative transform, the source standing fist, and
the bow-to-hand socket. Shoulder, bicep, other bones, materials, equipment meshes,
horse and all other attachments are protected. No fingers, scales or arm lengths
are edited. Global bow inclination is allowed to change with the forearm.

The source scene remains the uniform-scale shared humanoid candidate; full source
hashes are recorded in the receipt. The Warrior outfit and horse are rebuilt by
the same private offline assembly recipe. No assembly `.blend` is saved.

Implemented checks now compare the **whole hand-to-forearm relative matrix** and
**bow-to-hand socket matrix**, rather than merely checking their joint positions
and segment lengths. Tail/head connection checks cannot detect an excessive
orientation compensation at a connected wrist; R23 passed those while producing
the wrong visible relationship. Preserve relative orientation when directing a
whole limb chain, unless the author specifically requests a separate wrist edit.

Coverage: 32 idle samples, rigid original fist, non-arm bones, segment lengths,
joint gaps, relative transforms, empty reins, sampled evaluated equipment/body
contacts; matched real Cycles front/side/three-quarter static review. These are
local measurements, not an anatomical-quality certificate. Human approval,
shooting/gaits and continuous-contact review remain pending. Source bow-mount
fitting is not certified. No sprite export, install, game or desktop launch.

Reproduce with `art/varangian/gear/run_blender.ps1`, the uniform-scale source
scene and `forearm_follow_r24.py`; label views with
`compose_forearm_follow_r24.py`. Outputs: `art/border_rider/review/forearm_follow_r24/`.

Completed local evidence: first sample has the same 112.1-degree elbow and
31.0 mm hand-below-elbow location as R23. Its metacarpal/forearm angle is restored
from R23's 46.9 to R22's 28.9 degrees. The wrist-relative matrix differs by only
1.2e-7 and bow socket by 6.0e-8 in that sample. All 32 samples pass relative
transform, fixed digit, source fist and joint-length checks. Sampled forearm/body,
string/hand and bow contacts outside the existing grip remain zero. Front, true
side and three-quarter images were inspected; the hand now follows the sleeve
direction without R23's added upward wrist bend. These static images await the
author's verdict; they do not establish correct shooting or riding motion.
