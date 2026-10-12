# MountedHybrid 0.1.3: own-span verification (FWP-D2-01, FWP-D2-02)

State: **PROPOSED, not installed.** Claude (Opus 5.5, framework plan), 2026-10-11, with the
author's leave to fix Byzantine-family bugs directly; owner Sol. Nothing here is in-game
verification.

## The failure

Installed 0.1.2 has never run on SE 2.14.x. Author session 2026-10-11 21:28,
`BepInEx/LogOutput.log` lines 957-959:

```
[HYBRID] loaded version=0.1.2
[HYBRID] planner route=SE.BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl ...
[HYBRID] startup inactive: System.InvalidOperationException: Mounted hybrid live controller conflict at RVA 16E62C
```

0.1.2 compared all 0x114B live bytes of the Horse Archer update (RVA 0x16E440) with the disk
image (`src/NativeCallerRoutes.cs` at 0.1.2, lines 31-36). SE v2.14.1 walks that function
(`src/SHCDESE.BepInEx/Detours/BulkUnitDetours.cs:1136`, CHIMP_TYPE_ARAB_HORSEMAN), matches each
`cmp [..+0x8FE], reg` (:1153) and installs a RedBird X64InlineHook there (:1162-1164), publishing
the handles as `UnitEngageRangedHooks` (:1322). In the pinned CrusaderDE.dll the three sites
and their displaced lengths (cmp, jcc, mov edx,edi, mov rcx,reg, rounded up from the 14-byte
absolute jump) are 16E62C+16, 16E73F+15 and 16E97A+15. Each ends exactly where a hybrid CALL
begins (16E63C, 16E74E, 16E989), so nothing overlaps; only the whole-function rule refused.

FWP-D2-02: 0.1.2 also required the first 32 live bytes of 0xE2610 and 0x1867A0 to be pristine
(`src/HybridController.cs` at 0.1.2, lines 73-74 and 99-105) although it only calls them.
Serpens's BugfixesAndQoL detours both entries (latent: not installed today).

## The change

- `src/LivePatchPolicy.cs` (new): `RequireOwnSpans` checks only the spans the plugin writes (the
  32-byte update entry and the eight CALLs) byte for byte; differing bytes elsewhere are
  counted and accepted; a declared foreign span over an own span, or any live difference inside
  one, refuses with "live controller conflict at RVA <first byte>". `ClassifyCallable` accepts a
  pristine entry or one foreign entry detour (jmp rel, jmp [rip] inline or through a readable
  slot, mov r64,imm64 + jmp r64) to executable memory outside the function, NOP/INT3/original
  filler up to the next original instruction boundary and original bytes after it.
  `SeEngageSpans` reads SE's hook list by its public name; an SE without it falls back to the
  live comparison.
- `src/NativeCallerRoutes.cs`: the whole-function loop is replaced by `RequireOwnSpans`.
- `src/HybridController.cs`: the call-only targets use `ClassifyCallable`; one startup line
  `[HYBRID] controller coexistence: ...` reports what was found.

## Tests (reproduce)

From an export of the commit, with the game folder as the only argument (reads CrusaderDE.dll,
never starts the game):

```powershell
dotnet run -c Release --project runtime/mounted-hybrid/checks/HybridChecks.csproj -- <game> --coexistence
dotnet run -c Release --project runtime/mounted-hybrid/checks/HybridChecks.csproj -- --synthetic
```

RED probe: the same checks compiled with `-p:DefineConstants=RED_PROBE` against the 0.1.2
production sources (`src/HybridController.cs`, `src/NativeCallerRoutes.cs`, `src/Plugin.cs` from
1dda34a4, the installed source) report both coexistence probes instead of stopping at the first. `runtime/mounted-hybrid/stage.py`
stages a commit for `tools/abi/install_abi_migration.py` and records the runs. Results are
recorded in the stage receipt and in ISSUES.md FWP-D2-01.

## What stays open

The author's in-game check: a fresh log with `[HYBRID] controller-installed version=0.1.3` and no
"conflict at RVA", then the U-BOR-05 melee-first matrix in [INSTALLED.md](../INSTALLED.md).
Real navigation, contact and presentation remain author QA, as for 0.1.2.
