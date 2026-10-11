# Varangian sword/shield alert: point up R2 A

The author rejected the R1 G nearly horizontal guard and requested the sword point up. R2 changes only the right upper-arm rotation through the complete existing breathing loop. The original wrist/fingers, palm-relative sword mounting and every other source bone channel remain unchanged. **PROPOSED, corrected alert author review pending.** E fist/shield fitting, R4 B shield adjustment, R5 sword adjustment and rear cloak approvals remain scoped and intact; complete-action count stays8/9. No export or installation.

Source: `../../review/sword_alert_idle_r1/candidate_g.blend`, SHA256 `338c09b79a5854f8eae43adab93f735384ee614c7873808178f37e1129fcc4bd`. Rejected G native/media/checks and214 previous receipt files were verified unchanged before correction. [REJECTION_R1_G.json](REJECTION_R1_G.json) preserves the exact author verdict. This source protects appearance and unchanged motion; it is not evidence of a successful AI guard.

Selected candidate: `../../review/sword_alert_point_up_r2/candidate_a.blend`, SHA256 `fd026784b32d580df5692fdb8c1861ef7be3fe8fbd8ee62a2845f77285eac4ef`.90 unique frames at30fps,3-second cycle. The right shoulder rotates65deg about the measured blade-to-up axis, then20deg outward about the raised blade direction. This is a whole arm-chain orientation change, not a wrist/finger twist or a sword slipping in the grip. Original calibrated elbow plane and flex are retained, with the elbow below shoulder height. The visible sword tip now stays almost upright,77.082–80.079deg above horizontal in181 saved half-frame poses.

## Failure reproduction and correction

G's actual mesh principal long axis, signed from the hilt end near the hand toward the remote tip, measures13.685deg at frame0 and fails the new upward-direction diagnostic. `probe.py` reproduces this RED before any saved correction. The first16 bounded minimal shoulder-raise auditions reached point-up elevation but put the actual armored forearm through the chest; no trial was saved. [PREFLIGHT1.json](PREFLIGHT1.json) pins that helper, native measurements and exited logs.

`probe2.py` auditions36 coupled shoulder orientations/elbow choices with original wrists/fingers and grip fixed.20 static trials satisfy the upward direction, low elbow, original flex, shoulder-wrap and named prop/true-body surface gates. The chosen65deg/-20deg orientation uses **no elbow-flex channel change**. Scores are only static evidence; the saved complete checker independently tests all181 poses. [CONTRACT.md](CONTRACT.md) distinguishes the author's point-up requirement from provisional numeric style thresholds and anatomical limits.

The old check covered hand preservation, original elbow plane, planted feet and named contacts but did not establish a visually acceptable guard. Numeric passes never supplied an author verdict. The correction adds actual blade elevation and evaluated tip-over-hilt direction, plus per-frame source-channel preservation for every bone except upperarm_r. The original failed scene, videos and receipts remain unchanged; earlier failed A..F history remains in its original case.

## Actual checks and limits

[Native manifest](../../review/sword_alert_point_up_r2/manifest_a.json):181 reopened integer/half-frame poses, no failures. Maximum per-frame other-bone local-matrix error is3.87e-7. Original1018 left/993 right pure hand vertices, wrists/digits, source geometry/topology/UVs/weights/shape keys/modifiers/material slots, image payload and shader node topology/defaults/links, rig rest/hierarchy/modes, native leg controls and planted source soles remain protected. Sword-in-palm, shield-in-forearm,9 hardware parts and original mantle/clasps-in-chest transforms retain their source mounts.

Actual evaluated surface tests cover the armored bracers and forearms, pure fists, true chest/body/head, visible shoulder wrap/back mantle, weapon, shield board/paint and9 hardware parts. Same unchanged source-relative rejection applies. Original intentional grasp/pommel/cuff contacts remain. Arm-weighted sleeve triangles are still identified from unchanged skin weights and raw bracer/sleeve pair counts remain recorded; they are not mislabeled as a globally collision-free torso. The new posture has no sampled true-body forearm, new hardware/body, weapon/shield or shoulder-wrap/body crossings.

These are named triangle-surface tests at181 poses, not containment, penetration-depth, continuous collision or clinical universal range certification. Material-node/image preservation is within the existing serializer scope, not every shader property. Original cloak follows the chest kinematically with its relatively stiff inherited folds; no fresh cloth simulation.

The unchanged breathing foundation is from original human-authored Quaternius CC0 UAL1 Idle_Loop; previous sampled original multiview donor inspection and all provenance gaps are retained in [SOURCE_REFERENCE.json](SOURCE_REFERENCE.json). Neither original donor held the equipped sword/forearm shield. R2 is a local equipped posture correction, not a new direct retarget. Known direct dependencies are pinned in [DEPENDENCIES.json](DEPENDENCIES.json); the list does not prove every transitive import.

## Review files

All16 native Cycles matched baseline/equipped/diagnostic phases were opened: source front/side/quarter, new front/side/quarter/rear, full shoulder-to-hand unobstructed front/side and equipped inner shield arm, new quarter/rear at22,45,68. Full-body cameras were widened identically before/after to include the raised tip. Diagnostic arm closeups intentionally crop the upper blade tip while showing the arm chain. Shield paint/board and cloak are hidden only for those labeled diagnostic renders; hardware remains visible and no scene is saved. [PHASE_VISUAL_A.json](PHASE_VISUAL_A.json) pins the opened files.

Complete native game/quarter/side loops,90 frames each at420x480, are rendered and inspected as24 chronological native-size banks. [VISUAL_REVIEW_A.json](VISUAL_REVIEW_A.json) records actual inspection coverage and observations; a numerical result does not establish visual quality. Exact native frames are packaged into30fps H264 MP4s,180frames/6seconds each, two identical cycles, no duplicate GIF:

- [Game angle](../../review/sword_alert_point_up_r2/alert_game_a.mp4)
- [Quarter angle](../../review/sword_alert_point_up_r2/alert_quarter_a.mp4)
- [Side angle](../../review/sword_alert_point_up_r2/alert_side_a.mp4)
- [Matched front comparison](../../review/sword_alert_point_up_r2/before_after_front.jpg)

Final hashes, source preservation, process receipts and actual stage times: [REVIEW_RECEIPT.json](REVIEW_RECEIPT.json). Complete-frame bank review is self-review, not independent review or real-time playback. MP4 dimensions/frame count are reopened through native Blender MovieClip;30fps is set explicitly in VSE without an independent ffprobe. Author motion/angle acceptance remains pending.

All work is headless and scoped to this new folder. Distinct proof and saved-check processes read the immutable scene into separate outputs; the native render/package/encode runner is serial and never duplicates a stage. No game/desktop, sprites, runtime, installation or new author approval.
