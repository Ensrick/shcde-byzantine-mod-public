# Sentinel: per-action approvals

**Work stopped 2026-10-05:** [Claude handoff](HANDOFF_TO_CLAUDE_2026-10-05.md).
R50 axe swing remains an unfinished failed-fit trial; no new action approval.

**Current animation queue (2026-10-05):** [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md)
reconciles the required Archer states with the current author receipts. Seven
animation groups are approved in 3D: R48 walk, R45 sprint, R27 level shot with R29
recurve deformation, R31 up/down shots, R38 alert idle and R39 relaxed idle.
Author scope correction: next review is the **axe swing**. No axe stab or ladder
fall; two unit-specific deaths, melee and arrow. Fire death is shared. R49 hit is
withdrawn as out of scope: the Archer has no hit/flinch state. Earlier installed
versions below remain historical evidence and do not approve the current look.

One row per action or look. States: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED, ACCEPTED
(CONVENTIONS.md section 3). Started 2026-10-04 from the night tracker and the receipts; the owner
(OWNERS.md) keeps it current.

| Item | State | Accepted or installed version | Evidence | Deferred |
|---|---|---|---|---|
| Look 2: Faolan's helmet with the leather skirt, the hip quiver, the draw at the jaw, the celebrate arm clear of the head, Sol's grounded jog (S-03) | INSTALLED 2026-09-28 00:04 (art-only) | 85baebf | receipt f005ea9 | the helmet's skirt meets the body in the deaths' and the fall's lying frames and at the dig's deepest bend; the quiver strap crosses the right sleeve in the dig |
| Dig, ladder climb and ladder fall in look 2's stowed kit | INSTALLED 2026-09-28 00:24 (art-only) | 184b445 | receipt 47b484b | same contacts as above |
| Grounded jog (cadence matched) | INSTALLED 2026-09-27 20:56 by Sol, folded into look 2 | Sol's S-03 | runtime/preview receipts | |
| Voice lines | sheets reworded with loud cues 2026-09-29; deployed 2026-10-02 by Codex | 5f33ccb | art/voices/SENTINEL.md | |
| Shield (a different one from the Chi-Rho) | PROPOSED, the shield still to be chosen by the author | | DESIGN.md 061b01a | |

In-game ACCEPTED verdicts: none recorded here yet.

| Complete current-look walking loop | 3D-APPROVED 2026-10-04 | Sentinel_Walk_R48 / d4f37870 | review/walk_free_swing_r48/approval.json; author: "That's good enough, next" | sprites, timing/root calibration, installation and live acceptance |
| Axe chop (melee swing) | 3D-APPROVED 2026-10-05 | Sentinel_Axe_Chop_R51 / aec6eb56 | review/axe_chop_r51/approval.json; author: "axe chop is good, what's next?" | carrier block mapping, sprites, installation and live acceptance |
| Belt axe in bow mode (right front of the belt) | PROPOSED 2026-10-05 | review/belt_axe_r52 | author request "That axe also needs to hang from his belt right side front when the bow is out"; previews sent | sprint carry, native bake, sprites, installation |
| Horizontal axe swing (second melee attack) | 3D-APPROVED 2026-10-05 | Sentinel_Axe_Sweep_R53 / dd6ac13f | review/axe_sweep_r53/approval.json; author: "Excellent! I like it. That should cover melee then." | carrier block mapping, sprites, installation and live acceptance |
| Celebrate (bow and fist raised together) | 3D-APPROVED 2026-10-05 | celebrate R54 fit2 / 83ff7198 | review/celebrate_r54/approval.json; author: "Good! Next" | native scene save, sprites, installation |
| Ladder climb (up only) | 3D-APPROVED 2026-10-05 | ladder R55 / 657c6267 | review/ladder_r55/approval.json; author: "They only go up, and it looks good." | quiver-rim touch, native save, sprites, installation |
| Ladder climb, Hoplite three-limb method (replaces R55) | 3D-APPROVED 2026-10-05 | ladder R56 / ced0249c | review/ladder_hoplite_r56/approval.json; author: "Ok, that's good, next?" | native save, sprites, installation |
| Deaths: melee (axe and shield) and arrow (bow) | 3D-APPROVED 2026-10-06 | deaths R57 / e5095ba0 (arrow), 116184b7 (melee) | review/deaths_r57/approval.json; author: "Both deaths look good, with the exception of ... the axe", then "Good, C" | native save, sprites with the holdout floor, installation |
| Belt axe in bow mode (position C, head on the belt, skirt lean; walk arm swings wider) | 3D-APPROVED 2026-10-06 | belt axe R61 / 5ab48e67 | review/belt_axe_rest_r61/approval.json; author: "yes, that's good, next?" | walk arm bake, native saves, sprites, installation |
| Shield paint finishes R63: white flower/border and diamonds; both pale gold crosses | 3D-APPROVED 2026-10-07 | R63 / 4af7404b | review/shields_finish_r63/approval.json; author: "Excellent."; latest seven-pattern registry review/team_palette_r64/APPROVED_PATTERNS.json | sprite masks, spawn banks, staged export/install and game acceptance |
| Deeper team fields and charcoal black R65 | 3D-APPROVED 2026-10-07 | R65 v4 / aadbc03e | review/team_depth_r65/approval.json; author: "Excellent, wire up what animations you can now" | staged R66 export/wiring; visible stationary dig/fill placeholder; game acceptance |

| Approved selected actions, seven shield banks and R65 team fields R66 | INSTALLED 2026-10-07; author game acceptance pending | 0.1.47 / b69042fe | game_ready_r66/export_receipt.json and install_receipt.json; 154 groups, 15,064 slots, 401 offline checks, 780 unrelated compiled methods preserved | Final shared dig/fill; placeholder installed. Native timing, shot joins and ladder fit await author game test. This supersedes earlier sprite/install deferrals above. |

| R69 Varangian R4 overhead on Sentinel | Shown vertical playback APPROVED 2026-10-07 | R69 / 966b71a7 | review/axe_varangian_r69/approval.json; author: "Much better, next?" | R70 full paired export/installation for requested in-game review; live acceptance pending |

### 2026-10-07 - R71 horizontal preview pace correction pending

Author rejects the side attack pace and clarifies: "I'm talking about from the previews". Historical R53 path/look approval is preserved; its 2.2-second timing is superseded by the requested overhead-equivalent pace. Complete R71 accelerating 1.6-second horizontal preview is ready, with native overhead comparison and full recovery. Author preview approval pending; no new live rejection inferred and R70 installation receipt unchanged. See review/axe_acceleration_r71/preview_receipt.json and INCIDENT.md.

### 2026-10-07 - R71 horizontal preview approved

Author: "THat's good, let's see it in-game now." Approved complete accelerating horizontal comparison, 1.6 s / 64 phases, source 68159ae5. R72 export/install authorized; live acceptance remains pending. See review/axe_acceleration_r71/approval.json.


2026-10-08 R76 chained shots: author "Ok good, let's get it in-game" approves shown complete two-shot level/four-view current-look preview at commit 2eb16b7d655828a81a6a117dec8427b2aeeb2847 and authorizes export/install. See review/chained_shots_r76/approval.json for frozen media. This is source approval, not acceptance of a future installed runtime.
2026-10-10 R81 v3 equipped dig AUTHOR-APPROVED: “Looks good, let's get the corrected digging animation in-game.” The rear-left belt axe follows the protected R47/R79 body and equipment motion. Exact scene and words: review/dig_belt_axe_r81/approval.json. R82 art package0.1.66.1 installed; native fill reverses this corrected bank. Existing approvals credited; author in-game acceptance pending.

