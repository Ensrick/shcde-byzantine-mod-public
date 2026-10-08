# Varangian: per-action approvals

One row per action or look. States: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED, ACCEPTED
(CONVENTIONS.md section 3). Started 2026-10-04 from the night tracker and the receipts. The Codex
rounds since 2026-09-28 (the one-handed rest R10 to R21, the cloak, the team-coloured sleeves, the
chainmail shimmer) are tracked in art/varangian/review/REVIEW_GATE.md and ISSUES.md R-04 to R-07;
their session owes the rows here.

| Item | State | Accepted or installed version | Evidence | Deferred |
|---|---|---|---|---|
| Three loadouts with the downloaded gear: Cyril43 axe, Taylor's Danish axe, the sword and shield; steel helmet, toned lamellar | INSTALLED 2026-09-27 (0.1.14, then the re-renders 6082a69, 3a1d5fc) | 3a1d5fc | art/NIGHT_2026-09-27.md item 1 | |
| nordwar's lamellar armour without its helmet, mayconcorreia67's helmet (aventail A), the raised Danish grips, arm-clear wind-ups | INSTALLED 2026-09-27 23:20 (art-only, three atlases) | 9830db3 | receipt dad9d2f | the Danish wrists bend 19 to 21 degrees in chop and cut phase 6 |
| Voice pack (Norse accent), re-recordings applied 2026-10-02 | INSTALLED 0.1.12 and later; re-recordings by Codex 2026-10-02 | ce0fd3e (masters), 90300cba, 4670ff19 | art/varangian/audio, art/voices/VARANGIAN.md (done, not to be edited) | Varangian_Recruit1 still to be recorded |
| Sword-and-shield loadout in tester builds | BLOCKED: the CGTrader sword's licence is unverified | | TRACKING.md item 2; art/EVALUATED_SOURCES.md | the author pastes the licence line or switches to Kirhl's CC BY sword |
| Random bare faces with blonde hair and beard | PROPOSED (tester repo issue #1) | | https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/1 | |

| Danish horizontal chop R21 | 3D-APPROVED motion | 9186157b | review/danish_horizontal_arm_drive_r21; "Good! Next" | Garment fit and runtime timing |
| Danish walk R3 | 3D-APPROVED motion | 3aa4a532 | review/danish_walk_upright_r3; "Good, next" | Garment fit and runtime cadence |
| Danish sprint R8 | 3D-APPROVED motion/carry | 37bfc92b | review/danish_sprint_carry_r8; "Ah, finally, good. Next animation!" | Garment fit and runtime cadence |
| Danish alert idle R1 | 3D-APPROVED motion | d804d1a9 | review/danish_alert_idle_r1; "Ok good, next!" | Garment fit and runtime transitions |

| Danish relaxed idle R3 | 3D-APPROVED motion/axe orientation | acd5f409 | review/danish_relaxed_axe_angle_r3; "Good, next!";70degree axial turn | Garment/runtime fitting |

| Danish victory cheer R1 | 3D-APPROVED motion | 0f5d2d9f | review/danish_cheer_r1; "Ok, good! next!" | Garment fit and runtime transitions |
| Deeper red cloak R1 | 3D-APPROVED color | f4a0a2b7 | review/danish_cloak_deep_red_r1; "Ok, good! next!" | Source fitting and runtime validation |
| Danish ragdoll + cloth death R2 (Bullet fall, back-strapped shield, axe drop, native Cloth cloak) | Motion re-assigned by the author 2026-10-05 to the arrow death: "better for the arrow death, if we put an arrow in him" | 646afdc4 (blend SHA-256 prefix) | review/danish_death_physics_r2 (README, manifest, three GIFs); copies in the author's Downloads | Measured sleeve/hard-kit/garment contacts and the closed-finger release crossing; runtime timing; supersedes the keyed R1 death (8973c140, never approved) |
| Danish arrow death R1 (R2 motion + chest arrow) | Rejected 2026-10-06: "That arrow death is terrible"; wanted: "When he gets the arrow, he should immediately ragdoll and the weapon should fall from his hands" | fcda90c9 | review/danish_arrow_death_r1 | Clipping verdicts (R2 list) |
| Danish forward melee death R1 (ragdoll + cloth, forward) | Superseded 2026-10-05: "He's a bit too stiff" | 5df4e278 | review/danish_forward_death_r1 | Shield stands over the body in the game view; contact review |
| Danish forward melee death R2 (looser joints, axe knocked loose) | Superseded 2026-10-05: "more like he had a heart attack" | 33fbe1aa | review/danish_forward_death_r2 | Shield lies over the body in the game view; contact review |
| Danish forward melee death R3 (struck first: UAL1 Hit_Chest onset, then ragdoll) | Rejected 2026-10-05: "That hit is something terrible, It looks like a jumpcut" | fa102123 | review/danish_forward_death_r3 | Shield over the body in the game view; contact review |
| Danish forward melee death R4 (eased strike, longer authored onset, ragdoll from frame 18) | 3D-APPROVED 2026-10-06: "Excellent!" | fd93c652 | review/danish_forward_death_r4 | Roll onto his side with a brief boot swing at 1.6-1.9 s; shield upright over the body; contact review |

In-game ACCEPTED verdicts: none recorded here yet.
| Danish melee death with blood R1 (approved R4 + blood pool and drops) | PROPOSED 2026-10-06; author review pending | 96f7030a | review/danish_melee_blood_r1 | Disease death = R4 without the blood (author) |
| Danish arrow death R2 (limp ragdoll on the hit, axe falls from his hands, chest arrow) | 3D-APPROVED 2026-10-06: "Excellent." | 65680f6e | review/danish_arrow_death_r2 | Blood for the arrow death not added; contact review |
| Greataxe stance correction R2 (straight legs, flat soles, upright trunk) | Superseded 2026-10-07 by R3 (author: "The left ankle looks like he's rolling it a bit") | 5df1240b | review/danish_stance_fix_r1 (stance_fix_r2.py, stance_r2_*.jpg) | Redo every greataxe movement on it once approved |
| Sword-and-shield walk R1 (shared one-handed body: UAL2 Walk_Carry_Loop on native guarded legs, approved rest arms and grip, arm carried 5 degrees wider and 12 degrees out, native Cloth cloak) | Superseded 2026-10-06 by R2 (author: "The feet/toes of the boots and knee placement is a little strange") | e8fe893c | review/onehand_walk_r1 | Runtime cadence and travel; the sword's licence (R-03) still blocks tester builds |
| One-handed axe walk R1 (same body motion, approved outward-blade axe) | Superseded 2026-10-06 by R2 (author: "The feet/toes of the boots and knee placement is a little strange") | 8c58c9ff | review/onehand_walk_r1 | Runtime cadence and travel |
| Danish ladder climb R1 (Vanguard R94 climb, greataxe slung across the back shield, cloak re-baked with native Cloth) | Superseded 2026-10-06 by R2 before author review (knees and toes) | 583034f4 | review/danish_ladder_climb_r1 | Hip-flexion and ulnar guards widened for this climb only; shoulder wrap rides up under the helmet mail; runtime ladder route, render and install |
| Sword-and-shield walk R2 (R1 with natural legs and boots: toes flat except at push-off, boots turned out 7 degrees each, knees over the toes, natural stance knee; front skirt panels follow the thighs) | Motion liked 2026-10-07: "Sword and axe walk look good"; CHANGE: "His shield is practically resting on his chest ... Give his left arm and his chest a little space"; shield-space preview R1 then "the shield is tilted too inward on the topside" | 300906a0 | review/onehand_walk_r2 | Runtime cadence and travel; the sword's licence (R-03) still blocks tester builds |
| One-handed axe walk R2 (same body motion, approved outward-blade axe) | Motion liked 2026-10-07: "Sword and axe walk look good"; same shield CHANGE as the sword walk | 1aa9433b | review/onehand_walk_r2 | Runtime cadence and travel |
| Danish ladder climb R2 (R1 with knees tracking the feet, toes flat except push-off, scoped hip-flexion/left-ulnar guard exception) | Superseded 2026-10-07 by author direction: "he's going to have to hold his axe, and close to it's head while climbing with the other three limbs" | 39b8a70c | review/danish_ladder_climb_r2 | Guard exception recorded in guard_changes.json; shoulder wrap rides up under the helmet mail; runtime ladder route, render and install |
| Greataxe stance correction R3 (R2 with the left ankle roll removed: soles flat, shins upright within 2 degrees, knees 5-8 degrees) | Feet ACCEPTED 2026-10-07: "The feet appear fixed!" (static stance; no movement redone on it yet) | bc1913b6 | review/danish_stance_fix_r1 (stance_fix_r3.py, stance_r3_vs_r2_legs.jpg) | Redo the greataxe movements on it, one at a time, as the author directs |
| One-handed walk shield space, still preview R1 (one walk frame; shield arm 10 degrees forward and 6 out, shield face about 4 cm farther from the chest; not saved) | CHANGE 2026-10-07: "the shield is tilted too inward on the topside" (read as this shield; top leans in toward the chest/head) | not saved | review/onehand_shield_space_r1 (shield_space_preview.py) | Tilt the shield top outward, keep the space; then apply to both walks |
| Danish ladder climb, axe in hand, still preview R1 (climb R2 body; right arm re-solved to the approved stance grip just under the axe head, haft hanging beside the right leg; left hand and both feet climb; not saved) | CHANGE 2026-10-07: "we'll need to change the climb animation a bit"; "He's holding his axe too far out to the side while combing [climbing], looks like good deltoid exercise, not practical" | not saved | review/danish_climb_axe_hand_r1 (climb_axe_hand_preview.py) | Axe hand in close to the body; then the full three-limb climb |

| Sword-and-shield overhead chop R4 (deep overhead backswing, opening elbow, extended accelerating delivery, aligned blade, fresh native cloak) | 3D-APPROVED 2026-10-07: "Great! Next?" | f4a9da28; blend SHA-256 707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045 | review_tools/sword_backswing_r4; complete side, quarter and game GIFs in review/sword_backswing_r4 | Complete-unit sprite export and runtime timing |

| Sword-and-shield horizontal cut R7 | 3D-APPROVED 2026-10-07: "Excellent! Next?" | d61722fe; blend SHA-256 `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520` | review_tools/sword_body_drive_r7; complete quarter, side and game MP4s | Complete-unit sprite export and runtime timing |

| Sword-and-shield celebration R2 | 3D-APPROVED 2026-10-08: "Excellent, Next?" | 67d84e95; blend SHA-256 `b6607a30f6e1029298858e12600e955cef676a7bf02cf83ff34796471479f29d` | review_tools/sword_celebrate_r2; complete quarter, side and game MP4s | Complete-unit sprite export and runtime timing |

| Sword-and-shield disease death R1 (forward fall, no blood) | REJECTED 2026-10-08: "Whatever is going on for the first two seconds before he drops to his knees is weird. Make it seem more natural ragdoll physics" | blend SHA-256 `c6bacde58e677233b082be1828bb835680e09d218a12be9f34f8d4a134f8e674` | review_tools/sword_disease_r1; exact native source and full media retained | R2: replace donor-blended opening with physical loss of support from current guard |

| Sword-and-shield disease death R2 (immediate physical collapse, no blood) | PROPOSED 2026-10-08; author verdict pending | blend SHA-256 `aa61553c2b0c4bd109b6ae26856844e552423350ef18b54c079c869b153f7fe8` | review_tools/sword_disease_r2; coupled body/sword Bullet, fresh native Cloth, complete quarter/side/game previews and saved gates | Source approval, complete-unit export and runtime timing |
