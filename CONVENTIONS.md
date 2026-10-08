# Conventions for every session working in this project

These rules apply to every agent (ChatGPT Codex "Sol" and "Astra", Claude Code Opus and Fable, and
any future session) and to every repository of the Byzantine project: this repo, shcde-naval-mod,
shcde-landscape-themes, shcde-military-orders, crusader-de-moats, crusader-de-fog-of-war, the
Garrison plugin folder stronghold-static-preview (not yet in git), the local Script Extender fork
shcde-script-extender, and the public llm-art-pipeline. Written 2026-10-04 from the audit in
[AUDIT_2026-10-03.md](AUDIT_2026-10-03.md); section 4a added after the 2026-10-08 incident.
Precedence: the author's live instruction, then this file, then AGENTS.md, then the topic guides.

## 1. One shared checkout, several sessions

- Several sessions edit the same working tree at once. Before you edit a file, run
  `git status --porcelain -- <path>`. If it shows `M`, `D` or `??` and the change is not yours, the
  file is held by another session: do not rewrite it, do not stage it, do not revert it.
- Prefer new files and additive edits (a banner, a new section, a new row) over rewrites of shared
  files.
- To commit your own change to a file that also holds someone else's uncommitted hunks: apply your
  edit to a copy of `git show HEAD:<path>`, stage that copy's blob with
  `git hash-object -w --path=<path>` and `git update-index --cacheinfo 100644,<blob>,<path>`, and
  commit with no pathspec after `git diff --cached --name-only` shows only your files.
  **When other sessions already have files staged** (`git status` shows `MM`/`A `; common, as on
  2026-10-08), that recipe either sweeps their staged work into your commit or replaces their staged
  version. Use `py -3 tools/git/rowcommit.py . <spec.json> <message>` instead: it commits your whole
  files and your rows from a temporary index built from HEAD, moves HEAD only if nobody else
  committed meanwhile, and applies the same rows to the shared index's staged version and to the
  working tree, so nobody's staged or unstaged work changes and nobody's next commit reverts yours.
- Never run `git add -A`, `git add .`, `git commit -a`, `git stash`, `git checkout -- .`,
  `git clean` or `git reset --hard` in a shared checkout. Stage by explicit pathspec, commit by
  pathspec (`git commit -- <paths>`), and verify with `git log -1 --stat`.
- Never run a recursive delete. Rename to `<name>.bak.v<n>` instead. Deleting tracked files from
  the working tree without committing the deletion is also a rewrite: if media must go, commit the
  removal in its own commit with the reason, or leave it.
- Shared ledgers (DESIGN.md, ISSUES.md, CURRENT_STATUS.md, CREDITS.md) are row-owned, not
  file-owned: add or edit only your own rows or sections, one commit per edit, and never reorder or
  regenerate the file.
- Claim what you are working on in [WORK_LOG.md](WORK_LOG.md) (one line: session, unit or plugin,
  paths, date) before the first edit, and strike the line when the work is committed.

## 2. Commits

- Subject: `<area>(<unit or plugin>): <imperative>`, 72 characters at most. Areas: `art`,
  `runtime`, `docs`, `release`, `tools`, `record`, `process`. Examples already in use:
  `art(cataphract): sharpen almond shield into straight lower flanks`,
  `docs(border-rider): point coordination notes to the leather scale review`.
- Body: the round folder or plugin version, the baseline commit the change builds on, the check
  numbers that changed, and the author's words when the commit records a verdict.
- Every commit names the session that made it, as a trailer on its own line:
  `Agent: Sol (ChatGPT Codex)`, `Agent: Astra (ChatGPT Codex)`,
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` or
  `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`. Claude sessions also add their
  `Claude-Session:` link. One git identity is shared, so the trailer is the only attribution.
- Commit small and often: one round, one install, one doc change. Work that stays uncommitted for
  more than a day is a defect (see the audit: 998 deletions and 439 new files sat uncommitted for
  days, and the agent entry point itself was never committed).

## 3. Definition of done, by state

A change moves through these states, in order, and every report, ledger row and changelog entry
names the state it reached. "Done" without a state is not a report.

| State | Meaning | Evidence |
|---|---|---|
| PROPOSED | A candidate exists and is reviewable | round folder with changes.md and media |
| 3D-APPROVED | The author approved it from several angles in the game's renderer | the author's words quoted, the candidate commit |
| FINAL | Inputs frozen for the unit's sprite render | the FINAL message with commit and input hashes |
| RENDERED | Atlas built from the FINAL commit | atlas manifest, checks passed |
| INSTALLED | In the author's game, from a commit | receipt (installed.json) with sourceCommit and SHA-256, rollback path |
| ACCEPTED | The author confirmed it in game | the author's words, logged against the issue ID |

Runtime code follows the same ladder without the 3D states: PROPOSED, INSTALLED, ACCEPTED. A
compile, a loaded plugin or a rendered picture is never acceptance.

## 4. Installs, versions and changelogs

- A plugin is installed only from a commit. The installer exports that commit (`git archive`, as
  runtime/units/install.ps1 does), builds from the export, records `sourceCommit`, the DLL SHA-256
  and every other-plugin file it touched, and refuses when the source tree it was asked to install
  from has uncommitted changes.
- Every install bumps the plugin version and adds a `## <version> (<date>)` entry to the plugin's
  CHANGELOG.md in the same commit. Reusing a version number for different bytes is a defect.
