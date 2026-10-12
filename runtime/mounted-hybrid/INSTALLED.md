# MountedHybrid author trial

State: **0.1.4 INSTALLED 2026-10-11 22:43, author acceptance pending.** It
replaced the 0.1.2 author trial of 2026-10-09 (below), which never started on
SE 2.14.x, so the melee-first controller has not yet run in game.
This is the combat-controller correction only. The Border Rider's failed R138
art bank, back-spear clearance and missing coat/shield variants remain open.

## 0.1.4 (installed 2026-10-11 22:43)

0.1.4 is 0.1.3 plus one info.json key; the 0.1.3 stage was never installed on
its own. [Changes](CHANGELOG.md), [0.1.3 evidence](review_20261011/README.md).

- 0.1.3 (FWP-D2-01/02): verifies only the hybrid's own patch spans in the Horse
  Archer update (the 32-byte entry and the eight CALLs) and accepts foreign
  entry detours on the two functions it only calls. 0.1.2 refused to start on
  SE 2.14.x: "startup inactive: ... live controller conflict at RVA 16E62C"
  (line 959 of the 2026-10-11 21:28 LogOutput.log, written by the cdt-gh5
  windowless self-test, install journal 21:28:49 to 21:41:04).
- 0.1.4 (FWP-U-36): the info.json key is "GUID" (was "Guid", which SE does not
  read, so SE refused to register the folder). NetworkMode stays undeclared
  (Clientside); every simulation write is behind HybridController.Exact, which
  returns false in a multiplayer game on each call (src/HybridController.cs:122).
- Runtime source: `5274fe4f4c787863e269070c139caefae75d2442` (0.1.3 source
  `1142ad9e`).
- DLL SHA256: `4CDCF0641EE196C136A74267FA3CE1626E03727AC7A712F9253E72FD1C8D8D84`
  (replaced 0.1.2 `C0E415C6...3C2E`); info.json
  `4E9C1E0E1A24F2B87E656B17ED3144F812B0665291169D01F72064FB332C7AD7`
  (replaced `3EF42ECA...DC62`). Reproducible build (two builds, same SHA-256).
- Checks from the commit export: 132 PASS with coexistence, 129 plain, 22
  synthetic; the RED probe on the 0.1.2 sources (`1dda34a4`) refuses both
  conflicts.
- Install: Claude, game closed, install lock held, dry run first,
  `tools/abi/install_abi_migration.py --bundle`. Receipt
  [20261011-224322](../abi/receipts/20261011-224322.json); the replaced files
  are in `BepInEx/plugins_archive/abi-migration-20261011-224322`; 4,609 other
  files preserved. AbiCheck `--native`: candidate PASS (0 warnings); whole
  install PASS, 28 assemblies link against SE 2.14.1.0, 5 pre-existing
  warnings. No game, Steam or desktop launch or input.
- The installed DLL and info.json were re-hashed read-only on 2026-10-11 and
  match the receipt.

### Author's next test (0.1.4)

The author launches; the log is read afterwards without desktop input. A
fresh `BepInEx/LogOutput.log` should show:

- no "declares no GUID" line for ByzantineMountedHybrid (one "Mod has no sprite
  logo" warning for the folder is expected);
- `[HYBRID] loaded version=0.1.4`, the `[HYBRID] controller coexistence:` line,
  `[HYBRID] controller-installed version=0.1.4 ...` and
  `[HYBRID] Border Rider exact identity owner ready`;
- none of `conflict at RVA`, `[HYBRID] startup inactive` or
  `[HYBRID] failed closed`.

Then the four in-game steps of the 0.1.2 trial below. They were never
exercised, because 0.1.2 did not start.

### Exact rollback (0.1.4 to 0.1.2)

Run only with the game closed and the normal shared installation gates (add
`--dry-run` first). It restores the 0.1.2 DLL and info.json from the archive
above; 0.1.2 does not start on SE 2.14.x.

```powershell
py -3 tools/abi/rollback_abi_migration.py --receipt runtime/abi/receipts/20261011-224322.json
```

## 0.1.2 (installed 2026-10-09, superseded by 0.1.4)

State then: **INSTALLED, author acceptance pending**, October9, 2026. It never
started on SE 2.14.x (see 0.1.4 above).

The R138 package had no melee-first controller. This companion now routes an
explicit reachable unit/building attack into native mounted pursuit and contact
combat; inaccessible wall targets retain bows. Nearby automatic pursuit requires
defensive/aggressive stance. Exact saved Border Rider identity is required;
stock Horse Archers are excluded. No extra strike, damage or sound is emitted.

- Runtime source: `1dda34a43fc9f5353eb47f3d81c4c194d59290c3`.
- Metadata source: `582870fb76fd7772b2266af7ba159ef144f4e68b`.
- DLL SHA256: `C0E415C6A0F79CDD3AE6F9E24F6559BAC8FDD2CFAE8A26BBB7D35066D7603C2E`.
- Added files: `BepInEx/plugins/ByzantineMountedHybrid/ByzantineMountedHybrid.dll`
  and `info.json`. Enabled by default; no prior disabled configuration existed.
- Committed release build: zero warnings/errors. Committed native/lifecycle
  harness:100 PASS. [Independent review](review_20261009/independent-review-0.1.2.md).
- Fresh official SE currency:2.14.1, exact build/deployment hashes preserved.
- Whole install:26 assemblies, zero broken/errors; five existing warnings.
- 4,438 unrelated plugin/config files preserved by the guarded transaction;
  77 dependency hashes independently rechecked. Game closed, shared lock held,
  no game/Steam/desktop launch or input.

[Transaction receipt](evidence/installed-2026-10-09.json) and
[review/dependency/ABI gate receipt](evidence/author-trial-2026-10-09.json).

### Author's next test

1. Order a Border Rider to attack a ground enemy from a distance. It should
   pursue into lance combat. Repeat against a reachable building.
2. Order an enemy on an inaccessible wall. It should shoot instead of charging
   the wall. Verify ordinary travel still allows passive shooting.
3. Compare nearby enemies under Hold, Defensive and Aggressive: only the latter
   two should cause automatic pursuit. Cancel pursuit with a replacement order.
4. Check a stock Horse Archer, then save/load a pursuing Border Rider.

Real path traversal, crowded gates, moving targets, live contact damage, full
multi-mod gameplay and sprite presentation are not established by the fixtures.
The author launches; collect existing logs afterward without desktop input.
Look for loaded/controller-installed/exact-owner-ready and observed melee state
separately. A missing observation is unknown, not a passing gameplay result.
U-BOR-05 stays open until the author's distinct verdicts are recorded.

### Exact rollback (0.1.2 to no hybrid)

The original state had neither added file. The committed rollback tool moves
both candidate files outside plugin scanning, verifies protected files and the
whole native ABI, and journals the change. Nothing is recursively deleted.
With 0.1.4 installed, roll back 0.1.4 first (above). Then use the preserved
original transaction receipt in the game's archive:

```powershell
python tools/abi/rollback_abi_migration.py --receipt "C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/BepInEx/plugins_archive/abi-migration-20261009-204222/receipt.json"
```

Run only with the game closed and the normal shared installation gates.
