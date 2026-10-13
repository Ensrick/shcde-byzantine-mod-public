# CAT-WRIST-R111 — right hand and sleeve connection

Current status: **shown R111 native wrist/cuff fitting 3D-APPROVED**, 2026-10-13.
Other-action/loadout propagation and game acceptance remain **OPEN**.
The original failed R110 author review is preserved below.

Author: “The right hand/sleeve is not connected properly just like the issue we
had and fixed on the mameluke.” Failed shown source: R110 stronger rider rest,
commit 6499d8566b. The exact two native scenes, videos, checks and verified private
backup remain unchanged in `../rider_rest_r110`. This was native 3D review, not a
game installation or live gameplay result.

## Scope and preserved work

Restore a convincingly continuous original wrist inside both original cuff
layers. Preserve original hand/finger geometry, UVs, deform weights and every
joint pose; mace/shield mounts, stronger rest movement, horse/seat, appearance,
cape and plume remain unchanged. No invented sleeve tube, floating glove or
finger deformation. Keep the correction separate from R110.

The Mameluke reference is the author's approved native R101 fitting in
`../shcde-mameluke-design/art/mameluke/design_r101/CURRENT_REVIEW.json`, native
bf35b8ce4d1e64da83b0bdea26b005b9ee7dad2a6b91b84ca15f33305bfcb686.
Its process review identifies a masked original wrist and two misaligned cuff
layers. That result is a scoped reference, not proof that the same raw patch
fits the Cataphract. Check actual source geometry, topology/UVs, bindings and
mask entries before transferring any fitting.

## Why the previous checks missed it

R110 preserved all source meshes and limb poses and compared arm/torso overlap
counts with R109. Those checks protected the original defect too. Neither a
source-preservation pass nor no new intersections establishes that the visible
hand is actually connected to a fitted sleeve. This case needs a local native
wrist opening/visibility proof and close inspection across the rest action.

## Required evidence

| Requirement | Evidence |
| --- | --- |
| Identify actual right wrist, mask and both cuffs | Source inventory and native close views; nonempty weighted selection |
| Transfer only a source-compatible fitting | Original raw coordinates/topology/UV/bind/visibility checks; otherwise stop and fit the actual Cataphract |
| Continuous wrist with original fist | Original local wrist visibility and actual cuff fit; no hand-coordinate or finger-pose changes |
| Complete action remains coherent | Saved/reopened integer/half-phase native motion, mounts and local fitted-cuff checks |
| Protected appearance and secondary motion | Original shader/image/action/rig signatures and exact source caches |
| Reviewable result | Native front/side/quarter closeups, unobstructed arm proof and full-loop comparison |
| Acceptance | Author verdict remains pending; no game export/install inferred |

Root cause and source compatibility are initially unconfirmed. Record observed,
reproduced and proposed results separately in the case receipts. Preserve failed
trials before corrections. Only owned paths and exact delivery/approval/log rows
may be committed.

## Local compatibility and proof review

The full bilateral hand comparison refused transfer because the Mameluke has an unrelated left-only MAM_R19_ARM_L_Twist bind. The exact failed guard, report and logs remain. Both cuffs match in full raw geometry/topology/UV/deform weights/native rest bind; the original hand geometry/topology/UV match in full. The scoped guard additionally proves exact bindings on all 1,409 actual right wrist/hand vertices, including all 80 visibility entries. No donor weights, skeleton or left-hand data are transferred.

Quick native A proof reproduces the gaping source cuff and shows the restored original wrist inside the fitted existing cuffs. Its side camera was occluded by the shield: aim_camera takes a viewing direction, not an eye offset. Preserve A and rerender B from the actual right side; do not hide the shield to manufacture a production view.

## Author verdict 2026-10-13

The shown native wrist/cuff correction is **3D-APPROVED** (“Good, now let's continue with tracked process”), pinned in `author_approval.json`. The original failure remains above as history. This resolves the shown native fitting; broader propagation and in-game acceptance remain OPEN and are not inferred. No separate new rare-rest playback was shown in R111.
