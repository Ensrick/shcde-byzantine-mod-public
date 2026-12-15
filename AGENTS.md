# Instructions for agents working in this repository

## Non-negotiables (read these first; every row links to its detail)

Several AI sessions work in this checkout and on ONE live game install at the same time. Each rule
below exists because breaking it has already cost the author a play session.

| # | Rule |
|---|---|
| 1 | **The game install is shared and live.** Write into it only with the game closed, no other installer running, from a commit, with a receipt and a rollback ([CONVENTIONS.md](CONVENTIONS.md) section 4). After ANY write, run `dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game <game> --native`; a BROKEN plugin is a blocker you fix or roll back before you stop ([tools/abi/README.md](tools/abi/README.md)). |
| 2 | **Dependencies change only through their gate, together with their dependents.** The Script Extender is updated only by `tools/dependencies/update_script_extender.ps1`, whose compatibility gate must pass; every plugin it names is migrated or rebuilt and installed in the same transaction (`-DependentBundle`). Never hand the game back between a dependency swap and its rebuilds ([DEPENDENCY_MAINTENANCE.md](DEPENDENCY_MAINTENANCE.md), [incident 2026-10-08](docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)). |
| 3 | **Code we own lives in our repositories and our assemblies, committed.** No private builds of third-party binaries (the Script Extender fork lost the Garrison APIs; they now live in `runtime/sdk`). Never install bytes built from an uncommitted working tree. |
| 4 | **Bind to the Script Extender by name, not by accident.** New code must not read unnamed reverse-engineered members (`N0000....` fields) or another plugin's private members by string without a test that guards the contract. |
| 5 | **Announce environment changes.** Before changing anything other sessions also run on (Script Extender, BepInEx, shared plugins, configs), claim it in [WORK_LOG.md](WORK_LOG.md); afterwards, record what changed and the AbiCheck result there and in your report to the author. |
| 6 | **Agents verify launch before the author tests; never touch the desktop.** A runtime handoff requires a silent background launch of the actual installed candidate and all feasible script/diagnostic verification under [CONVENTIONS.md](CONVENTIONS.md) section 10. A build, ABI check or plugin "ready" line is insufficient. Report a blocked launch as pending; visual/feel acceptance remains with the author ([FAILED_CHANGE_REVIEW.md](FAILED_CHANGE_REVIEW.md)). |
| 7 | **Shared checkout.** Claim before editing, stage and commit by pathspec, never rewrite, revert or sweep another session's uncommitted or staged work ([CONVENTIONS.md](CONVENTIONS.md) section 1). |
| 8 | **After any failure,** follow FAILED_CHANGE_REVIEW.md before the next correction: preserve the log and installed bytes first (the next launch overwrites `BepInEx/LogOutput.log`). |
| 9 | **Stats and art are proven by the log, not by the build.** Every plugin that writes unit stats, movement, placement or per-unit art emits the BZSTAT evidence lines of [CONVENTIONS.md](CONVENTIONS.md) section 9 (writer registry, profile, first sight, readback, observed outcome, counters, no silent faults) and ships a log gate; "applies" without cited log lines is not done (author, 2026-10-12, after unit speed stayed wrong through 14 rounds: [P-12](docs/issues/unit-speed-20261012/REPORT.md)). |

The sections below are the detailed rules, newest at the bottom.

## Detailed rules

Mandatory engineering rule (author, 2026-10-07): after any failed change or
missed specification, read [ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md) and
[FAILED_CHANGE_REVIEW.md](FAILED_CHANGE_REVIEW.md) before further corrections.
Reopen the issue, preserve installed/log evidence, audit the production path,
reproduce the failure and add bounded diagnostics and regression tests.
Never close an issue without verified correction of every in-scope requirement;
visible/gameplay changes need the author's verdict on the corrected installation.
Builds, mock tests and plugin startup messages are not in-game verification.

For art, model, equipment, pose, animation or sprite work, read
[art/AGENTS.md](art/AGENTS.md) before editing. It routes you to the relevant
modeling and animation procedures. Read the unit's latest notes and the user's
current correction; historical plans do not override current direction.
For static 2D art (stockpile goods piles, armory weapons and armour, granary food, goods icons,
build-menu buttons, building tiles), read [art/2D_ASSETS.md](art/2D_ASSETS.md): it uses the
`shc-nanobanana-assets` skill (author, 2026-12-10).

The user should be able to open a chat in this repository and describe the
desired result in ordinary language. You identify the files, anatomy, references,
constraints and verification steps. Do not require the user to read the guides,
fill out a technical brief, name bones or choose solver parameters.

