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
| Melee; building attack reuses first melee block | 512–767; building 512–639 | R49 thrust, R53 overhead and later powered passing cut have author approvals | Resolve which approved attacks fill the carrier's two attacks; preserve requested continuous thrust timing; export review |
| Dig/fill moat | 768–887; fill reverses dig | R70/R71 transfers rejected | Resolve corrected Hoplite source and review transfer; do not reuse rejected transfer |
| Climb up/down | 888–983; down reverses climb | Complete R94 climb approved | Native phase/cadence mapping, reverse playback and export review |
| Alert/relaxed idle with javelin | 984–1239 | R105/R114 relaxed full/reduced-count idles and R108/R115 attentive full/reduced-count idles 3D-approved; R107 ranged combat only; R103/R104 rejected | Native migration/export and game review remain |
| Alert/relaxed idle without javelin | 1240–1495 | R37 relaxed look-around and R121 complete current-model attentive sword/shield idle 3D-approved; combat guard is separate | Exact attentive/relaxed native routing, export and game review remain; no repeat idle review without a new correction |
| Celebrate | Reuses idle loop A natively | R119 complete celebration 3D-approved; R120 complete offline eight-facing sprite-camera/shadow preview author-approved | Native migration, team-mask/atlas export, relaxed-idle transition and separate runtime cheer routing remain |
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

Distinguish required native coverage, existing legacy coverage, current-model 3D approval,
export and actual in-game acceptance. A legacy block or an old draft is not automatically
new work. A scene approval is not installation. Choose one unresolved current-model item
for author review at a time; do not invent a next action from the historical draft queue.
