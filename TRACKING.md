# Where things are recorded

One hierarchy, so that "what is decided", "what is installed" and "what is open" each have one home.
This file holds only the hierarchy and the rules, never status rows, so it cannot go stale.
Written 2026-10-04 from [AUDIT_2026-10-03.md](AUDIT_2026-10-03.md).

## The records, in order of authority

| Question | Record | Owner | Rule |
|---|---|---|---|
| What has the author decided? | [DESIGN.md](DESIGN.md), the standing sections only | the session that recorded the author's words | Confirmed decisions only, with the author's words and the date. Candidate rounds, review notes and pending items do not belong here; they go to the unit's APPROVALS.md or the backlog. |
| What is approved per animation? | `art/<unit>/APPROVALS.md` | the unit's owner (see [OWNERS.md](OWNERS.md)) | One row per action: state, accepted commit, evidence folder, deferred items. The FINAL gate for a unit is evaluated from this file. |
| What is installed in the game? | the game itself first: `BepInEx/byzantine-install-journal.jsonl` (every change since 2026-10-08, `tools/game_install/install_lock.py status`), `AbiTests plugin-graph` (every plugin's GUID, version, SHA-256) and `AbiCheck --native` (does it all link); then the receipts: `runtime/<plugin>/installed.json`, `runtime/units/release-receipts/`, `runtime/abi/receipts/`, `runtime/dependencies/review-evidence/`, `stronghold-static-preview/*installed*.json`, and the naval and landscape receipts in their repos | the installer | Receipts are generated, never hand-edited. CURRENT_STATUS.md summarises them and must cite them; when a receipt and the game disagree, the game wins and the receipt is the defect. |
| What is open? | [ISSUES.md](ISSUES.md), the lettered backlog | row-owned: the session that opened the row | One backlog for the whole Byzantine project. Companion repos keep their own ISSUES.md with the same columns and state words, and the main backlog carries one row per companion pointing at it. |
| What did testers report? | GitHub issues on Ensrick/shcde-byzantine-mod-builds | the author | Mirrored into ISSUES.md as rows prefixed `T-` with the issue URL, by whoever reads them first. |
| What is the method? | [CONVENTIONS.md](CONVENTIONS.md), [AGENTS.md](AGENTS.md), [art/ART_PROCESS.md](art/ART_PROCESS.md), [art/GATES.md](art/GATES.md) | the lead | Standing rules only. Dated lessons go to art/LESSONS.md with a one-line pointer. |
| What happened on a given day? | dated logs: art/NIGHT_*.md, HANDOFF.md, HOPLITE_QA_*.md, docs under `docs/history/` | nobody after the day | Historical. Each carries a banner saying so and pointing at the live record. |
| Who owns what? | [OWNERS.md](OWNERS.md) | the author confirms, the lead maintains | Rows marked DRAFT until the author confirms. |

## State words

Use exactly these, in every ledger and report: PROPOSED, 3D-APPROVED, FINAL, RENDERED, INSTALLED,
ACCEPTED, and for the backlog: open, staged, QA, accepted, later, moot. Definitions in
[CONVENTIONS.md](CONVENTIONS.md) section 3. An issue is complete only at ACCEPTED (the author in game).

Priority: there is no priority column. An issue the author names critical starts its Issue cell with
`**CRITICAL (author, <date>)**` and keeps an ordinary state word; its GitHub issue in the builds repo carries the
`0-critical` label. Only the author makes an issue critical or removes the mark (introduced 2026-10-12 for
PERF-02, V-15 and P-12).

## Items waiting on the author

Every item waiting on the author carries, in its ISSUES.md row: the question in one sentence, the
date asked, who asked, and what it blocks. The lead re-asks at most once per session. Known open
decisions on 2026-10-04:

1. Licence for the mod's own code and art (MIT for code is the precedent; the art licence is open
   because one credited model is CC BY-NC-SA). Blocks: LICENSE files, the tester README's rights
   statement, any public split.
2. The Varangian's CGTrader sword: paste the licence line from the product page, or switch to
   Kirhl's CC BY sword. Blocks: the sword-and-shield Varangian in tester builds (ISSUES.md R-03).
   Update 2026-10-20: this source/licence question is resolved. Direct CGTrader item 650381 confirms
   wolfpoly3d and Royalty Free License (No AI), joined to the original acquisition record (CREDITS.md; R-03).
   The earlier paste-or-switch request above is retained as the 2026-10-04 history, not a pending author decision.
   Current-look art fitting/approval, export and normal release qualification remain; procedural payload pins stay.
3. The Kenchoo horse (CC BY-NC-SA) in tester builds: allow under its terms, or keep local.
4. The purchased Hospitaller assets (shcde-military-orders): vendor, product, licence clause on
   redistributing renders in a free mod.
5. ElevenLabs plan tier and dates for the recorded voices; the source of the spear-impact sounds.
6. The landscape theme's ground textures and purchased trees: source pages and licences.
7. AI-generated building art (Gemini): the policy on shipping it, and how to credit it.
8. The unit ownership table in OWNERS.md (confirm or correct each DRAFT row).
9. Whether Sol's and Astra's Codex sessions work on branches or worktrees per unit, or stay in the
   main checkout under the claim rule.

## Historical documents

HANDOFF.md, ACTIVE_SCOPE.md, art/NIGHT_SHIFT.md, art/NIGHT_2026-09-27.md, HOPLITE_QA_2026-09-27.md,
HOPLITE_REST_QA_2026-09-27.md and art/ANIMATION_TRACKER.md are snapshots. They keep their banners and
are not updated; the live records above replace them.