- Every install leaves a rollback path (the previous files moved aside, never deleted) and a receipt
  that a later session can read to regenerate "what is installed now".
- Never install while the game runs. Never launch the game or take the desktop; the author tests
  in game and reports (AGENTS.md, 2026-10-03).

### 4a. The shared game install (added 2026-10-08, [incident](docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md))

The game folder is one live environment that every session and the author share; in 76 minutes on
2026-10-08 two sessions made three changes to it without telling anyone, and the third broke seven
plugins. Therefore:

- **One writer at a time.** Every installer holds the game install lock for its whole write phase
  (`tools/game_install/install_lock.py acquire/release`; `tools/abi/install_abi_migration.py` and
  `tools/dependencies/update_script_extender.ps1` already do). If the lock is held, wait; never take
  an expired lock without checking its holder is gone.
- **Every change is journaled** in `BepInEx/byzantine-install-journal.jsonl` (`install_lock.py record`,
  automatic in the two installers above): who, what, receipt, AbiCheck line. Read
  `install_lock.py status --game <game>` before planning an install and before telling the author
  what is installed.
- **Plan against what is actually installed, and re-check before writing.** An installer refuses
  when the files it replaces changed since it was planned (hash comparison), and runs
  `AbiCheck --game <game> --native` on its candidate before and on the whole install after. A BROKEN
  plugin after your install is yours to fix or roll back before you stop.
- **Script Extender and BepInEx swaps need the author's go for that version** (rule learned
  2026-09-26: "be aware I'm testing another mod too"), given after the compatibility gate's report,
  and go in together with every dependent rebuild ([DEPENDENCY_MAINTENANCE.md](DEPENDENCY_MAINTENANCE.md)).
  Reporting that a dependency is outdated is always right; swapping it without that go is not.
- **Tell the author the state before they launch:** what changed since their last launch (the
  journal), whether AbiCheck passes, and what is still pending.

## 5. Art and animation

- The review loop, the review package, the freeze rules and the licence rule are in
  [art/ART_PROCESS.md](art/ART_PROCESS.md). The automated gates and the per-round manifest are in
  [art/GATES.md](art/GATES.md). Per-action approvals live in `art/<unit>/APPROVALS.md`.
- No downloaded model, texture or sound is used until its licence is verified from the source page,
  the site's API or a licence file in the download, and recorded in [CREDITS.md](CREDITS.md) and
  tools/release/third_party_models.json. Unverifiable means unused. Models that were evaluated and
  rejected go in [art/EVALUATED_SOURCES.md](art/EVALUATED_SOURCES.md).
- Everything the author sees is rendered through the atlas path (Cycles, the sprite config's
  lighting, team tint applied, material flags on). Workbench renders are for the agent's own checks.

## 6. Paths, data and portability

- No personal absolute paths (`C:\Users\...`), e-mail addresses or keys in tracked files. Scripts
  take the repo root and the game path from arguments or environment variables; receipts store
  repo-relative paths. Run `tools/check_personal_paths.ps1` before committing.
- Generated outputs (renders, caches, `_work/`, `out/`, `bin/`, `obj/`, Blender physics caches)
  are ignored at the repo root `.gitignore`, which is authoritative; nested `.gitignore` files only
  add negations for deliberate exceptions.
- Review media that the author approved is kept: it is the evidence behind the approval. If it must
  move, update the approval ledger in the same commit.

## 7. Where things are recorded

See [TRACKING.md](TRACKING.md): one hierarchy of records, one backlog, and the rule for mirroring
tester issues from the public builds repo.

## 8. Mandatory review after failure (author, 2026-10-07)

Whenever a change fails or misses the author's specification, follow
[FAILED_CHANGE_REVIEW.md](FAILED_CHANGE_REVIEW.md): reopen the issue, preserve the
failed installation and logs, audit the production path, reproduce the failure,
add diagnostics and regression tests, and review the candidate before deployment.
Never close an issue unless the fix is verified against all in-scope requirements.
For visible/gameplay changes, the corrected installed version needs the author's
in-game confirmation. Compilation and offline tests alone cannot establish that.

## Runtime incident evidence and test gates

The author's 2026-10-07 no-op requirement also mandates the explicit lifecycle,
identity, output-observation and deployment gates in
[ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md). Silent readiness gates and tests
that bypass the failed production entry point cannot establish that it works.
