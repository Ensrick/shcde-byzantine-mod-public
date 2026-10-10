# Vanguard game-state coverage and current-model review

Checked 2026-10-05 against `art/hoplite/CARRIER_SKIRMISHER.md`,
`runtime/units/src/UnitCatalog.cs`, `runtime/preview/tools/unit_vanguard.py`,
and `runtime/preview/tools/unit_vanguard_motions.py`.
These are the implemented carrier/export mappings, not a newly observed live-game trace.
Use this list for coverage; use `CURRENT_REVIEW.json` for exact candidate hashes and author verdicts.
The old R8 queue in README.md is historical, not the remaining-work authority.

| Game use | Native slots | Current-model review | Work remaining |
|---|---|---|---|
| Walk without javelin | 128–255 plus x alternates | R90 approved | Native migration/export; game review |
| Run without javelin | 384–511 plus x alternates | R92 sprint approved | Native migration/export; game review |
| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R106 full-count gait,R116 reduced walk and R117 reduced sprint 3D-approved; author waives further count-only previews | Native migration/export and game review remain |
| Melee; building attack reuses first melee block | 512–767; building 512–639 | R49 thrust, R53 overhead and R69 powered passing cut approved | R122 INSTALLED0.1.56: native A/B/B routes thrust/overhead/passing cut; all eight facings/team masks/shadows. R49 holds removed; native1.6-second cadence retained, R69 compressed. Author game QA pending |
| Dig/fill moat | 768–887; fill reverses dig | R136 complete shared Hoplite R47 motion and receiving Vanguard back-shield fit3D-approved2026-10-10 | Native15-phase/eight-facing export prepared in R137; exact120-slot and pinned-source checks pass. Complete3.2s/body/tool source unchanged. Export/native timing/fill and game QA pending; see ../dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json and ../game_ready_r137/README.md |
| Climb up/down | 888–983; down reverses climb | Complete R94 climb approved | Native phase/cadence mapping, reverse playback and export review |
| Alert/relaxed idle with javelin | 984–1239 | R105/R114 relaxed full/reduced-count idles and R108/R115 attentive full/reduced-count idles 3D-approved; R107 ranged combat only; R103/R104 rejected | Native migration/export and game review remain |
| Alert/relaxed idle without javelin | 1240–1495 | R37 relaxed look-around and R121 complete current-model attentive sword/shield idle 3D-approved; combat guard is separate | Exact attentive/relaxed native routing, export and game review remain; no repeat idle review without a new correction |
| Celebrate | Reuses idle loop A natively | R119 complete celebration and R120 eight-facing sprite preview approved | R122 INSTALLED0.1.56: separate private bank, native celebrate and developer Cheer, complete28-pose3.5-second action/eight facings/model masks/shadows. Author game QA, including return to idle, pending |
| Javelin throw | 1496–1751; release phase20 | R109/R110 full motion rejected; R111 complete throw and R112/R113 reduced-count derivatives 3D-approved 2026-10-07 | Native phase/release mapping, reduced-count kit export and game QA remain open |
| Arrow death | 1752–1943 | R95 sword kit, R96 blood and R97 3-javelin kit approved 2026-10-05 | 2- and 1-javelin kits if wanted; native export and in-game QA. Existing game sounds retained |
| Backward death without arrow; disease uses the melee death without blood (author 2026-10-06) | 1944–2135 | Corrected R98 sword and R99 3-javelin melee deaths 3D-approved 2026-10-07 | R100 blood-free sword-kit disease 3D-approved; three-javelin disease PROPOSED with complete preview; native export and in-game QA; existing sounds |
| Forward death | 2172–2363 | Corrected R98 sword and R99 3-javelin melee deaths 3D-approved 2026-10-07 | Native export and in-game QA; existing sounds |
| Ladder-loss death, state 112 | 2364–2427 | Not needed | Author 2026-10-06: the game has no fall-from-ladder animation; leave the legacy block as is, no review or new work (DESIGN.md) |
| Corpse fade | Holds last death image | Engine behavior | No new animation |

Custom features are separate: pitch scooping is implemented by `VanguardPitchScoop.cs`;
the occasional spin/glance/practice idles are extension blocks at 2428, 2684 and 2940.
Ammo/depot/hold-fire are runtime features, not extra native animation requirements.
No new melee/arrow death sound recordings are needed for this animation work.

## Tracking rule

2026-10-08 scope: author explicitly waived waiting for blocked digging and asked
for approved attacks, team-colour previews and victory/Cheer. R122 installed608
new frames from frozen scenes rendered directly; no66-to70 retarget was needed
to produce these pixels.407 production checks passed before and after install;
all120 existing dig frames and3288 untouched atlas rows remain exact. Other
approved current-model exports remain open, as listed above. This installation
is not full-unit acceptance. See `../game_ready_r122/install_receipt.json`.

Distinguish required native coverage, existing legacy coverage, current-model 3D approval,
export and actual in-game acceptance. A legacy block or an old draft is not automatically
new work. A scene approval is not installation. Choose one unresolved current-model item
for author review at a time; do not invent a next action from the historical draft queue.
2026-10-08 R123: current-model ordinary appearance correction is RENDERED/OFFLINE-STAGED, NOT INSTALLED. Eight approved full-kit/no-javelin rest/alert and walk/sprint groups (2048 frames) replace old coverage; 6.5-second private idles, half-phase movement alternates and native thumbnail/cursor aliases. R122 attacks/Cheer and blocked dig preserved. 407 assembled-art checks and selector/scope/compatibility pass. Dependency approval/update and fresh latest-baseline rebuild required before deployment. Current-model climb/throw/death remain open; source approvals retained. See ../game_ready_r123/STAGED_REVIEW.json.
2026-10-08 R124: current-model idle, walking and sprinting in both kits plus native editor/recruit thumbnails INSTALLED0.1.60 from73fb9bb9c899 over actualSentinel R78/.58 and officialSE2.14.1. Final R123 pixels unchanged;407 staged+installed checks,135122 selector cases,840 unrelated methods/175 layouts preserved,whole-install23-assembly ABI PASS. R122 melee/Cheer retained;dig blocked and current climb/throw/death export still open. Actual appearance/behavior needs author QA. See ../game_ready_r124/install_receipt.json.
