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
- Recursive deletes are allowed for what you created or what is plainly disposable (your build
  output, scratch, caches; author, 2026-10-13). List the target first, and never delete another
  session's files, tracked or untracked. Deleting tracked files from the working tree without
  committing the deletion is also a rewrite: if media must go, commit the removal in its own commit
  with the reason, or leave it.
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
- Never install while the game runs or take the desktop. Agents must verify a silent background
  launch before author testing under section 10; the author owns visual and feel acceptance.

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

## 9. Evidence of applied stats and comprehensive diagnostics (author, 2026-10-12)

The author: "Proper application of unit stats must be verified with evidence in the log while we're in
development. I want to make sure we include extremely comprehensive logging and diagnostics. We're failing to
maintain coherent and consistent standards." Context: unit speed stayed wrong through 14 rounds with no log line
ever proving the value the game used ([P-12](docs/issues/unit-speed-20261012/REPORT.md)).

Binding on every plugin that writes or depends on Byzantine unit stats (HP, armour, melee, projectile, speed or
movement, cost) and on any per-unit art, placement or recruitment path:

1. **One grammar.** Stat evidence lines are `BZSTAT schema=1 kind=<profile|registry|sight|move|travel|counter|fault|summary> k=v ...`
   through the plugin's own ManualLogSource at Info or Warning (never LogDebug: BepInEx.cfg keeps Debug off disk;
   never Console.WriteLine). Every line carries plugin, InformationalVersion, the DLL SHA-256 computed at load (no
   hard-coded version strings), sim tick and UTC.
2. **Writer registry.** At startup, one line per writer: fields written (e.g. +0x348, +0x346, +0x2BA, +0x408,
   +0x2B8, r_AIState), unit keys, hook point, state set, formula. Two writers on one key and field log
   `WARN conflict=true`; a unit and field has one declared owner or a declared composition order.
3. **Profile dump.** Per unit key: configured and native values, live carrier and reference defaults
   (Crossbowman, Spearman, Knight, Horse Archer), computed target, config flags. At startup and again after
   OnStartMap, OnLoadSave and OnUnloadMap.
4. **First sight.** One line per exact unit when its record is created: global id, key, source (editor,
   Garrison, save), values written and a re-read after the write. Every skip names its reason; no silent
   `continue`.
5. **Readback, not intent.** Sampled per-unit movement/stat readback (SE `UnitR3EventHooks.OnUnitMovement`
   Pre/Post for movement) with expected value, last writer and tick; `WARN mismatch` on deviation. Caps are per
   unit and counted, never first-of-key only, and a capped stream logs that it stopped.
6. **Observed outcome.** Speed is proven by measured travel (ticks per tile on straight runs) next to the stock
   reference unit in the same session; gait art must match the travel mode. Damage and cost are proven by
   sampled hit lines and treasury read-backs.
7. **Counters and faults.** Every 400 ticks one counter line per key (applied, skipped by reason, overwritten,
   restored). A fault logs ERROR once and then a periodic `state=faulted` line: never silent.
8. **Timing.** Placement, recruitment and art-realization lines carry UTC and elapsed milliseconds; a frame
   logger reports every frame over 100 ms with its cause when known
   ([PERF-02](docs/issues/placement-freeze-20261012/REPORT.md)).
9. **Switch.** Every such plugin has `[Diagnostics] StatEvidence=Summary|PerUnit|Trace`, default PerUnit while
   in development. Volume is bounded by sampling, never by silence.
10. **Gate.** Each stat or art plugin ships an offline log gate (pattern: runtime/units/checks/fire_session_gate.py)
    that FAILs when a required line is missing or shows a mismatch. INSTALLED for a runtime stat, movement or art
    change additionally requires the startup registry and profile lines observed in a session log; ACCEPTED
    additionally requires the gate's PASS on the author's preserved session (hash recorded) plus the author's
    words.
11. **Preserve.** BepInEx.cfg AppendLog=false: copy LogOutput.log and Player.log with SHA-256 into
    `_work/<topic>/` before the next launch, and commit sanitized excerpts and hashes.

A report, receipt or ISSUES row that says a stat "applies" without citing the BZSTAT lines that show it is
incomplete.

## 10. Silent background game runs (author, 2026-10-12)

The author: "For things you can verify by running the game without having it pop up in my face while I'm doing
other things, keep it silent and run it in the background." Agents may launch the game for verification only:
confined to a private desktop that is never activated or switched to (G0 windowed graphics or the relevant batch diagnostics),
never on the author's desktop, never while the author or another session has the game running, only while holding
the install lock and a WORK_LOG claim, after preserving the current logs (section 9.11), with RAM and commit checks
(the first run, R0 2026-10-13, needed more than 6.5 GB commit; tools/selftest/README.md has the floors), and with any self-test driver inert unless explicitly activated for that run. A
background run is evidence for log-checkable facts; visual and feel verdicts stay with the author.

### Mandatory launch-before-handoff gate (author, 2026-10-19)

The author: "It should be in the documentation that you do a launch before I do one. You verify as much as you possibly can yourself before involving me."

- Before asking the author to test a runtime build or calling it ready, run the maintained silent background verification against the exact installed candidate, after the source/build/ABI gates. Startup, loader, rendering and dependency changes require normal windowed graphics startup with G0 (`run_headless.ps1 -Scenario S0 -GraphicsStartup`) plus the relevant batch S0/S1/S2 diagnostics. Record installation hashes, command/mode, frontend and render-hook progress, process lifecycle, logs and result. Inspect errors, native reports and timeouts; a plugin Awake/ready line or completed chainloader is insufficient.
- Exercise every relevant behavior available through scripts and diagnostics before involving the author. Measure startup and RAM when those are in scope. Batch scenarios cover only their executed paths. G0 verifies managed frontend readiness and fresh repeated render-hook callback progress in windowed, nosound mode; it does not prove pixels, native Present returns, fullscreen, input or audio. Preserve and investigate failures or missing coverage rather than treating a partial run as acceptance.
- A failed or unexplained launch blocks a ready-for-author-test handoff. Fix or roll back the installed correction and repeat the relevant launch check; do not make the author perform the first basic launch verification. Visual appearance and feel still require the author's verdict after programmatic checks.
- If an active user session, resource floor, lock or unsupported diagnostic path prevents verification, identify the exact blocker and unverified stage and keep the runtime handoff pending. Do not bypass the existing private-desktop, process-ownership, storage, memory, log-preservation or restoration guards, and do not substitute repeated requests for the author to test.

## Runtime incident evidence and test gates

The author's 2026-10-07 no-op requirement also mandates the explicit lifecycle,
identity, output-observation and deployment gates in
[ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md). Silent readiness gates and tests
that bypass the failed production entry point cannot establish that it works.
## Diagnostic subprocess lifecycle

Diagnostic process lifecycle: use the existing bounded operator for metadata subprocesses and record their closed state. Avoid PowerShell automatic variables such as `$Host`; stop on errors and serializer depth warnings, and serialize only explicit primitive DTOs. Retain every complete tool result, including yielded `session_id` values; poll to completion or terminate only the proven owned command, then verify closure before dispatching other work. Output containing an error does not prove a yielded command stopped. See the [diagnostic shell memory incident](docs/issues/diagnostic-shell-memory-20261019/REPORT.md).
