# Lord rest-idle cloak R12

The author approved the third-attack R11 seam review: “That'll do, What's next?
Get started on it”. The immutable approval is in
`../seam_repair_r11/APPROVED_REVIEW.json`; its earlier proposed receipt remains
historical. This does not approve other actions or sprite export.

Next scoped item: the cloak during the already approved two-handed standing
idle, not a new rest stance. Preserve the original fists, mace mount, body
motion, outfit, materials and rigs. No body edits, game launch or installation.
Native source: local backup `cloaked_r9/Lord_Alert_Idle.blend`, SHA256
`2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7`.
The source action is `Varangian_Danish_Alert_Idle_R1`, frames0–90 at30fps.

`inspect_idle.py` inventories the source without saving it. `native_idle.py`
runs the frozen project native-cloth recipe on the unchanged source at60Hz,
with three warmup loops and zero wind/noise. This standing action needs quiet
settling; the requested headwind remains for movement and attacks only.
Original motion stays in intact original actions; the private clock copies
preserve its real duration. Raw native samples and editable setup are separate
from the display scene. Air damping3 is the current reference setting.

Before showing a complete candidate: inspect the raw cloth and its contacts,
check source/body/action preservation on reopening, keep the connecting
shoulder seam continuous (the R11 gap regression applies here too), and measure
the loop entry/recovery. Any derived closure must be labelled explicitly and
checked again against the actual displayed body. No post-render painting.
Review in the actual atlas Cycles lighting/material/team-tint path from several
angles, including a rear close-up. Numerical passes are not author approval.

Local outputs: separate `idle_cloak_r12` backup folder; native_v1 is the retained
native baseline, not the sewn display candidate. Do not change an executing
recipe. Use fresh output directories/log names for later probes. The earlier
approved diagonal scene and all previous body approvals remain untouched.

The standing and death cloak work, calm walk, greeting and inspection are still
open. Each needs its own complete review; this task does not certify them.

Instrumentation note: the first inline approval-record command failed on shell
quote parsing, before writing a receipt. The literal approval record avoids that
quoting path. Neither source scene was changed by that command failure.

## Candidate checks

The new rest cloth ran840 native steps with three warmup cycles. Max native
edge stretch1.1945, max step2.393mm, no large single-frame reversals. No headwind
is applied while standing; gravity settles the cape. The retained native archive
is untouched. A separately declared quintic position correction closes its
0.740mm endpoint gap during the final0.6s; the pin/body driver is unchanged.
This is a position loop, not exact global-velocity or C1 closure.

Reopened361 half-frame checks pass for the displayed2mm cape/body contact and
original asset/action/rig preservation. Clock-copy body/weapon error relative
to the original is1.377µm. Applying the connected seam changes body/weapon
geometry by0 relative to its parent. All65 reproduced rear aperture rays now
hit the sewn cloth. The65-triangle bridge is nondegenerate, consistently wound
and joined on shared edges; base and actual thick-bridge/body checks pass.

Complete Cycles review:181 actual frames per angle at60fps,16 samples/OIDN,
rear game elevation plus front three-quarter. All ten untouched tile pages and
rear close-ups were inspected as still sequences; no seam aperture, lifted
cape or visible endpoint position jump found. This is one agent's self-review,
not realtime playback or independent inspection. Encoded first/middle/final
transport frames pass pixel checks (mean RGB error1.09/1.00/1.31 out of255).
The immutable `PROPOSED_REVIEW.json` records the exact candidate and evidence.
Only the author's verdict can accept the new idle.
See [REPRODUCE.md](REPRODUCE.md) and [LOOP_REVIEW.md](LOOP_REVIEW.md). Original
source and approved R11 attack hashes are unchanged. No sprites or game files
were written. Death cloak and calm walk/greeting/inspection remain open.

Review files in Downloads: `Lord_Rest_R12_Cloak_Review.mp4` and
`Lord_Rest_R12_Connected_Shoulders.png`. Candidate in external
`idle_cloak_r12/sewn_v1/Lord_Rest_Idle_Seam_R12.blend`, SHA256
`04a66d6d487596d05015993d2e3436c017db86efe3b4dbb6ccdad78c86d44a10`.

Documentation-only instrumentation: a patch with an unrelated context line
failed verification before editing. The unchanged README was reread and the
small intended replacement was applied separately; no scene/recipe changed.
