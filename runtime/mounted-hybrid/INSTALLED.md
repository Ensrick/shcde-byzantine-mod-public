# MountedHybrid 0.1.2 author trial

State: **INSTALLED, author acceptance pending**, October9, 2026.
This is the combat-controller correction only. The Border Rider's failed R138
art bank, back-spear clearance and missing coat/shield variants remain open.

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

## Author's next test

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

## Exact rollback

The original state had neither added file. The committed rollback tool moves
both candidate files outside plugin scanning, verifies protected files and the
whole native ABI, and journals the change. Nothing is recursively deleted.
Use the preserved original transaction receipt in the game's archive:

```powershell
python tools/abi/rollback_abi_migration.py --receipt "C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/BepInEx/plugins_archive/abi-migration-20261009-204222/receipt.json"
```

Run only with the game closed and the normal shared installation gates.

