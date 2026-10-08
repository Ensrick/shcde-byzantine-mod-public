# tools/abi: binary-compatibility gates for every plugin in the game

Written 2026-10-08 after the SE 2.14 incident ([docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md](../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)):
an official Script Extender update retyped fields and dropped fork-only API types that seven of our
installed plugins were compiled against. Mono binds every field and method by name and signature
when it compiles a method, so those methods threw at their first call: units placed in the editor
stayed stock, and their art and voices never attached. Nothing checked the installed plugins
against the new SE before it went in.

All tools are offline. None of them starts the game.

## Which tool, when

| Situation | Run |
|---|---|
| "It stopped working in game" (first step of any triage) | `AbiCheck --game <game> --native`, and read the `ABI guard:` line in `BepInEx/LogOutput.log` (preserve that log first) |
| Before an SE update | nothing by hand: `tools/dependencies/update_script_extender.ps1` runs `check_candidate_se.py` (the gate) after staging; pass migrated/rebuilt plugins with `-DependentBundle` |
| Before a BepInEx update | `py -3 tools/abi/check_candidate_bepinex.py --game <game> --candidate-core <staged BepInEx/core>`; any NEW line blocks it |
| Before and after any plugin install | your installer runs `AbiCheck --native` on the whole install (install_abi_migration.py does, and rolls back a newly BROKEN assembly) |
| What is installed right now | `AbiTests plugin-graph --game <game>` (GUID, version, SHA-256, path, dependencies) and `py -3 tools/game_install/install_lock.py status --game <game>` (the journal) |
| An installed plugin no longer links and its exact source cannot be rebuilt | `AbiMigrate` -> `AbiMigrateVerify` -> `install_abi_migration.py` (bundle) |

## Tools

