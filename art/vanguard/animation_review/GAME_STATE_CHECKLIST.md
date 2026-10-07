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
| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R101/R102 gait motion approved; R106 applies author-approved R105 spare translations and rechecks complete loops in four views, preserving original motion/cadence | Combined R106 scenes not separately author-reviewed; reduced-count visual coverage and native migration/export remain |
| Melee; building attack reuses first melee block | 512–767; building 512–639 | R49 thrust, R53 overhead and later powered passing cut have author approvals | Resolve which approved attacks fill the carrier's two attacks; preserve requested continuous thrust timing; export review |
| Dig/fill moat | 768–887; fill reverses dig | R70/R71 transfers rejected | Resolve corrected Hoplite source and review transfer; do not reuse rejected transfer |
| Climb up/down | 888–983; down reverses climb | Complete R94 climb approved | Native phase/cadence mapping, reverse playback and export review |
| Alert/relaxed idle with javelin | 984–1239 | R103/R104 REJECTED; R105 corrected grip/equipped relaxed idle 3D-approved; R107 retained only as ranged combat stance, not alert idle; lowered attentive R108 PROPOSED with full four-view review | Author verdict on R108; reduced-count coverage and native migration/export remain |
| Alert/relaxed idle without javelin | 1240–1495 | R37 relaxed look-around approved; combat guard is a separate approval | Check exact alert/relaxed routing and current equipment |
| Celebrate | Reuses idle loop A natively | Separate R33/R70/R71 cheer attempts not approved | Separate cheer is an author-requested feature, not an additional native sprite requirement; resolve source/routing before review |
| Javelin throw | 1496–1751; release phase 20 | R84/R85 throwing motion approved, but source spare mounts share the actual shaft offset defect found in R105 | Apply approved R105 spare translations and recheck the complete throw; native phase/release mapping and count-kit export checks |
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

Distinguish required native coverage, existing legacy coverage, current-model 3D approval,
export and actual in-game acceptance. A legacy block or an old draft is not automatically
new work. A scene approval is not installation. Choose one unresolved current-model item
for author review at a time; do not invent a next action from the historical draft queue.
