# R13 reference investigation

Read the new executable `art/reference_workflow/RUNBOOK.md`, combat reference
guide and current animation/modeling workflow before posing. Workbench doctor,
Lord routes and source inventory were checked. The route's old R43 appearance
entry is superseded here by the explicitly accepted R12 scene; motion authority
must not silently override current appearance authority.

## Sources actually inspected

| Source | Actual pixel review | Suitability for this request |
| --- | --- | --- |
| KayKit Knight `2H_Melee_Attack_Chop` | Complete multi-view 21-pose overview and raised phase front/quarter/right frames | Forward/diagonal stylized chop; does not show the requested high heavy-mace preparation. Not an exact donor. |
| Quaternius UAL2 `Sword_Heavy_Combo` | Whole-action 14-pose, five-view overview | One-handed turning/lunging combo; not a two-handed overhead donor. |
| UAL2 `Sword_Regular_B` | Whole-action multi-view overview | Raised arm near head is limited bend-plane context, not two-handed motion. |
| UAL2 `TreeChopping_Loop` | Whole-cycle multi-view overview | Raised right arm with free off-hand; limited context only. |

KayKit Knight is CC0, Kay Lousberg. Local source:
`art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb`, SHA256
`60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.
Evidence: `art/reference_workflow/renderer/output/kaykit_twohand_chop`.

Quaternius UAL2 is CC0, with existing `LICENSE_AnimationLibrary2.txt`.
Local source: `art/shared_humanoid/assets/UAL2_Standard.glb`, SHA256
`8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`.
Evidence: `art/reference_workflow/cases/lord_overhead_r13_reference` and
`art/reference_workflow/cases/lord_overhead_r13_alternates`. Full source clips
were sampled, not trimmed to a flattering instant. Receipts record their source
identity and renderer inputs; source files were not modified.

Cataloged filmed reference “Zerquetschen”, The Motion Actor:
https://www.youtube.com/watch?v=UzxPohsTU4Q
The hidden browser attempt timed out and no tab/footage became available.
**No pixels from that video were inspected; it supplies no motion evidence here.**

## What was and was not established

No exact usable full-body two-handed heavy-mace overhead donor was verified in
this pass. This candidate is a **limited reference-informed static target fit**,
using the author's explicit request to start with one position. It is not a
retargeted full action or a demonstrated general animation solution. Do not
infer that a clip matches from its name, or claim whole-body timing from a pose.

Source raised-arm geometry helped distinguish an idle-only elbow restriction
from an overhead control profile. Different source proportions and rig axes
do not establish clinical motion limits for the Lord. The private R13 profile
keeps calibrated positive hinges and small actual wrist bending, and requires
actual equipped and unobstructed review. Both fists and non-arm pose remain
unchanged. A complete strike still needs a suitable full-body source or filmed
reference, coordinated torso/legs, source timing, transition and recovery review.
