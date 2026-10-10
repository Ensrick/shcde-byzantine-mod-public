# Vanguard: per-action approvals

One row per action or look. States: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED, ACCEPTED
(CONVENTIONS.md section 3). "INSTALLED" means in the author's game by receipt; "ACCEPTED" means the
author confirmed it in game and the ISSUES.md row records it. Started 2026-10-04 from the night
tracker (art/NIGHT_2026-09-27.md) and the receipts; the owner (OWNERS.md) keeps it current.

| Item | State | Accepted or installed version | Evidence | Deferred |
|---|---|---|---|---|
| Look 2: PolyNex war helmet (option B), lamellar to the belt, team-coloured padded coat at shoulders and skirt, browns, belt scabbard, at most 2 spares | INSTALLED 2026-09-27 20:48 (art-only, 0.1.23 DLL) | 3246ac1 (look 2 default), render from e4655ce | art/vanguard/look2_sheet.png; ISSUES.md V rows | the belt hilt sits inside the left forearm in the javelin kits (next full re-render) |
| Relaxed idles: loop B plus the spin, glance and swing clips (slots 2428 to 3195) | INSTALLED 2026-09-28 with the look 2 atlas; clips need ByzantineUnits 0.1.23 or later | ea1c0e6 and later | MP4 sent to the author 2026-09-27 | |
| Melee rework (stronger sword attacks), ladder climb and fall with the belt sword | INSTALLED 2026-09-28 00:15 (art-only) | c7dfe46 | receipt 16776ab | the building-attack hit on the full thrust needs 0.1.26 or later (in game since 0.1.27) |
| No moat digging | INSTALLED 0.1.27 2026-09-28, REVERSED 0.1.30 2026-09-29 (the author: "they will dig") | f8c4b98, then 2efc3bc | runtime/units/CHANGELOG.md | |
| Pitch scooping like the Demolisher | INSTALLED 0.1.31 2026-09-29 12:20 | 7d36830 | receipt f646d55 | author's in-game verdict pending |
| Voice lines (S1 to S3 recorded; the rest reworded 2026-09-29) | voices deployed 2026-10-02 by Codex | 5f33ccb, e640422 (sheets); runtime/units commits of 2026-10-02 | art/voices/VANGUARD.md | S3 needs a new take after its line changed; ATKW1 to ATKW4 were deleted by the author |
| Hold-fire command | PROPOSED (researched, not built) | | ISSUES.md V-05 | |
| Javelin count atlases (2, 1, 0 spares) and depot logic | PROPOSED | | ISSUES.md V-02 | |

In-game ACCEPTED verdicts: none recorded here yet. The author judged look 2 "looks good" from the
sheet (2026-09-27); nothing above has an in-game acceptance row in ISSUES.md.

## Current-model 3D review, 2026-10-04

These approvals concern displayed motion on the revised armor/helmet, not the legacy installed atlas.

