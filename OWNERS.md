# Who owns what

One owning session per unit, plugin, ledger and companion repo. The owner is the only session that
edits that subject's render inputs, source and ledger rows; everyone else proposes through the
backlog or a message. Rows are DRAFT until the author confirms them; the lead keeps the table
current. Written 2026-10-04 from the evidence in [AUDIT_2026-10-03.md](AUDIT_2026-10-03.md).

Sessions: `Sol` and `Astra` are ChatGPT Codex sessions; `Claude` is Claude Code (Opus or Fable),
usually the lead plus a named helper agent; `author` is the user.

| Subject | Owner | Authority file | Since | Status | Evidence for the row |
|---|---|---|---|---|---|
| Hoplite (art, actions) | Sol (Codex) | art/hoplite/CODEX_HANDOFF_2026-10-07.md | 2026-10-07 | DRAFT | Handed back by Claude 2026-10-07 (author: Codex usage reset). Claude worked the dig and sleeve repair 2026-10-05 to 10-07 (R17-R20): primed pose v14 approved (tag hoplite-dig-primed-v14), stroke v1 rejected. Earlier: HANDOFF.md and ACTIVE_SCOPE.md split; Claude's "hoplite" agent built the relaxed idle D3 (2026-09-29) |
| Border Rider (art, Warrior outfit, horse) | Sol (Codex) | art/border_rider/CODEX_HANDOFF_2026-10-07.md | 2026-10-07 | DRAFT | Handed back by Claude 2026-10-07 (author: Codex usage reset). Claude owned it 2026-10-05 to 10-07 (cape on every action, R92-R118); Sol 2026-09-26 to 10-05 |
| Lord (art) | Codex (handed off by Claude 2026-10-07) | art/lord/CODEX_HANDOFF_2026-10-07.md | 2026-10-07 | HANDED OFF | The author: "prepare a hand-off to ChatGPT Codex". Lord rebuilt on the Varangian (art/lord/varangian_base/); model and the five animations so far good, cloak physics not working. Claude owned it 2026-10-05 to 10-07; Sol (Codex) 2026-09-26 to 10-05 |
| Hospitaller, Mameluke (new units) | Codex (Sol or Astra; unknown which) | art/hospitaller/, art/mameluke/, worktree shcde-mameluke-design | 2026-10-01 | DRAFT | commits of 2026-10-01 to 10-03 carry no agent trailer |
| Vanguard (art) | Codex since 2026-10-07 (hand-off art/vanguard/HANDOFF_TO_CODEX_2026-10-07.md, author: "prepare a hand-off to ChatGPT Codex"), Claude before | art/vanguard/APPROVALS.md | 2026-10-07 | DRAFT | look 2 and the melee rework came from Claude agents; voice deployment on 2026-10-02 came from Codex |
| Sentinel (art) | Codex since 2026-10-07 (hand-off art/sentinel/CODEX_HANDOFF_2026-10-07.md), Claude before | art/sentinel/APPROVALS.md | 2026-10-07 | DRAFT | Handed over by Claude 2026-10-07 (author: Codex usage reset). Claude 2026-10-05 to 10-07: R51-R61 approved (melee, celebration, climb, deaths, belt axe); dig / fill waits on the Hoplite dig; export on hold. Earlier: look 2 from Claude agents; Sol installed the jog on the author's word (2026-09-27) |
| Cataphract (art) | Codex since 2026-10-07 (hand-off art/cataphract/CODEX_HANDOFF_2026-10-07.md), Claude 2026-10-05 to 10-07 (handoff a2d73b30), Codex 2026-10-03 to 2026-10-05, Claude before | art/cataphract/APPROVALS.md | 2026-10-07 | DRAFT | Handed back by Claude 2026-10-07 (author: Codex usage reset; "everything up to this point works!"). Claude 2026-10-05 to 10-07: R54 canter, R55b and R56f mace melee approved, R55c cape re-solve awaiting review. `art(cataphract):` commits of 2026-10-03 (shield motifs, kite shoulder) have no trailer; the Kenchoo rebuild 642cbf3 was Claude's |
| Icon Bearer (art, aura) | Codex since 2026-10-07 (hand-off art/icon_bearer/CODEX_HANDOFF_2026-10-07.md), Claude before | art/icon_bearer/APPROVALS.md | 2026-10-07 | DRAFT | author directed the hand-off to Codex 2026-10-07; banner fab89bd, the aura (0.1.28/0.1.29) and the 2026-10-05/07 animations and atlas were Claude's; voices on 2026-10-02 came from Codex |
| Fire Siphoner (art, flame, voices) | Codex since 2026-10-02, Claude before | art/fire_siphoner/APPROVALS.md | 2026-10-02 | DRAFT | runtime/units commits of 2026-10-02/03 (voices, flame test, game assembly) |
| Varangian (art, three loadouts, voices) | Codex since 2026-10-07 (hand-off art/varangian/HANDOFF_TO_CODEX_2026-10-07.md, same author words), Claude before | art/varangian/APPROVALS.md, art/varangian/review/REVIEW_GATE.md | 2026-10-07 | DRAFT | 9830db3 and the gear notes are Claude's; REVIEW_GATE.md rounds R10 to R21 and the re-recordings on 2026-10-02 came from Codex |
| Imperial Garrison, recruitment panel, buildings | Sol | stronghold-static-preview (not in git) | 2026-09-27 | DRAFT | folder edited 2026-10-03 by a Codex session |
| ByzantineUnits plugin (runtime/units) | Codex since 0.1.32, Claude for 0.1.0 to 0.1.31 | runtime/units/CHANGELOG.md | 2026-10-01 | DRAFT | 0.1.32 to 0.1.39 were built and installed by Codex sessions without changelog entries |
| ByzantinePreview plugin (runtime/preview) | Sol | runtime/preview/ | 2026-09-26 | CONFIRMED by the author's split of 2026-09-26 | ART_PROCESS.md section 7 |
| Hoplite balance, roster balance, economy, stats, combat audio (runtime/*) | Codex | each folder's README | 2026-10-01 | DRAFT | installs of 2026-10-02/03 with no trailer |
| Fog of war, moats (crusader-de-fog-of-war, crusader-de-moats) | Claude | each repo's README | 2026-09-23 | DRAFT, both paused | last commits 2026-09-23 and 09-27 |
| Naval (shcde-naval-mod) | Sol | BRIEF.md | 2026-09-27 | DRAFT | STATUS wall updated 2026-10-03 |
| Landscape themes (shcde-landscape-themes) | Sol | DESIGN.md | 2026-09-27 | DRAFT | 42 uncommitted entries |
| Military orders colour study, Hospitaller 3D trial (shcde-military-orders) | Codex | README.md, 3D_TRIAL.md | 2026-09-27 | DRAFT | 139 uncommitted entries |
| Script Extender fork (shcde-script-extender) and the Garrison SDK extension | Sol | stronghold-static-preview/native-integration/README.md | 2026-10-01 | DRAFT | 9 modified and 7 untracked API files on main, edited 2026-10-03. 2026-10-08: the official SE 2.14.0 replaced the fork build; the extension now lives in ByzantineSdk (row below); the fork's uncommitted extension is preserved on branch preserve/garrison-sdk-extension-2.12-fork (a725fe8) |
| ByzantineSdk plugin (runtime/sdk): GameRecruitmentAPI, GameBarracksVariantAPI, GameMapperAPI, GameSimulationAPI, GameBuildingUIAPI on the official SE | Claude (SE 2.14 incident session); consumers Garrison and Naval (Sol) | runtime/sdk/PORTING.md, runtime/sdk/CHANGELOG.md | 2026-10-08 | DRAFT | ported from the installed fork build to repair the 2026-10-08 incident (c4ba3534); future API changes go through this plugin, never through an SE fork |
| ABI tools and the dependency compatibility gate (tools/abi, the gate call in tools/dependencies/update_script_extender.ps1) | Claude (SE 2.14 incident session) | tools/abi/README.md, docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md | 2026-10-08 | DRAFT | written for the incident; every session may RUN them, changes go through the owner |
| The shared game install and its dependency stack (BepInEx, Script Extender, every plugin folder) | the author decides; until then one session at a time via the install lock (tools/game_install/install_lock.py) and the journal BepInEx/byzantine-install-journal.jsonl | CONVENTIONS.md 4a, DEPENDENCY_MAINTENANCE.md | 2026-10-08 | DRAFT, needs the author | nobody owned it on 2026-10-08, when three changes by two sessions in 76 minutes ended with the SE 2.14 swap that broke seven plugins |
| DESIGN.md, ISSUES.md, CREDITS.md | shared, row-owned | TRACKING.md | 2026-10-04 | DRAFT | CONVENTIONS.md section 1 |
| CURRENT_STATUS.md | Sol | the receipts | 2026-09-27 | DRAFT | the file names itself Sol's |
| TRACKING.md, CONVENTIONS.md, OWNERS.md, AUDIT_2026-10-03.md, art/ART_PROCESS.md, art/GATES.md | Claude (lead) | this table | 2026-10-04 | DRAFT | written by the lead |
| AGENTS.md, CLAUDE.md, art/AGENTS.md, art/reference_workflow/ (the animation workbench) | Codex (the session that wrote them, 2026-10-03) | AGENTS.md | 2026-10-03 | DRAFT | untracked on 2026-10-03; must be committed by its author |
| Tester releases (tools/release, Ensrick/shcde-byzantine-mod-builds) | Claude ("release" agent) | tools/release/README.md | 2026-09-27 | DRAFT | dev.1 to dev.3 |
| Public process repo (llm-art-pipeline) | Claude (lead) | its README | 2026-09-29 | DRAFT | published 2026-09-29/30 |

Rules that follow from the table:

- The owner of a unit's APPROVALS.md records the author's verdicts; another session that receives a
  verdict for that unit sends it to the owner (or appends a dated row and says so in the commit).
- A unit changes owner only by an author decision, recorded here with the date.
- "Never edit Sol's files" (art/ART_PROCESS.md section 7) is replaced by this table plus the
  row-ownership rule for shared ledgers in CONVENTIONS.md.
