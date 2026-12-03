# Changelog

## 0.1.4 (2026-12-03)

PROPOSED: staged, not installed. Codex's fixes of the branches codex/medium-goods-result-session-20261202
(af80a3ec) and codex/medium-goods-reader-compat-20261202 (bb490a75's check only), rebased onto main; the
rollout a53823a5 had built them under the unchanged version 0.1.3.

- Keep Medium Armor score counters attached to the completed mission's local player slot after teardown.
  The next mission resets the slot and counters. A controlled managed fixture checks a slot change after
  unload and the next map without a saved payload. Live score-screen acceptance remains pending.
- Pin ByzantineArmorerUI 0.2.7 (`c1c5b483...`, built from 37cd7904) beside 0.2.4.1, 0.2.5 and the installed
  0.2.6, so either install order works. Codex's pin of his private 0.2.6 reader build (2dd2c25b, never
  installed) is not taken. GoodsChecks also proves that a staged Armorer is refused when only the
  installed build's hash is allowed.

## 0.1.3 (2026-11-27)

PROPOSED: staged, not installed. The installed 0.1.2 source (c0d69a1f) plus one more exact Armorer pin:
ByzantineArmorerUI 0.2.6 (`1248ea94...`, built from 15a1e8d9; shared-storage dual path, private mode
unchanged). The Armorer members this plugin reads (MediumEconomy.Frame Batch/Completed/Picked, MediumBatch
Phase/Yield/Carried/Workshop, UpdateWorker, OnAdd, IsTradeAvailable, Trade, ConsumeReserved) are unchanged;
0.2.4.1 and 0.2.5 stay accepted, so either install order works. No policy, save, UI or counter change.

## 0.1.2 (offline qualified, not installed)

Medium goods UI polling observes the game-published MainViewModel instead of
calling its lazy singleton getter. The reader validates its private-field
contract before hooks attach, waits for publication and reads replacements
without retaining the prior VM. Native All/None forwards once and uses its
provided view model. Trade policy, accounting, persistence and art are unchanged.

The existing GoodsChecks build and 113 assertions pass with explicit managed
VM/native-worker test boundaries. Actual shipped publication metadata is checked;
GoodsPanel/AllNone native UI behavior and startup impact remain unverified.
One committed production build against staged official SE 2.14.3 passes with
zero warnings/errors. Candidate ABI has zero errors/warnings; the proposed
32-plugin selection has zero errors and 15 retained warnings. The separate
two-file package and compiled version/readiness wiring are verified (closed
receipt c3588f5c); no target code was executed. Current installation remains
0.1.1. Version approval, current coordinated selection, locked deployment and
silent installed launch must precede author testing. No stock NRE or original
startup-stall cause/fix is claimed.

## 0.1.1 (2026-10-11)

INSTALLED 2026-10-11 22:41 through install.ps1, author verdict pending (ISSUES.md
FWP-D1-02; receipt runtime/abi/receipts/20261011-224110.json, replaced 0.1.0). Built from a
commit and reviewed.
0.1.0 never started on SE 2.14.1: it hashed `typeof(MainViewModel).Assembly.Location`,
which is empty: Assembly-CSharp is loaded from memory because SE's KillSwitch preloader
targets it; its Patch body is empty (SE v2.14.1
src/SHCDESE.KillSwitch.Preloader/KillSwitchPatcher.cs:16, :160) [BepInEx load-from-memory
detail unverified] ("Medium goods startup failed; candidate hooks rolled back: System.ArgumentException:
Path is empty", live log 2026-10-11 20:48, line 948). It now hashes the game's file on
disk, `Path.Combine(BepInEx.Paths.ManagedPath, "Assembly-CSharp.dll")`, against the
unchanged pin `bc8b6a39...`; the file on disk matches it. The fail-closed rollback is
unchanged: a changed or unreadable dependency still refuses before any hook attaches.

- The Armorer pin accepts exactly two audited builds: 0.2.4.1 (`6da4346c...`, installed)
  and 0.2.5 (`be1de023...`, FWP-D1-02, built from 1d70ac2a). Both pass the same private
  member contract, so the two plugins can be installed in either order.
- info.json gains `"GUID": "ByzantineMediumGoods"` (the BepInEx GUID). Without it SE
  refused to register the folder ("declares no GUID in its info.json", GameAssetModManager
  at v2.14.1 lines 449-451) and the lobby check listed the plugin as an undeclared gameplay
  mod (GameNetworkAPI lines 302-311).
- `"NetworkMode": 0` (Clientside), declared explicitly: nothing in this plugin changes
  simulation in multiplayer. Trading policy returns false and the setter throws outside
  singleplayer, the Armorer's own trade entry refuses multiplayer, and the remaining hooks
  forward to the native or Armorer method exactly once and only add to this plugin's own
  counters.
- `prepare.py` writes `replaces` for files already installed, as `install_abi_migration.py`
  requires for an upgrade. `checks/GoodsChecks.exe <game> [armorer.dll...]` also verifies the
  contract against staged Armorer builds.

## 0.1.0 (2026-10-08)

PROPOSED for issue58. Add a native-style Medium entry to the scenario traded-goods
matrix and its All/None commands. Persist independent trade policy in maps and
saves, enforce it at market availability and transaction boundaries, and record
produced/bought/sold/equipped counters in the existing Medium economy. Display
local-player counters on current mission/skirmish result screens. Preserve final
results through duplicate unload notifications and clear them before another map.

No native inventory extension, Heavy/Leather alias, native score-weight change,
historical score backfill, or change to production/recruitment from trade policy.
Full game-surface audit and author acceptance remain open.
