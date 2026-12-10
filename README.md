# Byzantine mod for Stronghold Crusader: Definitive Edition

A faction mod: eight Byzantine units (Hoplite, Vanguard, Sentinel, Cataphract, Border Rider,
Varangian, Fire Siphoner, Icon Bearer), the Imperial Garrison, a custom Lord and AI lords, with all
art, animation, sprites, voices and code made for this mod. It runs as BepInEx plugins on Rawra's
SHCDE Script Extender. Companion repositories (naval, landscape themes, military orders, moats, fog
of war) are part of the same project; the public process and tools live in llm-art-pipeline.

This page is the entry point for people and for every AI session. Read it, then
[AGENTS.md](AGENTS.md) and [CONVENTIONS.md](CONVENTIONS.md).

## Where things are recorded

| Question | File |
|---|---|
| How do I work here (rules for every session) | [CONVENTIONS.md](CONVENTIONS.md), [AGENTS.md](AGENTS.md) |
| Who owns which unit, plugin, ledger | [OWNERS.md](OWNERS.md) |
| Which record answers which question | [TRACKING.md](TRACKING.md) |
| What the author has decided | [DESIGN.md](DESIGN.md) |
| The backlog, by ID | [ISSUES.md](ISSUES.md) |
| What is installed in the game | `runtime/<plugin>/installed.json` receipts, summarised in [CURRENT_STATUS.md](CURRENT_STATUS.md) |
| Who is editing what right now | [WORK_LOG.md](WORK_LOG.md) |
| Art and animation process | [art/ART_PROCESS.md](art/ART_PROCESS.md), gates in [art/GATES.md](art/GATES.md), method in [art/ANIMATION_PLAYBOOK.md](art/ANIMATION_PLAYBOOK.md) and [art/GEAR_AND_OUTFITS.md](art/GEAR_AND_OUTFITS.md) |
| Per-unit approvals | `art/<unit>/APPROVALS.md` |
| Plugins, how they fit, how to build and install | [runtime/README.md](runtime/README.md) |
| Third-party materials and licences | [CREDITS.md](CREDITS.md), `tools/release/third_party_models.json`, rejected or unused ones in [art/EVALUATED_SOURCES.md](art/EVALUATED_SOURCES.md) |
| Tester releases | [tools/release/README.md](tools/release/README.md), published at https://github.com/Ensrick/shcde-byzantine-mod-builds/releases |
| Private source backup and original-history recovery | [tools/GITLAB_MIRROR.md](tools/GITLAB_MIRROR.md), https://gitlab.com/ensrick7/shcde-byzantine-mod |
| Private second copy of that backup (same commit IDs, since 2026-12-10) | https://github.com/Ensrick/shcde-byzantine-mod, refreshed with GitLab by `tools/gitlab_mirror.py --refresh` |
| Uncommitted work backup (nightly 03:30, task "SHCDE Byzantine Source Backup") | Branches `backup/worktree-YYYYMMDD` on both hosts, newest 7 kept; renders, scenes and files of 25 MiB or more stay local ([tools/GITLAB_MIRROR.md](tools/GITLAB_MIRROR.md)) |
| The audit of 2026-10-03 and its plan | [AUDIT_2026-10-03.md](AUDIT_2026-10-03.md) |
| The deep audit of 2026-10-08 (after the SE 2.14 incident) and its recommendations | [AUDIT_2026-10-08.md](AUDIT_2026-10-08.md) |
| Incidents and their postmortems | [docs/incidents/](docs/incidents/) (2026-10-08: SE 2.14 broke seven plugins) |
| Is every installed plugin compatible with the installed Script Extender | `dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game <game> --native` ([tools/abi/README.md](tools/abi/README.md)) |

## The project's repositories

| Repository | What it holds | Entry file |
|---|---|---|
| shcde-byzantine-mod (this one) | units, art, plugins, releases | this README |
| shcde-naval-mod | ships, Dock, Fishery (plugin ByzantineNaval) | its README |
| shcde-landscape-themes | per-map Mediterranean landscape reskin | its README |
| shcde-military-orders | the Swordsman and Knight colour study and the Hospitaller 3D trial | its README |
| crusader-de-moats, crusader-de-fog-of-war | asset and plugin mods, both paused | their READMEs |
| shcde-script-extender | local fork of Rawra's Script Extender, the dependency | its CLAUDE.md |
| llm-art-pipeline (public) | the shareable process and tools | https://github.com/Ensrick/llm-art-pipeline |

## Prerequisites

Windows, Stronghold Crusader: Definitive Edition with BepInEx 5 and the official SHCDE Script Extender
(2.14.0 since 2026-10-08; kept current under [DEPENDENCY_MAINTENANCE.md](DEPENDENCY_MAINTENANCE.md),
installed only through its compatibility gate), .NET SDK 9, Python 3.13 with Pillow and numpy,
Blender 4.4, tar.exe. Details and the plugin matrix: [runtime/README.md](runtime/README.md).
Binary-compatibility tools: [tools/abi/README.md](tools/abi/README.md).

## Licence

The mod's own code and art have no licence file yet; the author is deciding (TRACKING.md, item 1).
Third-party materials keep their own licences, listed in CREDITS.md. Firefly's assets are never
shipped.
