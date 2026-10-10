# Quiet Idle And Cloth Snag R14

Author request: "Great, next let's see a standard idle animation, very slow head
turn, little body movement. Oh, one issue, with cloak, his cloak somehow snags
and gets caught on his hand or the sword or something".

Source appearance/rest: approved R11 scene, SHA256
6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1.
Preservation checkpoint for inspection: R13 commit71e91cded5, frozen scene
aa073fa92acb13486d0117bbb9c0235937bca545d3d2d032e6a553ed7841e99f.
The latest Great credits shown inspection motion, not the explicitly rejected
cloth catch or any full action bank/game acceptance.

Allowed: separate quiet idle head/neck and subtle torso breath; fresh guided
native cloth/contact setup for quiet idle and same-body-path inspection repair.
Protected: original geometry/UVs/materials, equipment sizing/mounts, native rig
limits, fingers, prior actions, R11 appearance and R13 inspection body path.
Always review with and without mantle/cloak. No live physics in delivered scene.

Status: PROPOSED for author review, X-ORDERS-03 OPEN. No export/runtime/install/game
changes. Final native scenes, evidence hashes and published files: manifest.json.

## Delivered Review

Eight-second standard quiet idle: head/neck slowly look about11 degrees each way,
with a small source-backed spine breath. Approved limb controls, fingers, feet
and equipment mounts stay at rest. Human donor: CC0 Quaternius UAL2
Idle_Shield_Loop; original source hash and prior inspection recorded by R12.
Only modest spine breath is blended; gaze is authored, not a copied donor pose.

Final quiet scene:
C:/Users/danjo/AppData/Local/Temp/hospitaller-quiet-idle-r14-20261009/quiet_cloth_b/inspection_frozen.blend
SHA2561a2ac8715e3498ebe965d05e1f24c1715ebe91cd234169180c1892fb261b97ad.
Visible frames121..361 at30fps; the full120-frame pre-roll is preserved.

Corrected same-action inspection scene:
C:/Users/danjo/AppData/Local/Temp/hospitaller-quiet-idle-r14-20261009/inspection_cloth_a/inspection_frozen.blend
SHA256fa080920760e3565fa2a988d6ec9135a111d28408798edff1a7a98c46bff0916.
Visible frames61..301 at30fps; complete R13 active curves compare exactly.

Downloads has matching cloak/mantle ON and OFF, complete six-angle15fps GIFs,
compact game/right GIFs, and paired five-phase PNGs. Prefixes:
Crusader_Quiet_Idle_R14 and Crusader_Inspection_Cloth_R14. Original R13 media
remains untouched. Frozen raw native cloth drives both final scenes; no live
cloth/collision modifiers remain enabled in playback.

## Checks And Limits

Both final actions:481 half-frame native joint/mount checks,25 equipped surface
phases,121 cloak/sword/glove/sheath regression phases all clear, two actual native
wrist rejection/rollback tests. Source geometry/materials/rig/actions and native
limits are preserved. Ten separate receipt validation/refusal tests pass; they
are not ten independent motion tests. Native raw keys and actual driver-clock
evaluation checked; rendered pixels, alpha, crop, helmet brightness, decoded GIF
pixels/timing and Downloads copy hashes checked. Full visual review recorded in
visual_review.md. Failure preservation and causal limits: FAILURE_REVIEW.md.

This clears the reported hand/weapon snag in the published phases, not all cloth
contacts. Body/cloth crossings and exact cloth-loop closure remain OPEN. Quiet
cloak endpoint max local delta0.500396; inspection0.415243. Guided cloth is not a
calibrated physical fabric. Other shields, full action bank, rights/export and
game acceptance remain OPEN. Current author appearance verdict is pending.

## Repeatable Check

From the repository root, use the configured Python runtime for:

```powershell
python art/hospitaller/quiet_idle_cloth_r14/test_record.py --root C:/Users/danjo/AppData/Local/Temp/hospitaller-quiet-idle-r14-20261009
```

Native catch/frozen/audit recipes run with Blender5.2 headlessly and
--python-exit-code1. Actual inputs, outputs, full phase coverage and their hashes
are in manifest.json and its linked receipts. Reproduce into fresh output
directories; do not overwrite candidates, caches or published previews.
