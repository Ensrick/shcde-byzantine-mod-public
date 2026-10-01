# Border Rider R15: opposite bow-facing proof

Author rejected R14: "That's what I tried to avoid, it's turned the wrong way".
R14's +65-degree roll and its direction interpretation are rejected. Its zero
intersection counts did not establish the intended facing. Its torso-directed
proxy must not be used as the artistic target or described as the inner forearm.

Replay the unchanged R13 body/kit, undo R14's bow-only adjustment, and compare
two opposite turns: -30 degrees (gentle) and -60 degrees (further), each measured
from R13, not accumulated on R14. These are candidate settings rather than
approved angles. This round shows front, true side and front-left close-ups of
the rejected position and both alternatives before any more loop rendering.

Protect every original hand/arm/finger pose, grip centre, handle long axis,
all geometry and materials. Use R14's adjustment mechanic only, with explicit
opposite signed angles; dependent string/rein orientation follows. No IK,
deformation, saved private scene, sprite export, installation or desktop use.
Sample all 32 existing idle poses for each candidate against actual meshes;
report results and expected grip contacts separately. This is not continuous
collision clearance or approval of the unchanged body animation.

Implemented process correction: user rejection overrides a convenient numerical
target. Verify **direction** in a close static comparison before rendering any
full loop; a contact pass cannot select the intended facing. The R14 notes and
README are marked rejected, preserving their code/outputs as failure evidence.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/bow_reverse_r15.py -Tag border_bow_reverse_r15
```

Outputs: `art/border_rider/review/bow_reverse_r15/`. Direction review pending.

## Static result

Both candidates checked across 32 poses: zero bow/string triangle pairs with
the outfit, horse, tack, quiver or spear; zero string/hand pairs and zero
bow/hand pairs outside the 60 mm grip region. Expected wood/hand pairs within
that region reach 157 for A and 151 for B. Protected mesh/material hashes and
input hashes match. All nine static proofs and the three-angle A/B sheet were
rendered and inspected; no new playback was rendered. The inherited
`string_to_inner_proxy_mm` field is only R14's legacy proxy distance, not a
validated inner-forearm measure, and is not used to choose either candidate.
The user now has a visible opposite-direction comparison for the next correction.

**Author verdict:** no visible difference sufficient to judge; continue turning
until the string is near the inner forearm. R15 is not accepted. R16 resolves
that surface from actual palm landmarks and shows a much larger bow-only turn
in closer perpendicular views. See [BOW_PALM_R16.md](BOW_PALM_R16.md).
