# tools/abi: binary-compatibility gates for every plugin in the game

Written 2026-10-08 after the SE 2.14 incident ([docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md](../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)):
an official Script Extender update retyped fields and dropped fork-only API types that seven of our
installed plugins were compiled against. Mono binds every field and method by name and signature
when it compiles a method, so those methods threw at their first call: units placed in the editor
stayed stock, and their art and voices never attached. Nothing checked the installed plugins
against the new SE before it went in.

All tools are offline. None of them starts the game.

| Tool | What it proves | When it must run |
|---|---|---|
| `AbiCheck` | Every type, field (name and type) and method (name and signature) each plugin references resolves against the exact assembly set the game will load, with an optional candidate SE folder (`--se-dir`). With `--baseline-se-dir` it also reports SE struct fields we read whose native offset or type moved. | Before an SE update (against the candidate, for ALL installed plugins), before and after every plugin install, and as the first step of any "it stopped working" triage. |
| `AbiMigrate` | Rebinds an already-built plugin DLL from the SE 2.12 fork ABI to SE 2.14 with byte-exact replacement reads (rules R1-R5), retargets fork-only API types to ByzantineSdk (T1), and bumps the plugin version's fourth number. | Only to repair installed plugins whose exact source cannot be rebuilt from a commit. Source fixes follow through each plugin's owner. |
| `AbiMigrateVerify` | Independently re-reads the original and migrated DLLs and requires them to be identical except for the documented rewrites. | On every AbiMigrate output, again inside the installer. |
| `AbiTests semantic` | Runs each original field read and its replacement on the real old and new GameUnit definitions over 200,083 records: identical values and addresses. | Whenever a rule changes or a new SE layout is targeted. |
| `AbiTests mutation` | Ten corrupted copies of a migrated DLL must each FAIL the verifier; the real one must PASS. | With any verifier change. |
| `AbiTests control` | A pre-migration plugin must PASS against the old SE and FAIL against the installed SE (the incident's RED/GREEN pair). | With any AbiCheck change. |
| `install_abi_migration.py` / `rollback_abi_migration.py` | Guarded install of migrated DLLs (game closed, no other installer, inputs unchanged, fresh verifier and AbiCheck PASS, backup to `BepInEx/plugins_archive/abi-migration-<stamp>/`, other files unchanged, receipt in `runtime/abi/receipts/`) and its exact reversal. | Installing AbiMigrate outputs. |

## Commands

```powershell
$game = "<Stronghold Crusader Definitive Edition folder>"
dotnet build tools/abi/AbiCheck/AbiCheck.csproj -c Release
# whole install against the installed SE (exit 0 PASS, 2 broken)
dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game $game
# whole install against a candidate SE bundle BEFORE swapping it in
dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game $game --se-dir <extracted bundle>/BepInEx/plugins/000shcdese --baseline-se-dir $game/BepInEx/plugins/000shcdese
```

A FAIL names the plugin, the missing member, what the SE now has under that name, and the plugin
methods that use it. Reflection by string (for example one plugin binding another's private members
by name) is invisible to AbiCheck; such contracts need their own tests (see ByzantineSdk's contract
test).
