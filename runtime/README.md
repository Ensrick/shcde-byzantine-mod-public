# Runtime: the plugins, how they fit, how to build and install

Every folder under `runtime/` is one BepInEx 5 plugin, a shared library or a prototype. All target
.NET Framework 4.8.1 against the installed game and Rawra's official SHCDE Script Extender (2.14.0 since 2026-10-08); the
offline checks are .NET 9 console apps whose PASS lines the installers parse. Written 2026-10-04
from the audit; versions below are what the receipts said on that date. The receipts
(`<plugin>/installed.json`) are the truth, this table is a summary: when they disagree, fix the
table.

## Plugin matrix

| Folder | Plugin | Version in source | Installed (receipt) | State | Owner (OWNERS.md) | Depends on | Installer, rollback, receipt |
|---|---|---|---|---|---|---|---|
| units | ByzantineUnits: exact-identity units, atlases, voices, aura, pitch scoop, editor tab | 0.1.39 | 0.1.39, 2026-10-03 21:28 | live | Codex since 0.1.32 (Claude before) | Script Extender; reads ByzantinePreview's atlases | install.ps1 (builds from a `git archive` of the commit), rollback.ps1, install_unit_art.ps1 for art-only swaps, installed.json; CHANGELOG.md |
| preview | ByzantinePreview: Sol's exact-ID route for the Hoplite, Border Rider and Lord, editor buttons, voice bridge | 0.1.8 (reused for 20+ installs) | 0.1.8, 2026-10-03 11:14 with 17 sub-receipts | live | Sol | Script Extender | install.ps1, rollback.ps1, installed.json; no CHANGELOG yet (audit item) |
| hoplite-balance | ByzantineHopliteBalance: Hoplite HP, melee, arrow resistance, movement | 0.3.0 (uncommitted bump on 2026-10-03) | 2026-10-03 11:14 | live | Codex | Script Extender; binds private members of ByzantineUnits by name | install.ps1, installed.json |
| roster-balance | ByzantineRosterBalance: roster-wide stats | 0.1.1 | 0.1.1, 2026-10-02 17:03 | live | Codex | Script Extender, shared/ | installed.json (folder untracked on 2026-10-03) |
| combat-audio | contact sounds | 0.1.1 | 0.1.1, 2026-10-03 21:42 | live | Codex | ByzantineUnits | installed.json |
| sdk | ByzantineSdk: GameRecruitmentAPI, GameBarracksVariantAPI, GameMapperAPI, GameSimulationAPI, GameBuildingUIAPI on the official SE (formerly inside a private SE fork) | 1.0.0 | 1.0.0, 2026-10-08 07:46 (runtime/abi/receipts/20261008-074651.json) | installed; live acceptance pending | Claude (SE 2.14 incident) | Script Extender 2.14+; used by the Garrison and Naval | build_from_commit.py (reproducible), tools/abi/install_abi_migration.py and rollback_abi_migration.py; PORTING.md, CHANGELOG.md |
| economy | ByzantineArmorerUI and the lamellar ledger | 0.2.3 in source (0.2.2 was reported live) | no receipt in the folder | verify | Codex | Script Extender | see the folder's README |
| shared | ExactUnitStatsRuntime and helpers compiled into the balance plugins | n/a | n/a | library | Codex | | |
| stats, vanguard, fire-siphoner-flame, ai, balance | prototypes and candidates (stats tables, the Vanguard live-slice probe, the flame test, AI, the old Vanguard balance) | none | balance: the loose ByzantineVanguardBalance.dll and ByzantineVanguardLiveSliceProbe.dll (2026-09-27) still sit in the game's plugins root | compile-only or legacy | Codex / Claude | | the legacy DLLs have no receipt and no rollback script (audit item) |
| voice_backups | copies of voice banks replaced by later installs | n/a | n/a | backups | | | |

Companion plugins in their own repositories: ByzantineNaval (shcde-naval-mod, 0.1.6 on
2026-10-03), the landscape themes plugin (shcde-landscape-themes, 0.2.4), and the Garrison
prototype StrongholdStaticPreview (stronghold-static-preview, not yet in git).

## How they fit

- Units are tagged by their saved global ID so stock units are never touched (the exact-ID route);
  ByzantineUnits and ByzantinePreview each handle their own units and share the editor tab through
  ByzantineEditorMenuApi.
- Balance plugins change damage and stats through the Script Extender's events and bind a few
  private members of ByzantineUnits by name; ByzantineUnits keeps those members and an offline check
  guards them.
- Native hooks (the fire aura, the pitch scoop) run only when the game DLL's SHA-256 and the exact
  bytes at the hook site match; otherwise they fail closed with a log line.

## Prerequisites

- Windows 11, Stronghold Crusader: Definitive Edition (Unity 2021.3), BepInEx 5.4.23, SHCDE Script
  Extender 2.14.0, the official bundle (until 2026-10-08 a local fork build; see docs/incidents/).
- .NET SDK 9.0.x (`dotnet build -c Release`), with the game's managed assemblies and BepInEx core
  as reference paths (each .csproj takes the game folder as an MSBuild property).
- Python 3.13 with Pillow and numpy (run as `py -3`), tar.exe (ships with Windows), PowerShell 7.
- Blender 4.4 for anything under art/.

## Build, check, install, roll back

1. Build: `dotnet build <folder>/<Plugin>.csproj -c Release -p:GameDir="<game folder>"`.
2. Checks: each plugin's `checks/` project prints PASS or FAIL lines; the installers refuse on FAIL.
3. Install, with the game closed, from a commit: `pwsh -File <folder>/install.ps1` (units: `-DryRun`
   first). The installer writes `installed.json` with the source commit, the DLL SHA-256 and every
   other-plugin file it touched, and moves the previous files to a backup folder.
4. Roll back: `pwsh -File <folder>/rollback.ps1` restores the backup; nothing is deleted.
5. Record: bump the version, add the CHANGELOG entry, commit the source and the receipt by
   pathspec (CONVENTIONS.md sections 2 and 4).

## Known gaps (audit, 2026-10-03)

- ByzantinePreview and the balance plugins reuse version numbers and have no changelogs.
- Several plugins were installed from the working tree, not from a commit, so their receipts cannot
  rebuild the installed DLL.
- The two legacy Vanguard DLLs in the game's plugins root have no receipt or rollback script.
- SE 2.14 binary migration (2026-10-08, docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md): the installed
  ByzantinePreview 0.1.8.1, ArmorerUI 0.2.4.1, HospitallerTest 0.1.3.1, Vanguard probe 0.1.0.1,
  Garrison 0.5.4.1 and Naval 0.2.1.1 are tools/abi/AbiMigrate rebinds of the previously installed
  bytes (receipts in runtime/abi/receipts/). Their sources still target the 2.12 fork until each owner
  ports them (ISSUES.md D-ABI-01). Run AbiCheck after every install (tools/abi/README.md).
