# R57: Mameluke eight-direction bow review

Author request: finish the bow set after the accepted R56 saddle/rear coverage
correction. R49 already showed the forward shot both stationary and riding.
This round adapts all eight existing Border Rider relative aims to the Mameluke;
it does not invent new joint motion or modify the donor clips.

Status: historical investigation, superseded by R58. The complete eight-aim
standing bank exposed rear-shot lance/bow and lance/string contacts, so this
original carry is rejected for export. Its riding bank was stopped. Keep these
receipts and images as failure evidence. No sprites, runtime changes or deployment.
Stationary and riding each use the complete four-second donor action
(3.6-second shot plus 0.4-second recovery), not a single drawn-bow pose.

## Protected inputs and permitted changes

- Current R42 Mameluke body, ruddy/gold armor and equipment remain unchanged.
- Horse follows the original native gait. Riding barding remains the selected
  R51j cache with the R52 tail trim. R53–R55 flattening experiments stay shelved.
- R56 remains a separate underlap, updated against the actual posed horse.
  Its live integer-stride samples must reproduce the approved R56 fit.
- Standing uses the source R42 horse-bound armor on native standing idle16.
  A gallop cloth cache is never replayed on a standing horse.
- Back shield and lance use the existing R50 spine-relative carry transforms.
  Hands/fingers, body meshes and bone lengths must not be warped to clear them.
- Source upper actions: R80 forward, R81 front-right, R82 right, R83 rear-right,
  R84 rear, R85 rear-left, R86 left, R87 front-left. Rear uses its separate
  accepted rear curve, not a second yaw applied to the forward curve.

## Evaluation

`scene.py` builds the live review assembly and adapts each accepted upper action
to the stationary or synchronized moving lower body. `probe.py` checks important
action phases and renders full-draw game/side views for every aim before a full
motion review. Donor anatomical checks include hidden Border Rider geometry and
are labeled as donor checks. Separate equipment-contact measurements use the
actual visible Mameluke shield and lance; those measurements alone cannot prove
that his current armor, elbows or hand sockets look correct.

One horse heading, eight relative body/aim directions per mode. The eight camera
facings needed for sprite export are a later stage. No shooting-high/low bank is
claimed. Slung pennon/tassel physics, the existing rear cloth cycle seam and
sprite/game timing remain open separate work.

`bank.py` evaluates the equipped scene at every third native frame plus phases
25, 55, 62, 70 and 119 and the endpoint: 46 equipped samples per action. Those
checks include bow flex/string guards and actual shield/lance against bow,
string and visible arrows. They do not constitute a continuous collision sweep
or a full Mameluke armor/arm containment audit. The donor elbow/torso check is
explicitly a Border Rider source check, not a Mameluke armor certification.

The 40 rendered frames and pose-cache samples per action cover the full four
seconds at 10 FPS. The playback sample rate is lower than the native 30 FPS
source action. Previews may show sampling that would not appear in a future
30 FPS export; no action is sped up. The forward standing action additionally
passed 121 native-rate checks before rendering throughput was optimized; that
historical receipt is retained separately and is not generalized to all aims.
`compose.py` creates eight-aim GIFs, individual GIFs and static proof sheets by
layout/compositing only. It does not edit the model or repaint rendered pixels.

`Mameluke_R57_Live_Review_Setup.blend` is the rigged scene at the initial pose;
it is not a library of baked timeline actions. `bow_motion_basis.npz` records
sampled rider/horse bases and bow/arrow transforms, with ordered bone names in
the JSON companion. The documented live callback also updates bow flex,
shield/lance carry, stirrups and armor; those dependencies must accompany any
later animation bake or export.

Run headlessly from the shared source repo with its `run_blender.ps1`, selecting
the shared uniform-scale source .blend and this round's absolute script path.
Outputs: `D:/CodexArt/shcde-mameluke-design/design_r57/`.
