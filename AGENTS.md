# Instructions for agents working in this repository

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
scoped, and preserve unrelated work. Do not launch the game or control the desktop
without the user's explicit request; Blender work is headless by default.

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
Keep other owners' dirty/untracked/ignored work outside a backup until they
commit it; record the actual mirrored source head and verification results.
