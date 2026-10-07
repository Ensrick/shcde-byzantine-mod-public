# Rear draw correction R127 — reopened, 2026-10-07

Author: “The previous attempt was better, you don't give.” The current medium
thrust needs a noticeably deeper rearward hand draw and a longer straight stab,
with natural shoulders, elbow, original grasp and complete recovery. R126's
falling-back posture is rejected. This is a 3D art review, not live game QA.

Protected checkpoint: R124 native and equipped captures, four R122 attack inputs.
R12530cm target was a spatial suggestion, not evidence of reachable anatomy.
R126 source commit `0e397070` retains failed fitting evidence. No installation,
runtime, game or deployment bytes were involved in this incident.

Acceptance matrix:

| Requirement | Evidence needed | State |
|---|---|---|
| Visible deeper draw and complete thrust/recovery | Measured actual hand path and multi-angle whole loop | Pending |
| Earlier seated posture; no falling-back lean | R124 matched-camera comparison, body/seat landmarks | Pending |
| Straight spear alignment | Evaluated shaft orientation/path across complete native action | Pending |
| Original fingers, grip, fixed limb lengths and native guards | Source hashes, mesh/pose inventory, reopened intermediate samples | Pending |
| Shield, bow case and cape preserved | Equipped 3D whole-loop review and attachment/contact checks | Pending |
| Author's visual verdict | New preview reviewed by author | Pending |

Self-audit hypothesis: R126 used world-X clavicle pitch and backward body lean
as a substitute for shoulder-girdle articulation. Its actual closest pose fails
visually. The original native arm range is a local rig envelope, not a clinical
reach certificate. R127 distinguishes chest-frame retraction, elevation and
clavicle axial turn while leaving existing native arm guards unchanged. The
cadaver study [Procedure to describe clavicular motion](https://pubmed.ncbi.nlm.nih.gov/28081995/)
measures separate retraction, elevation and posterior rotation during elevated
arm tasks. It supports distinguishing axes, not certifying these settings for
a mounted thrust. New fitting ranges remain explicitly local art candidates.

Audit path: protected source → connected body/girdle fit → original guarded arm
→ native action bake → fresh reopen/geometry/contact checks → production-material
multi-angle native frames → encoded complete loop. Do not promote endpoint
scores, a missing-contact selection or unchanged installation as completion.
Keep failed target/pose trials bounded and recorded. No sprite export or install
until the author reviews the complete action. Never weaken native guards or
stretch the limb to manufacture the target; continue fitting a usable complete
draw from the better previous action and report actual travel accurately.

## Reproduced findings and narrow corrections

1. **High — detached hip sockets in experimental compensation.** Fresh native
   R127 verification stopped on `thigh_l` at frame 2. The inherited R126 helper
   preserved full world thigh matrices while rotating the pelvis, introducing
   unwanted local joint translations. R127 derives the counterrotation, then
   restores original local translations and scales. Reopened half-frame checks
   now pass connected sockets/segment lengths, fixed seat origin, preserved leg
   orientation and a measured maximum 2.21 mm leg displacement. This is a
   reproduced implementation defect, not a claim about clinical joint safety.
2. **Medium — cased-bow audit receipt selection.** The R122 checker expects a
   directory of equipment receipts; the new mixed review directory also contains
   `build_receipt.json` with `candidate` and no equipment `id`. The first R127
   checker run stopped with `KeyError: id` before testing equipment. Its original
   log is preserved in ignored scratch. The scoped R127 adapter now supplies only
   the exact, hash-checked equipment receipt to the unchanged actual checker,
   asserts 76 tested poses and nonempty new-part/target selections, and refuses
   reported crossings. No failed contact is ignored or filtered from the result.
3. **Open — requested depth.** Actual extra rear draw is 9.55 cm, not the proposed
   30 cm marker. The earlier R124 stroke fails the action-specific 0.78 m
   visibility regression; R127's 0.796 m stroke passes, along with >0.075 m extra
   draw. This proves a change, not fulfillment of the original marker or quality.

Current evidence: `saved_motion_audit.json`, `build_receipt.json`,
`selected_fit.json`, final equipment/cape audits and `review_manifest.json`.
Reviewer: Sol, self-audit on 2026-10-07; no independent or author verdict is
implied. Runtime hooks, installation and live testing are outside this change.