| Action | State | Frozen review | Author evidence | Remaining |
|---|---|---|---|---|
| Sword/shield walk | 3D-APPROVED | animation_review/walk_r90/manifest.json, scene SHA256 2cac4251c9b721ff5b3c0b2d2e6630defc28c939473f43550f6fe5eead5c600d | "Good! Next!" | Native migration, export and in-game review |
| Sword/shield sprint | 3D-APPROVED | animation_review/sprint_guard_r92/approval.json, scene SHA256 83eed1e2e9a8df758afa9ddfd294ced5f55f33ff1c06c76c58e53947a2b69e17; review commit 88e75a6a | "That's good. Next animation" | Native migration, export and in-game review |
| Ladder climb, shield on back and sword sheathed | 3D-APPROVED | animation_review/ladder_arm_r94/approval.json, scene SHA256 45e29d189196e2fb5a9c8399610edbecef24d7e43e57094b263ee94473f48c9b; review commit a4b669c2 | "Excellent! What else do we need?" | Native migration, export and in-game review |
| Arrow death, current armor with guided ragdoll and equipment drops | 3D-APPROVED | animation_review/death_arrow_r95/approval.json, scene SHA256 ea1799dbfacd0f7396c207389652b8ac3c39f7694b07050e11e6c7405abab5e4; review commit d2a2fdad | "Arrow death is excellent! we need blood on the final frame." (2026-10-05) | Visible final-frame blood (R96), 3-javelin kit version (R97), native migration, export and in-game review |
| Arrow death final-frame blood (R96) | 3D-APPROVED (via R97) | animation_review/death_arrow_r96/manifest.json, scene SHA256 80b34def922c54a195fa1343ac6da4ecf05891ad3ac4fae577f61a104e6608ed | Accepted as carried by the approved R97 (2026-10-05) | Author review, native migration, export and in-game review |
| Arrow death, 3-javelin kit: javelin in hand, spares in the shield hand (R97) | 3D-APPROVED | animation_review/death_arrow_r97/approval.json, scene SHA256 dd284623b63c8e781361028fec2d749e74038234f2aceb0913de34e74520c170; review commit 597d2268 | "That looks great, next" (2026-10-05) | Author review; 2- and 1-javelin kits if wanted; native migration, export and in-game review |
| Melee/forward death, corrected sword kit (R98); fills both non-arrow blocks | 3D-APPROVED | animation_review/death_melee_r98/approval.json, scene SHA256 2281cc9f383510c8b325b4d196d4093f0d377e0a0cd971abed1c9eaadd2ad53e; corrected build 2d05722d | "Good! next?" (2026-10-07), after three current views including toe/ankle fixes; earlier verdict retained in receipt | Javelin kit; native migration, export and in-game review |
| Melee/forward death, 3-javelin kit (R99) | 3D-APPROVED | animation_review/death_melee_r99/approval.json, scene SHA256 0a475ee59df766c699075fee0702728c9cfde0ff03963d8ab6c64a88c23bca10 | "That's good. Next?" (2026-10-07), after three current views | Disease variant; native migration, export and in-game review |
| Disease death, blood-free sword/shield kit (R100) | 3D-APPROVED | animation_review/death_disease_r100/approval_sword.json, scene SHA256 3ea9f43f57b34018f0b97debcd0daf7cd61e3b8a30a0d9fe2b82fe2c1b316836 | "Ok, continue" (2026-10-07), after all three views | Javelin disease copy; native migration, export and in-game review |

| Equipped javelin walk, current model (R101) | 3D-APPROVED | animation_review/javelin_walk_r101/manifest.json, scene SHA256 58998123ae5b99725ad11b315c16fe0b6e4ed89a40c0f563ef66dd73d9461b80 | Author 2026-10-07: "Good, next?" after three displayed complete views; approval.json records exact scene | 161 sampled checks passed; reduced-count copies prepared but not separately reviewed; native migration/export and game QA |

| Disease death, blood-free three-javelin kit (R100) | PROPOSED | animation_review/death_disease_r100/manifest_javelin3.json, scene SHA256 84f43e37088394194bf113e10e4ba8e873324368d11e34fe91b6cb336f7bd05e | Author requested the follow-up; no separate verdict yet | Approved R99 motion/equipment preserved, blood hidden; three-angle preview ready; author review, native migration/export and game QA |

| Equipped javelin sprint, current model (R102) | 3D-APPROVED | animation_review/javelin_sprint_r102/manifest.json, scene SHA256 cb3b1cf7d6e2cfd0ec6460ff43fcea7769dc99b8afa2e77c2b9bfd4dcaca9f2b | Author 2026-10-07: "Excellent! Next?" after three displayed complete views; approval.json records exact scene | 81 sampled checks passed; reduced-count copies not separately reviewed; native migration/export and game QA |

| Equipped relaxed javelin idle, current model (R103) | REJECTED | animation_review/javelin_idle_r103/rejection.json, scene SHA256 0a1ee9c78dca40b1f5be08bf005f308d8ee3e3721da67ae057e3e7b846175860 | Author: "That's not what I recall the javelin grip looking like. Something got messed up with the shield arm" | Preserve as diagnostic history; R104 restores the approved arm/grip assembly. Sampled clearance did not establish the correct grip; no export/install |

| Corrected equipped relaxed javelin idle (R104) | REJECTED | animation_review/javelin_grip_r104/rejection.json, scene SHA256 1fa08cc886aaac6be6c96f7f87b0d767b364479846c768991510945ae45a40d0 | Author: "Still seems like the point at which he holds the javelns has changed, one isn't even in his hand. Was it always messed up?" | R85 source shares misplaced shaft geometry; preserved object origins did not certify palm grasp. R105 corrects rigid spare translations; no export/install |

