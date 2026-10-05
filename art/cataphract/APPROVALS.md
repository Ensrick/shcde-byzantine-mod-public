# Cataphract: per-action approvals

One row per action or look. States: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED, ACCEPTED
(CONVENTIONS.md section 3). Started 2026-10-04 from the night tracker and the receipts; the owner
(OWNERS.md) keeps it current. Appearance approvals below do not approve unreviewed
actions, variant combinations or deployment.

| Item | State | Accepted or installed version | Evidence | Deferred |
|---|---|---|---|---|
| Kenchoo horse rebuild: legs outside the barding, the team cloak, the sheffrator teardrop shield, gold helmets on the gold variants, 4 steel and 4 gold coats | INSTALLED 2026-09-28 02:07 (full install 0.1.27) | 642cbf3 | receipt 5f0c3f1; scratchpad sheet v_live_a.png | the Kenchoo horse is CC BY-NC-SA and stays out of tester builds until the author clears it (TRACKING.md item 3) |
| Face-mask helmet with team plume, barding physics, triangular team pennon, ornate mace | INSTALLED 2026-09-27 (0.1.15 and later) | c816765 and earlier | art/NIGHT_2026-09-27.md item 2 | |
| Voice lines | deployed 2026-10-02 by Codex | runtime/units commits b18c737d, 2884ef72 | art/voices/CATAPHRACT.md | |
| Shield motifs (white floral and diamond), almond kite shape, smoothed kite shoulder | PROPOSED by Codex, 2026-10-03 | f6c5c27c, e7d7d8a8, 65b5f503, c70d57a1 | commit messages | rows to be completed by the session that built them |
| Resting shield hand/forearm and deeper team colors | 3D-APPROVED, through 2026-10-04 | R35/R36 | CURRENT_RIDER_REVIEW.json; review/shield_carry_r35 and deeper_team_r36 | static fitting/color only; action clearance and new atlases pending |
| Nine selected teardrop patterns and seven Sentinel small-round patterns | 3D-APPROVED 2026-10-04 | R37–R40 | shields/current_review_catalog.json; review/current_round_r40 | no blank or scalloped-star teardrop; no actual Hoplite shield shape; current action fitting/integration pending |
| Six shown horse coat appearances, including deeper shared Black | 3D-APPROVED 2026-10-04 | R41 five other coats; Black R43 commit 617caa37, approval 8987476c | review/horse_coats_r41; art/horse/kenchoo_coats/darker_black_r43 | applies to both mounted units' shown Black; sprite rebuild and runtime coat pool pending |
| Resting idle on corrected equipment, mace/small-round shield | 3D-APPROVED R48 shown clip, 2026-10-04; R46 gentle turn retained | R48 commit 6811a58; review/lift_lower_shake_r48/author_approval.json | author: “Ok, good. Next animation”; head lifts, lowers through side-to-side burst and returns to rest; slower rider/original horse body clocks; offline rare selector unchanged (1/8, minimum four gentle idles between) | fresh cloth validation, lance/other shields, sprite/carrier and actual runtime selector integration pending; approval covers the shown assembly |
| Walking on corrected equipment, mace/small-round Black assembly | PROPOSED R50, 2026-10-04 | review/heavy_walk_r50; R49 native gait retained | actual heavy barding/cloak/plume Cloth; constant low headwind, no noise; denser sewn crown fitted to moving horse; raw and explicit loop closure kept separate; 33 samples have zero rendered barding/leg intersections, 128 render pose checks; actual animated scene reopened and tested; approved effective lamellar materials/UVs retained | author gait/weight/wind/color verdict, other equipment/actions, sprite/carrier export and deployment pending |
| Deeper team tint on the walking assembly | PROPOSED R50, 2026-10-04 | review/heavy_walk_r50/colors.py | 3D team shader branches only; same-pose before/after, current red/blue and small-size proofs; cloth/paint grain and white shield ink retained | author color verdict and actual sprite team-pass calibration/in-game review pending |
| Quieter walking cloak and stronger/slower plume response | PROPOSED R51, 2026-10-04 | review/quiet_cloak_r51 | author found R50 better but cloak too wiggly and plume response hard to see; explicit stable-bake cloak damping, new native plume physics, exact protected barding, complete four-camera walk and tighter plume loop; saved assembly reopened | author secondary-motion verdict, other equipment/actions and sprite/runtime integration pending |

In-game ACCEPTED verdicts: none recorded here yet. The author asked to check the legs outside the
barding, the gold helmets, the cloak and the shield (2026-09-28).
