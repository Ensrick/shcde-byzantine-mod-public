# Varangian, sword and round shield: animation checklist

One-handed sword, round shield held on the left arm. Required set and column meanings:
[ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md). Verdicts: [review/REVIEW_GATE.md](review/REVIEW_GATE.md)
and ISSUES.md R-03 to R-07. Updated 2026-10-08.

| # | Animation | In game now | Current-model 3D review | State | Next | Verified in game |
|---|---|---|---|---|---|---|
| 1 | Walk | B3 placeholder walk | Walk R2: shared one-handed body motion on the approved rest look with natural legs and boots, sword carried clear of the leg, native Cloth cloak ([review/onehand_walk_r2](review/onehand_walk_r2/README.md)); R1 superseded; [shield carry still R2](review_tools/shield_walk_tilt_review_r2/README.md), sword frame15, more chest space/top outward; [original hand/wrist restored](review_tools/sword_walk_hand_restore_r1/README.md), coupled wrist-turn versions REJECTED2026-10-10; earlier blade-only checkpoint retained; [weapon-only axial angle diagnostic](review_tools/sword_walk_weapon_only_r1/README.md), original hand/wrist fixed, pommel/backing clearance unresolved | Motion liked 2026-10-07: "Sword and axe walk look good"; shield too close to the chest, and on the space preview "tilted too inward on the topside" | Keep original hand/wrist fixed; angle verdict and pommel/backing fitting, shield verdict, then complete sword/axe loops | [ ] |
| 2 | Idle | B3 guard with breathing | Relaxed rest pose, round 3 (outward elbow, lower shield) | Pose 3D-APPROVED 2026-09-29; its motion clips' underhand sword grip was rejected (round 4), the overhand-grip candidate awaits your verdict; upright alert idle candidate also awaits your verdict | Verdicts on the overhand grip and the alert idle | [ ] |
| 3 | Melee 1, overhead chop | B3 sword cut | R4: deeper overhead backswing, tip points behind; retains R3 elbow opening, extended accelerating delivery, aligned edge and fresh native cloak ([round](review_tools/sword_backswing_r4/README.md)); R3 preparation superseded after author correction | 3D-APPROVED 2026-10-07: "Great! Next?" | Freeze for the complete-unit sprite review | [ ] |
| 4 | Melee 2, horizontal cut | B3 sword lunge | R7: longer right passing step, forward weight transfer and distributed hip/shoulder drive on the R6 timing, original arm/grasp and fresh native cloak ([round](review_tools/sword_body_drive_r7/README.md)); R6 body motion rejected | 3D-APPROVED 2026-10-07: "Excellent! Next?" | Freeze for the complete-unit sprite review | [ ] |
| 5 | Celebrate | B3 cheer | R2: both sword and shield rise and shake with shoulder/elbow articulation and chest response ([round](review_tools/sword_celebrate_r2/README.md)); R1 single-arm salute superseded | 3D-APPROVED 2026-10-08: "Excellent, Next?" | Freeze for the complete-unit sprite review | [ ] |
| 6 | Death A (disease) | B3 backward fall | R5: brief native forward force pulse, guided settling, passive shield and fresh cloth ([round](review_tools/sword_disease_r5/README.md)); R4 revision requested | 3D-APPROVED 2026-10-08: "Ok, good!" | Freeze for the complete-unit sprite review | [ ] |
| 7 | Death C (melee) | B3 forward fall | [Continuous cloak R10](review_tools/sword_melee_cloak_join_r1/REVIEW.md): approved R5 fall plus blood, coupled native sewn cloth with settled initial join; complete three-view native clips | 3D-APPROVED 2026-10-09: "Ok, good, I see no issues." Earlier R1 split-cloak rejection retained in INCIDENT.md | Freeze exact R10 for complete-unit sprite review; game acceptance pending | [ ] |
| 8 | Death B (arrow) | B3 arrow death | [Arrow clearance R5](review_tools/sword_arrow_clearance_r3/REVIEW.md): approved R5 fall/release and R10 continuous cloak, original arrow refitted with15mm nock trim; complete native game/quarter/side clips | 3D-APPROVED 2026-10-09: "Great! What's next?" Exact scene/media pinned; historical failed candidates retained | Freeze exact R5 for complete-unit sprite review; game acceptance pending | [ ] |
| 9 | Ladder climb | none | [Fitted cloak / sheathed four-limb R25](review_tools/sword_climb_cloak_fit_r1/REVIEW.md): both hands/feet climb; sword in left-hip sheath, shield on back,30-degree lean, ascent and no ground shadow; complete three-view native clips and20 outfit/hilt views | 3D-APPROVED 2026-10-09: "Ok, good. What's next?"; fitted cloak, sheath and four-limb motion | Freeze selected R25 for the complete-unit sprite review; runtime route separate | [ ] |

Native coverage in game: 8 of 8 blocks (placeholder art), 0 of 1 ladder block. Current-model
approvals: 7 of 9 complete; the idle's pose is approved, its motion is not.

Appearance items that affect every animation here (not animations themselves): the gold trim and
brighter helmet are approved; the broad cape (R-05), helmet-mail shimmer (R-07) and shield fit
await verdicts.

Blocker for tester builds: the sword's licence is unverified (TRACKING.md item 2, ISSUES.md R-03).