| Actual spare shaft placement in original cupped hand (R105) | 3D-APPROVED | animation_review/javelin_palm_r105/approval.json, scene SHA256 445483a3917b9eabe138b2f4b478856f5d9244625dab9785c9f9219bb228046e; review commit 37885bc8 | Author: "Ok, good, fixed it then. Next?" (2026-10-07) | Approved corrected grip/equipped relaxed idle; original body/fingers/arm/wrist/shield retained. Walk/sprint and reduced-count follow-ups still require complete rechecks; no export/install |

| Corrected spare grip on equipped walk/sprint (R106) | 3D-APPROVED | animation_review/javelin_carry_r106/approval_walk.json and approval_sprint.json | Author approved corrected walk: "Good next?"; corrected sprint: "Good! Next?" (2026-10-07) | Source gait/body/fingers and corrected spare translations retained. Reduced-count coverage, native migration/export and game QA remain open. |

| Raised javelin pose (R107), retained for ranged combat | RETAINED RANGED STANCE; NOT ALERT IDLE | animation_review/javelin_alert_r107/role_verdict.json, scene SHA256 eff39f64891482d78fe9db89d6aaf801afa1c6775fe3298f31c6992a01a27d43; review commit af5f1b28 | Author: "He doesn't need to have his javelin raised that much, but that's a good combat stance for ranged attacks. The alert stance is idle, but paying attention" | Accepts raised pose for ranged combat; does not approve alert idle, full ranged action, transitions or native routing. Preserve exact scene; R108 lowers the attentive hold; no export/install |

| Lower attentive javelin idle (R108) | 3D-APPROVED | animation_review/javelin_attentive_r108/approval.json, scene SHA256 7021fcdb70b58d880fc1a9786cd9dda29f774b7c75f6aa7ca753b87c7fa37fa2; review commit 57c268cb | Author: "Good! What's next" (2026-10-07) | Original slow idle/current appearance and corrected left grip retained; R107 remains ranged combat stance only. Native migration/export and game QA remain |

| Corrected spare grip through full javelin throw (R109) | REJECTED full motion 2026-10-07 | animation_review/javelin_throw_grip_r109/manifest.json, scene SHA256 e95efa41f2b37d5902f603f4ba4f1163dcef0c01a977aa1cdf6138839e7d3aba | Prior R85 throw and R105 grip approved separately; full throw rejected: inward elbow, slow lowering and narrow support stance; original spare-fit evidence retained | 1921 saved pose samples, 481 scoped contact samples, 300 material phases/five views and 16 matched grip images inspected. Original body/fingers/shield/right throw/release exact; no export/install |

| Wider braced javelin throw (R110) | REJECTED full motion 2026-10-07 | animation_review/javelin_throw_revision_r110/rejection.json | Author: "Exact same issue with the arm" | Lateral elbow gain and hinge/grip checks did not catch the visible inward arm orientation. Preserve frozen evidence; R111 reopens actual arm-plane and palm-path fitting. No export/install |

| Revised arm-plane javelin throw (R111) | 3D-APPROVED | animation_review/javelin_arm_plane_r111/approval.json; exact scene/hash and review commit 434436a9 | Author: "Excellent! What's next?" (2026-10-07), after complete front-quarter and throwing-side clips | Reduced-count coverage, native migration/release mapping, export and game QA remain open. Original rejection history and numerical/media receipts preserved. |

| Corrected-grip equipped walk (R106) | 3D-APPROVED | animation_review/javelin_carry_r106/approval_walk.json; scene SHA256 d22348dfe2627d5212cdac20e624e017c48d4bbbad4b64c9f56e5c593945cff3 | Author: "Good next?" (2026-10-07), after displayed front-quarter complete walk | Corrected sprint remains separately reviewable; reduced-count kits/native migration/export and game QA remain open. |

