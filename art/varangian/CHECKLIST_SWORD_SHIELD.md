# Varangian, sword and round shield: animation checklist

One-handed sword, round shield held on the left arm. Required set and column meanings:
[ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md). Verdicts: [review/REVIEW_GATE.md](review/REVIEW_GATE.md)
and ISSUES.md R-03 to R-07. Updated 2026-10-08.

| # | Animation | In game now | Current-model 3D review | State | Next | Verified in game |
|---|---|---|---|---|---|---|
| 1 | Walk | B3 placeholder walk | [Complete carry loop](review_tools/sword_walk_carry_loop_r1/README.md): original Walk R2 body/legs/timing and original right hand/wrist/fingers, accepted weapon-only axial orientation, continuous proposed shield mount; complete native game/quarter/side clips. Source baked cloak retained; pommel/backing and shield/armor contacts unresolved. Coupled wrist-turn versions remain REJECTED2026-10-10 | Original motion liked2026-10-07: "Sword and axe walk look good"; weapon-only orientation approved2026-10-10: "Good, next what does the walk animation look like"; complete displayed motion/carry 3D-APPROVED2026-10-10: "That looks good next?" | Freeze liked motion/carry; pommel/shield/cloak fitting remains open; next sword action idle, axe loop separate | [ ] |
| 2 | Idle | B3 guard with breathing | Original E fist/shield fitting and R4 B/R5 gesture/rear cloak approvals retained. Horizontal R1 G and point-up R2 A REJECTED. [Guarded point-up R3 B](review_tools/sword_alert_arm_guard_r3/README.md): native shoulder swing/twist controls and elbow hinge, outward elbow, original fists/wrists/grip and complete other source motion retained; bounded right shoulder-wrap clearance.13 native limit/refusal tests,181 saved half-frame checks,270 native game/quarter/side frames across24 banks and16 phases self-inspected | Corrected alert PROPOSED author pending;8/9 other complete-action approvals retained | Author corrected elbow/point-up guard verdict; other loadouts separate | [ ] |
| 3 | Melee 1, overhead chop | B3 sword cut | R4: deeper overhead backswing, tip points behind; retains R3 elbow opening, extended accelerating delivery, aligned edge and fresh native cloak ([round](review_tools/sword_backswing_r4/README.md)); R3 preparation superseded after author correction | 3D-APPROVED 2026-10-07: "Great! Next?" | Freeze for the complete-unit sprite review | [ ] |
| 4 | Melee 2, horizontal cut | B3 sword lunge | R7: longer right passing step, forward weight transfer and distributed hip/shoulder drive on the R6 timing, original arm/grasp and fresh native cloak ([round](review_tools/sword_body_drive_r7/README.md)); R6 body motion rejected | 3D-APPROVED 2026-10-07: "Excellent! Next?" | Freeze for the complete-unit sprite review | [ ] |
| 5 | Celebrate | B3 cheer | R2: both sword and shield rise and shake with shoulder/elbow articulation and chest response ([round](review_tools/sword_celebrate_r2/README.md)); R1 single-arm salute superseded | 3D-APPROVED 2026-10-08: "Excellent, Next?" | Freeze for the complete-unit sprite review | [ ] |
| 6 | Death A (disease) | B3 backward fall | R5: brief native forward force pulse, guided settling, passive shield and fresh cloth ([round](review_tools/sword_disease_r5/README.md)); R4 revision requested | 3D-APPROVED 2026-10-08: "Ok, good!" | Freeze for the complete-unit sprite review | [ ] |
| 7 | Death C (melee) | B3 forward fall | [Continuous cloak R10](review_tools/sword_melee_cloak_join_r1/REVIEW.md): approved R5 fall plus blood, coupled native sewn cloth with settled initial join; complete three-view native clips | 3D-APPROVED 2026-10-09: "Ok, good, I see no issues." Earlier R1 split-cloak rejection retained in INCIDENT.md | Freeze exact R10 for complete-unit sprite review; game acceptance pending | [ ] |
| 8 | Death B (arrow) | B3 arrow death | [Arrow clearance R5](review_tools/sword_arrow_clearance_r3/REVIEW.md): approved R5 fall/release and R10 continuous cloak, original arrow refitted with15mm nock trim; complete native game/quarter/side clips | 3D-APPROVED 2026-10-09: "Great! What's next?" Exact scene/media pinned; historical failed candidates retained | Freeze exact R5 for complete-unit sprite review; game acceptance pending | [ ] |
| 9 | Ladder climb | none | [Fitted cloak / sheathed four-limb R25](review_tools/sword_climb_cloak_fit_r1/REVIEW.md): both hands/feet climb; sword in left-hip sheath, shield on back,30-degree lean, ascent and no ground shadow; complete three-view native clips and20 outfit/hilt views | 3D-APPROVED 2026-10-09: "Ok, good. What's next?"; fitted cloak, sheath and four-limb motion | Freeze selected R25 for the complete-unit sprite review; runtime route separate | [ ] |

Native coverage in game: 8 of 8 blocks (placeholder art), 0 of 1 ladder block. Current-model
motion approvals: 8 of 9; idle motion remains pending. Walk physical fitting and inherited cloak appearance remain open.

Appearance items that affect every animation here (not animations themselves): the gold trim and
brighter helmet are approved; the broad cape (R-05), helmet-mail shimmer (R-07) and shield fit
await verdicts.

Blocker for tester builds: the sword's licence is unverified (TRACKING.md item 2, ISSUES.md R-03).