For animation correction or authoring, start with
[art/reference_workflow/RUNBOOK.md](art/reference_workflow/RUNBOOK.md) and run the
workbench's `doctor`, action-specific `routes`, and local `sources` discovery.
Use the actual installed source clips and implemented render/inspection tools.
Resolve current appearance and action separately; a file called CURRENT can be
limited to an old helmet change. Produce and inspect a complete candidate action,
including recovery, before reporting the correction complete. Do not stop at a
source list or instructions for the user to acquire/implement the animation.

Use human-authored source assets and animations as quality references, with their
provenance recorded. Existing AI work is not evidence that our methods succeed.
Preserve it as a checkpoint where needed, while evaluating its quality independently.
Never describe a proposed tool, a numerical check, or limited past approval as proof
that a complete model or animation is correct.

Other chats may be working in this checkout. Inspect current changes, keep edits
scoped, and preserve unrelated work. Never control the desktop without the user's explicit authorization. Silent background
launch verification before author testing is a standing requirement under CONVENTIONS.md
section 10 (author, 2026-10-19); Blender work is headless by default.

Downloads space (author, 2026-10-13): do not use the user's Downloads folder as
the default render, frame, GIF, video or ZIP scratch directory. Keep temporary
previews in an owned, ignored work area and reuse that area's paths for revisions
instead of accumulating numbered copies. Export to Downloads only when the author
asks for a file there or needs a particular review package; put final review
media there, not duplicate Blender scenes, source scripts and every intermediate
frame. Preserve source scenes in their proper project/backup location. Before a
large export, estimate its size and available space. Never sweep unrelated
Downloads or another chat's active outputs as a cleanup shortcut.

Game testing preference (user, 2026-10-03): use programmatic tests that do not
interfere with the user's work. Offline source checks, isolated native-code
harnesses and reading existing logs are appropriate. If live testing cannot run
without taking focus, sending game/desktop input, or otherwise disrupting the
user, leave in-game testing to the user and wait for their results. Do not keep
asking to launch or take control as a substitute. The earlier one-time permission
to launch and test the Garrison was withdrawn after computer use was stopped;
it is not continuing authorization. A later explicit user request can change
this preference. Keep live acceptance marked pending until actual results exist.

These art procedures do not authorize unrelated runtime or deployment changes.

Dependency maintenance (author, 2026-10-08): read `DEPENDENCY_MAINTENANCE.md`
before API/native-hook work, committed runtime builds or deployment. Check
official release currency, keep SE and its complete bundled stack up-to-date,
record installed versions/hashes and invalidate staging built on older inputs.
Unknown/outdated required dependencies block promotion. Current version is not
proof of ABI/coexistence or feature activation; those gates remain mandatory.

Combat-audio prerequisite (user rejection, 2026-10-07): read
`runtime/combat-audio/README.md` and
`runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md` before any attack-SFX work,
including audio embedded in another gameplay plugin. Melee damage events are
rapid simulation updates, not audible strikes. Do not play or enqueue an impact
per HP-loss callback. The existing design swaps a native sound request and
forwards it exactly once; passing identity/HP tests does not establish safe
audio cadence. Read native callees before attributing damage to an animation
phase: FUN_180196D30 is hurt audio, not damage. Animation timing and melee DPS
are separate. Fire Siphoner custom attack sounds are withdrawn; leave them
absent until the user explicitly reopens the issue. Do not substitute a cooldown,
random gate, kill-only cue or another sound implementation for that removal.

Project delivery tracking (author, 2026-10-07): track the confirmed project
scope and unit completion as work items, not only defect reports. Before work,
read the subject's parent and child items in `PROJECT_WORK_ITEMS.json` or the
project-delivery section of `ISSUES.md`, then its linked current approval,
checklist and installation records. Preserve existing source approvals.
When your owned part changes approval, export, installation, rejection or live
acceptance state, update only its work items and evidence; run
`python tools/project_work_items.py --render` and then run the script without
arguments to validate references, dependencies and completion. Shared items are
row-owned: never reseed the entire board or reset another session's statuses.
A fully completed unit requires its required parts and the author's acceptance
of the current in-game version. An installed or 3D-approved part is credited at
that stage; failed game integration remains open. Later/separate scope does not
become part of the current eight-unit roster without the author's direction.

Fire Siphoner regression gate (2026-10-08): before runtime changes or another
author test request, read `runtime/units/FIRE_RELEASE_QA.md` and the current
F-07/U-FIR incident evidence. Required Script Extender hooks are part of the
startup environment; pristine disk-byte checks do not establish coexistence.
Use the read-only capability session gate after the author's launch. A visual
"armed" or general "ready" message cannot establish grenade suppression or
contact damage. Missing production-initialization/coexistence coverage blocks
promotion of a correction; record it as PROPOSED until those gates exist/pass.