| Tool | What it proves |
|---|---|
| `AbiCheck` | Every type, field (name and type) and method (name and signature) each plugin references resolves against the exact assembly set the game loads (candidate SE: `--se-dir`; extra assemblies that will be installed alongside: `--env`). `--baseline-se-dir` adds struct layout drift for fields we read; `--core-dir` binds against a candidate BepInEx core. `--native` reads the SE's own hook byte patterns from SHCDESE.dll, locates them in CrusaderDE.dll and reports plugin native sites (`*Rva*` constants, `HookTarget.FromRva(...)`, scanned patterns) that collide: NEW collisions versus the baseline SE are errors, shared ones warnings. An assembly whose analysis throws is reported as ERROR (counted as broken) and the run continues. Exit 0 PASS, 2 broken. About 3 s. |
| `JitCheck` (net481, x64) | An independent binder: forces the CLR JIT to compile every method of the given plugins against a chosen SE folder. Reproduced the game's exact 2026-10-08 error; 55 binding failures before the repair, 0 after. |
| `AbiMigrate` | Rebinds an installed plugin DLL from the SE 2.12 fork ABI to SE 2.14 with byte-exact replacement reads (R1-R5), retargets fork-only API types to ByzantineSdk with a hard `[BepInDependency]` (T1), and sets the `[BepInPlugin]` version's fourth number (V1). Deterministic: the same input gives the same bytes. |
| `AbiMigrateVerify` | Independently re-reads the original and migrated DLLs and requires them to be identical except for the documented rewrites. |
| `AbiTests semantic` | Runs each original field read and its replacement on the real old and new GameUnit definitions over 200,083 records: identical values and addresses. |
| `AbiTests mutation` | Ten corrupted copies of a migrated DLL must each FAIL the verifier; the real one must PASS. |
| `AbiTests control` | A pre-migration plugin must PASS against the old SE and FAIL against the installed SE (the incident's RED/GREEN pair). |
| `AbiTests sdk-surface` / `sdk-contracts` | ByzantineSdk exposes exactly the fork's public API; the SE members it reaches by reflection exist in a candidate SE. |
| `AbiTests plugin-graph` | Unique GUIDs, every hard `[BepInDependency]` present (BepInEx silently skips a plugin whose hard dependency is missing), no cycles; prints the installed-state listing. |
| `check_candidate_se.py` | The SE update gate: AbiCheck `--native` over every installed plugin against the staged candidate (dependent bundle substituted), plus the SDK contracts. Refuses to run from uncommitted tools. |
| `check_candidate_bepinex.py` | The BepInEx update gate: AbiCheck over every plugin, the SE bundle and the patchers, once with the installed core and once with the staged candidate; a reference that links today and not with the candidate fails it. Failures present with both cores (three SE-bundled libraries name framework assemblies the game does not ship) are listed as pre-existing. Does not cover the doorstop loader or runtime behaviour. |
| `install_abi_migration.py` / `rollback_abi_migration.py` | Guarded install of migrated DLLs and new files: game closed, no other installer (ancestors excluded), install lock held, committed tools, inputs unchanged since migration, fresh verifier and AbiCheck PASS, upgrades only when `replaces` names the current SHA-256, whole-install AbiCheck before/after with automatic rollback of a newly BROKEN assembly, backup in `BepInEx/plugins_archive/abi-migration-<stamp>/`, journal entry, receipt in `runtime/abi/receipts/`. Rollback restores only files still byte-identical to what the install wrote. |
| `build_plugin_from_commit.py` | Reproducible plugin build from a commit (`git archive`, `SourceRevisionId`, `PathMap`), plus `new-files.json` for the installer. Two builds of one commit are byte-identical. |
| `test_compat_gate.ps1`, `test_install_guards.ps1` | Fixture-game integration tests: the updater refuses a breaking SE and installs SE + fixes as one transaction (2/2); the installer refuses a non-linking file, handles upgrades by stated hash, and rolls back an upgrade that breaks a dependent (4/4). Never point them at the real game. |
| `SdkSmoke` (net481, x64) | Executes ByzantineSdk's reflection paths on the installed SE assemblies: contracts resolve, events raised through SE's internal `Raise` reach subscribers (8/8). |
| `test_bepinex_gate.ps1` | Reads the game only: the installed core passes; a core whose BepInEx.dll lost `BaseUnityPlugin.Logger` (`AbiTests rename-member`) or that lacks Mono.Cecil fails with every user named; `-OldCore` (an earlier official core) passes (4/4). |

In game: `runtime/abi-guard` (ByzantineAbiGuard) runs the AbiCheck logic once per launch and logs
`ABI guard: all N plugin assemblies link against Script Extender X` or one `INCOMPATIBLE:` line per
plugin (also written to `BepInEx/abi-guard.txt`).

## Commands

```powershell
$game = "<Stronghold Crusader Definitive Edition folder>"
dotnet build tools/abi/AbiCheck/AbiCheck.csproj -c Release
dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game $game --native
dotnet tools/abi/AbiTests/bin/Release/net9.0/AbiTests.dll plugin-graph --game $game
py -3 tools/game_install/install_lock.py status --game $game
```

A FAIL names the plugin, the missing member, what the SE now has under that name, and the plugin
methods that use it. Reflection by string (one plugin binding another's private members by name) is
invisible to AbiCheck and JitCheck; such contracts need their own tests (see ByzantineSdk's contracts
and AUDIT_2026-10-08.md G5).

## Decisions

- **Version of a migrated plugin**: the fourth number of the `[BepInPlugin]` version (for example
  0.1.8 -> 0.1.8.1). BepInEx shows it in `LogOutput.log`, which is how a launch proves the migrated
  bytes are the ones loaded. `info.json` is left unchanged because the Script Extender compares that
  field as MAJOR.MINOR.PATCH; the receipt in `runtime/abi/receipts/` and the incident record list every
  migrated version.
- **Binary migration is a repair, not a source of truth**: each migrated plugin's owner ports the source
  to the new SE types so the next source build matches what is installed (ISSUES.md D-ABI-01).