| Corrected-grip equipped sprint (R106) | 3D-APPROVED | animation_review/javelin_carry_r106/approval_sprint.json; scene SHA256 203a4b12a77af7530d85fb755c2d10695ffc48d2f72675fecf110c01327c2540 | Author: "Good! Next?" (2026-10-07), after displayed complete front-quarter and side sprint | Reduced-count kits/native migration/export and game QA remain open. |

| Two-javelin throw derivative (R112) | 3D-APPROVED | animation_review/javelin_count2_r112/approval.json; exact saved scene/hash, review commit 4c0937c1 | Author: "Ok good, next" (2026-10-07), after complete two-view clips | Source R111 motion unchanged; spare C hidden. Native count/release mapping, export and game QA remain open. |

| Last-javelin throw derivative (R113) | 3D-APPROVED | animation_review/javelin_count1_r113/approval.json; exact saved scene/hash, review commit 146c8c6e | Author: "Good! Next?" (2026-10-07), after complete two-view clips | Source R111 motion unchanged; both spare B and C hidden. Native count/release mapping, export and game QA remain open. |

| Reduced-count relaxed idles (R114) | 3D-APPROVED | animation_review/javelin_idle_counts_r114/approval.json; exact scene hashes, review commit 1d663701 | Author: "Good next?" (2026-10-07), after both complete matched-count views | R105 body/arm/grips/appearance preserved; only surplus-spare visibility differs. Native export and game QA remain open. |

| Reduced-count attentive idles (R115) | 3D-APPROVED | animation_review/javelin_attentive_counts_r115/approval.json; exact scene hashes, review commit b3be439f | Author: "Ok next" (2026-10-07), after both complete matched-count views | R108 body/arm/grips/appearance preserved; only surplus-spare visibility differs. Native export and game QA remain open. |

| Reduced-count walk (R116) | 3D-APPROVED | animation_review/javelin_walk_counts_r116/approval.json; exact scene hashes, review commit 479a305d | Author: "Good, next?" (2026-10-07), after both complete matched-count views | R106 body/arm/grips/appearance preserved; only surplus-spare visibility differs. Native export and game QA remain open. |

| Reduced-count sprint (R117) | 3D-APPROVED | animation_review/victory_r118/sprint_approval.json | Author says shown counts look fine and waives further count-only previews,2026-10-07 | Saved R117 hashes bound to verdict. Native export and game QA open. |

| Victory (R118) | PROPOSED - rejected shield | animation_review/victory_shield_r119/r118_verdict.json | Author: "No good, his shield is upside down, the right arm is fine" (2026-10-08) | Right arm/sword motion separately 3D-approved. Failed scene/media frozen; whole action rejected. |

| Victory shield correction (R119) | 3D-APPROVED | animation_review/victory_facings_r120/r119_approval.json; exact scene hash, review commit0bb8bc0a | Author: "Ok, good, next?" (2026-10-08) | Corrected full celebration on sword/shield kit approved. Native migration, idle transition, eight-facing export and game Cheer routing/QA remain open. |

| Celebration native-camera facing check (R120) | RENDERED | animation_review/sword_attentive_r121/r120_approval.json; review commit 81995c0b | Author: "Good, next?" (2026-10-08) | Complete offline eight-facing sprite-size preview approved; exact R119 motion retained. Native migration, masks/atlas, idle transition and game Cheer routing/QA remain open. |

| Attentive sword/shield idle (R121) | 3D-APPROVED | animation_review/sword_attentive_r121/approval.json; scene SHA256 97dc8e88dfc331579bfc055e2a94ce2164922ad3a3e3a9ac6cdc8cd1b45afc5f; review commit 6fb082fd | Author: "This one is approved" (2026-10-08) | Complete quiet no-javelin sword/shield idle. Original fists/assets preserved; native mapping/export and game QA remain open. |
| R136 receiving complete dig/back-shield | 3D-APPROVED2026-10-10 | dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json; exact scene763f1bcf8e | Author: "Excellent. I think that covers everything now. Shall we get it in-game?" | Native export/install/fill/timing and live acceptance pending; approved motion/materials retained. |
| R136 original Cataphract triangular white-chevron shield | STATIC3D-APPROVED2026-10-10 | dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json; exact scene4263d786d9 | Same author verdict after shown static multiview shape | Additional shape; full-action paint/mask/export/runtime/live checks remain separate. |