GitHub work-item publication: see `tools/GITHUB_WORK_ITEMS.md`. The connected
integration's 403 does not establish that the account cannot publish. In this
local workspace, start authorized GitHub work with the installed, authenticated
`gh` CLI. Account/repository admin permission and an integration token's API
permissions are different facts; one connector denial must not be reported as
all GitHub access being blocked. For delivery-board publication, use
`tools/github_work_items.py`: read-only plan, explicit publish, final readback
and receipt. See `tools/GITHUB_ACCESS_AUDIT_2026-10-07.json` for the identical-body
connector403/CLI-success comparison. Preserve remote manual notes and owned
local statuses; reconcile remote edits instead of forcing an overwrite. This
route does not authorize a
tester release or uploading source/assets to the public builds repository.

Private GitLab source backup: read `tools/GITLAB_MIRROR.md`. The local `gitlab`
remote is the private `ensrick7/shcde-byzantine-mod` project, accessed through
the authenticated local `glab` route. Use `tools/gitlab_mirror.py` to prepare an
isolated LFS conversion and publish committed heads/tags. Never rewrite this
shared checkout's history with `git lfs migrate`, force-push it, or set its native
main branch upstream to the converted GitLab branch. The provenance branch and
restoration tool preserve original source IDs for approvals and receipts.
Keep other owners' dirty/untracked/ignored work out of main and the mirrored
branches until they commit it; record the actual mirrored source head and
verification results. The one exception is the dated `backup/worktree-*`
branches (author, 2026-12-10: all local changes go to both hosts): the
`--refresh` worktree capture, which never writes the checkout (GITLAB_MIRROR.md).
Sound quarantine (author, 2026-10-09): all mod non-dialogue sound changes are
withdrawn except the 10% nonfatal melee/projectile hurt filters. Greek troop
dialogue remains enabled. Read runtime/combat-audio/quarantine/README.md before
any runtime/audio build or install. Do not restore the four archived SFX packs,
bow/sword swaps, Sentinel kill substitutions, Vanguard pitch cue or custom page
swishes. OPEN sound issues are deferred work, not permission to reactivate them.
Shared unit/Garrison rebuilds must carry the six compiled removals forward and
update their scope/receipt. New sound design or rollback restoring these effects
requires the author's explicit reopening.
Bow-only reopening (author, 2026-10-09): "Ok, get the bow sound working" explicitly authorizes restoration of the existing bow release rotation. See runtime/combat-audio/bow-reactivation/README.md and its committed two-file recipe/receipt. Only BowShots.dat and BowCustomRotation are reopened; retain10% melee/projectile hurt, all dialogue, the other three archived packs and the compiled sound removals. Do not treat this as permission to restore other sound families.
## Desktop resource-safety hold (2026-11-04)

The author reports repeated full-desktop freezes requiring forced restarts. Normal desktop function takes precedence over export speed. Before any heavy Cataphract render, export, conversion or game benchmark, read runtime/cataphract-fast-export-20261102/RESOURCE_SAFETY_HOLD.json and its linked incident. An active or malformed hold blocks the launch, including direct/manual entrypoints; do not bypass it because post-reboot RAM is free. Source-only work and small non-pressure safety tests may continue. Preserve active user applications, avoid unnecessary GPU polling, and require reviewed global resource reserves and staged qualification before heavy work resumes. No deliberate RAM/VRAM pressure test is authorized.
Released resource-safety records are stage-limited: an active=false flag never authorizes arbitrary work. The mandatory workEnvelope limits current worker path/SHA, memory, time, thread count and roles. Read and obey that envelope; full actor/GPU/export work remains blocked during tiny CPU verification.
Author release 2026-12-13: the hold is lifted for `runtime/cataphract-production-20261213/run.py`, which enforces its own memory limits. Since 2026-12-14 it runs only while the author is away, through the machine-wide `repos/.machine-limits/limits.py` (global CLAUDE.md, CPU and RAM limits). Current state: runtime/cataphract-production-20261213/HANDOFF_GPT_2026-12-14.md. Every other heavy Cataphract entry point stays blocked. Only one render runs at a time.
## C: working reserve (2026-11-05)

The author changed the C: reserve to 100 GiB on 2026-11-05. Guarded work must leave 100 GiB free after conservatively estimated peak new allocation; other destination drives retain 20 GiB plus their estimate. This supersedes the previous 200 GiB C: rule. Use the shared .storage-maintenance FreeSpace/Check entrypoints. Physical-memory, commit, GPU, per-job and review-retention safeguards remain in force.
