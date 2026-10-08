# ByzantineAbiGuard

A read-only startup check written after the [2026-10-08 incident](../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md).
Once per launch, on a background thread, it resolves every type, field and method each installed
plugin references against the Script Extender and game assemblies actually installed (the same check
as `tools/abi/AbiCheck`, using BepInEx's own Mono.Cecil). It hooks nothing, changes no game state and
shows no UI.

What to look for in `BepInEx/LogOutput.log` after a launch:

- `ABI guard: all N plugin assemblies link against Script Extender X` - every plugin can bind.
- `INCOMPATIBLE: <plugin> <version> has K reference(s) ...` plus a summary error - those plugins' features
  will fail; run `tools/abi/AbiCheck` and see the incident record for the repair route.

The same result is written to `BepInEx/abi-guard.txt`.

Offline proof that the in-game logic agrees with AbiCheck: `checks/` builds the identical
`src/LinkScanner.cs` against the same Mono.Cecil 0.10.4 on .NET Framework and compares verdicts
(2026-10-08: 22 assemblies, the single incompatible one - ByzantineUnits 0.1.56 - matches AbiCheck).

Build from a commit: `py -3 tools/abi/build_plugin_from_commit.py --commit <sha> --project runtime/abi-guard/ByzantineAbiGuard.csproj --out <dir>`;
install with `tools/abi/install_abi_migration.py --bundle <dir>`.

## Changelog

- 1.0.0 (2026-10-08): first version.
