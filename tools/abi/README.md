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
| Before staging a bundle that replaces a plugin DLL | `py -3 tools/abi/find_dependency_pins.py --game <game> --dll <each replaced DLL>`: every hit is a dependent that pins that exact hash (CataphractTest pins Units) and must be requalified in the same bundle |
| An installed plugin no longer links and its exact source cannot be rebuilt | `AbiMigrate` -> `AbiMigrateVerify` -> `install_abi_migration.py` (bundle) |

## Tools

| Tool | What it proves |
|---|---|
| `AbiCheck` | Every type, field (name and type) and method (name and signature) each plugin references resolves against the exact assembly set the game loads (candidate SE: `--se-dir`; extra assemblies that will be installed alongside: `--env`). `--baseline-se-dir` adds struct layout drift for fields we read; `--core-dir` binds against a candidate BepInEx core. `--native` reads the SE's own hook byte patterns from SHCDESE.dll, locates them in CrusaderDE.dll and reports plugin native sites (`*Rva*` constants, constant RVA arguments of `HookTarget.FromRva(rva, offset)` and of any parameter named `rva`/`...Rva`, scanned patterns; see Native sites below) that collide: NEW collisions versus the baseline SE are errors, shared ones warnings. An assembly whose analysis throws is reported as ERROR (counted as broken) and the run continues. Exit 0 PASS, 2 broken. About 3 s. |
| `JitCheck` (net481, x64) | An independent binder: forces the CLR JIT to compile every method of the given plugins against a chosen SE folder. Reproduced the game's exact 2026-10-08 error; 55 binding failures before the repair, 0 after. |
| `AbiMigrate` | Rebinds an installed plugin DLL from the SE 2.12 fork ABI to SE 2.14 with byte-exact replacement reads (R1-R5), retargets fork-only API types to ByzantineSdk with a hard `[BepInDependency]` (T1), and sets the `[BepInPlugin]` version's fourth number (V1). Deterministic: the same input gives the same bytes. |
| `AbiMigrateVerify` | Independently re-reads the original and migrated DLLs and requires them to be identical except for the documented rewrites. |
| `AbiTests semantic` | Runs each original field read and its replacement on the real old and new GameUnit definitions over 200,083 records: identical values and addresses. |
| `AbiTests mutation` | Ten corrupted copies of a migrated DLL must each FAIL the verifier; the real one must PASS. |
| `AbiTests control` | A pre-migration plugin must PASS against the old SE and FAIL against the installed SE (the incident's RED/GREEN pair). |
| `AbiTests sdk-surface` / `sdk-contracts` | ByzantineSdk exposes exactly the fork's public API; the SE members it reaches by reflection exist in a candidate SE. |
| `AbiTests native-sites` | On a synthetic game (never the real one): each RVA shape the installed plugins use is found (FromRva after `conv.i8`, guard parameters named `rva`, `*Rva` constants, patterns, plus `ldc.i8`, `conv.u8`, offsets, instance and constructor calls, and an RVA followed by an object initializer with an init-only setter) and nothing that is not provably a constant RVA (locals, parameters, arithmetic, branches, `dup`, data addresses, other parameter names, a parameter RVA followed by a constant and an init-only setter); with a baseline SE lacking the hook each found overlap is a NEW-conflict ERROR. 35/35; the binary before FWP-ABI-01 fails 20 checks, the f287147f binary fails 5 (the two init-setter shapes). |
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
dotnet tools/abi/AbiTests/bin/Release/net9.0/AbiTests.dll native-sites --abicheck tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --work <fresh folder>
py -3 tools/game_install/install_lock.py status --game $game
```

A FAIL names the plugin, the missing member, what the SE now has under that name, and the plugin
methods that use it. Reflection by string (one plugin binding another's private members by name) is
invisible to AbiCheck and JitCheck; such contracts need their own tests (see ByzantineSdk's contracts
and AUDIT_2026-10-08.md G5).

## Native sites (FWP-ABI-01, 2026-10-11)

Until 2026-10-11 the scanner read only the instruction right before a `FromRva` call. SE 2.14's
`HookTarget.FromRva(ulong rva, int offset)` takes two arguments, so that instruction is the offset
(`ldc.i4.0`) and every `ldc.i4 <rva>; conv.i8; ldc.i4.0; call FromRva` site was missed: 22 calls in
the live install, including all four of ByzantineArmorerUI 0.2.5 (it showed 0 native sites). It also
read a constant offset as an RVA. Now:

- the RVA is the argument bound to the parameter named `rva` (the callee is resolved; for
  `HookTarget.FromRva` the site is `rva + offset`, as SE 2.14.1 RedBird.X64
  `HookCommitPipeline.ResolveAll`/`ApplyOffset` resolve it); any other callee parameter whose name
  ends in the word `rva` (`rva`, `baseRva`) is also a site, which covers the plugins' own guards
  (`NativeGuard.RequireImageBytes(image, int rva, ...)` and similar);
- an argument counts only when the instructions that produce it, found by walking the evaluation
  stack back from the call, are a straight-line run of `ldc.i4*`/`ldc.i8` and integer `conv.*` with
  no branch target or handler boundary inside. Values from locals, parameters, fields, arithmetic,
  calls or `dup` are not followed (no guessed sites); their constant source still counts where it is
  an `*Rva*` constant or a literal argument elsewhere. The walk counts a call as pushing a value
  only when its return type, with custom modifiers removed, is not `void`: an init-only setter
  returns `void modreq(IsExternalInit)`, and counting it as a push (f287147f, found in review) put
  the walk one slot off, so `Check(parameter, 0x2000, new Holder { X = 5 })` read 0x2000 as the
  RVA (a false shared-site warning, and against a baseline SE a false NEW-conflict error);
- a site still has to point into an executable section of CrusaderDE.dll. Ordinary inferred sites
  keep the 16-byte window. `OwnedLiveEntryLength` recognizes one complete supported release-IL shape,
  the strict byte loop used by `HybridController.Check`: allocation/copy32 from `module+rva`, a
  zero-based loop comparing every byte with `image[rva+i]`, and unconditional throw on inequality.
  These proven live spans use32 bytes. It does not interpret arbitrary loops or infer ownership from
  a method name, an image hash length, or `Marshal.Copy` alone; unsupported bodies retain16.
  Image-only hashes64/0x114B and call-only classifiers remain distinct from live pristine ownership.
  The synthetic fixture includes hook-at-entry+20/+31 conflicts, adjacency at+32, a renamed strict
  helper, and lookalike/copy/loop/index negatives. It performs no native memory writes.

Live install 2026-10-11 (SE 2.14.1): 56 -> 79 plugin native sites, no new error; three new
shared-site warnings (MountedHybrid 0xE2610 and 0x196280, Preview 0xEDF0), all present with the
SE 2.12 baseline too. Details: ISSUES.md FWP-ABI-01.

## Decisions

- **Version of a migrated plugin**: the fourth number of the `[BepInPlugin]` version (for example
  0.1.8 -> 0.1.8.1). BepInEx shows it in `LogOutput.log`, which is how a launch proves the migrated
  bytes are the ones loaded. `info.json` is left unchanged because the Script Extender compares that
  field as MAJOR.MINOR.PATCH; the receipt in `runtime/abi/receipts/` and the incident record list every
  migrated version.
- **Binary migration is a repair, not a source of truth**: each migrated plugin's owner ports the source
  to the new SE types so the next source build matches what is installed (ISSUES.md D-ABI-01).
