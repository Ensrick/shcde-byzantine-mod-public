# Icon Bearer: per-action approvals

Current checklist: [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md).

One row per action or look. States: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED, ACCEPTED
(CONVENTIONS.md section 3). Started 2026-10-04 from the night tracker and the receipts; the owner
(OWNERS.md) keeps it current.

| Item | State | Accepted or installed version | Evidence | Deferred |
|---|---|---|---|---|
| Metallic brass helmet and coat, sword pinned to the spathion, full re-render | INSTALLED 2026-09-27 (0.1.18) | 31d946b | art/NIGHT_2026-09-27.md item 5 | |
| The banner: cloth standard with the cross and four gold discs on a team-colour field, hung facing forward (the author: "The icon Bearer holds the banner backwards", fixed) | INSTALLED 2026-09-28 00:19 (art-only) | fab89bd, hook 4b70b50 | receipt 73793e3; proof frame proof_idle_front_f3.png | the pole touches the left hand at phase 4 of the arrow death |
| The aura: 30 percent less arrow and fire damage within 11 tiles, the selection ring, the fire hook behind AuraLowersBurns | INSTALLED 0.1.28 then 0.1.29 2026-09-29 03:17 | 8358f68, 5caffa0 | receipts 3f9773f, 928891a; DESIGN.md 92fcf88 | author's in-game verdict pending |
| Voice lines ("icon" reworded to "banner") | sheets 2026-09-29; voice bank deployed 2026-10-02 by Codex | e640422, b3c209b; 9f921d6a, 2f6679ed | art/voices/ICON_BEARER.md | |
| Recruit button and tab picture regenerated | INSTALLED with the full install 0.1.27 | e499bdc | receipt 5f0c3f1 | |

## Animations on the current outfit (3D review, 2026-10-05)

| Animation | State | Version | Evidence | Deferred |
|---|---|---|---|---|
| Alert idle: feet together, standard planted upright, stable cloak | 3D-APPROVED 2026-10-01 | R49 (on R47/R48) | review/cloak_stability_r49/; author: "Excellent!" | |
| Attack-ready stance (start pose for the attacks) | 3D-APPROVED 2026-10-02 | R55 | review/attack_ready_r55/; accepted as the stab's start | a pose, not a loop |
| Attack 1: stepping thrust (stab) | 3D-APPROVED 2026-10-02 | R61 | review/stab_r61/; author: "That's good, now a horizontal swing." | its own cloak fit was never fixed |
| Attack 1 on the current outfit: R61 motion with R61's grip, wrist tilted so the blade lines up with the arm, current cape and banners | 3D-APPROVED 2026-10-06 ("Excellent! Much better.") | R94 `icon_bearer_thrust_r94_LOCAL.blend` 8cfbf0e3 | review/thrust_r92/README.md (R93 rejected: blade off the arm) | wrist tilt beyond the AAOS 30 degree norm by author direction |
| Attack 2: horizontal cut | 3D-APPROVED 2026-10-05 | body R82, banners R84D, cape R85W | R82: "That'll do"; R84D: "Excellent! Next"; R85W: "this actually looks good. Some clipping is unavoidable." | cape self-overlap in the cut folds and the loop join, waived by the author |
| Attack 2: selected Varangian cut, R17 source / R19 playback | INSTALLED0.1.6 2026-10-08 | Review5dcc4ac0, scene e455d2df,80% speed (1.531250s) | review/varangian_cut_timing_r19/CURRENT.json; cut_playback.json; author: "Good, that's good! Use that" | Author confirms cloak rest fixed and says Install; historical measurements retained. R20 full eight-facing cut/61-beat clock installed from59c3fba8; exact thrust/Cheer preserved. Live verdict pending. |
| Attack 3 | NOT NEEDED (author 2026-10-05: "Two attacks will be enough") | | | |
| Blessing | NOT NEEDED (author 2026-10-05: "He has an aura he's not healing like the healer") | | | |
| Walk: raised standard one-handed, drawn sword, cape and banner cloth | 3D-APPROVED 2026-10-05 ("Excellent, next!") | R86 `icon_bearer_walk_r86_LOCAL.blend` 9be13287 | review/walk_r86/README.md | cape loop seam 31 mm RMS at the hem, shown before the verdict and not raised |
| Run: Sprint_Loop at 0.9 s, raised standard, sword forward | REJECTED 2026-10-05 ("Body upright and banner upright while running isn't working ... so it doesn't look like he's frolicking") | R87e `icon_bearer_run_r87e_LOCAL.blend` 27c7456c | review/run_r87/README.md | cape gets headwind + air drag 10 + scabbard collider (R85W inputs alone do not loop); stride vs game travel open |
| Run R88: native-speed sprint, 25 deg lean, standard tipped 30 deg forward, sword out to the right | 3D-APPROVED 2026-10-05 ("Excellent! Next?") | R88 `icon_bearer_run_r88_LOCAL.blend` fc83c15a | review/run_r87/README.md (R88 section) | pole grazes the left cuff; stride vs game travel open |
| Idle (both carrier idle states): approved R48 motion with current cape and banners | 3D-APPROVED 2026-10-06 ("Good, let's get the death's done") | R89 `icon_bearer_idle_r89_LOCAL.blend` c4e97791 | review/idle_r89/README.md | |
| Deaths: two unit-specific, melee and arrow (author 2026-10-06, as the Sentinel); melee also fills the carrier's doubled-over slot 113; fire shared | Arrow 3D-APPROVED 2026-10-06 ("The ranged death is fine"); melee R91 3D-APPROVED 2026-10-06 ("Excellent!", head fix) | R90 arrow (`icon_bearer_death_arrow_r90d_LOCAL.blend` b8074156), R91 melee (`icon_bearer_death_melee_r91_LOCAL.blend` fdb63853) | review/deaths_r90/README.md | cape-body contacts while lying, cape bunching, banner shimmer (shown before the verdict) | 2026-09-27 brass builds | installed art 0.1.18; never re-reviewed on the current outfit and cloth | |

DESIGN.md still lists the Healer as the carrier, which has no melee states, so the attacks
also need a carrier or runtime route before they can play in game.

In-game ACCEPTED verdicts: none recorded here yet.
