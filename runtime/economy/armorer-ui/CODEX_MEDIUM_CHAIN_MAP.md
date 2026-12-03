# Codex's Medium economy work: chain map (2026-12-03)

Audience: whoever continues the Medium migration onto APIShared NativeStorage (S-ARMOR-06). Written by
Claude (medium-b2b) at the hand-off of Codex's work (author, 2026-12-03). Everything below was read in
place, without modifying it. Postimage folders are under `shcde-framework-plan/.local/autonomous-20261130/`,
their run results under `.../cpu-runs/`. Do not delete anything there: several git stores in it borrow
objects through alternates (evidence/CODEX_PRESERVATION_2026-12-03.md).

## What everything builds on

All of Codex's Medium work starts from the S-ARMOR-06 dual path that is installed today: Armorer 0.2.6
(15a1e8d9) with the private economy in `ByzantineArmorerUI.dll`, the shared path in the satellite
`ByzantineArmorerUI.SharedStorage.dll`, and Goods 0.1.3 (b38670a2). The git branches fork at main
057c0c73, which contains 0.2.6. Codex kept the split: every later candidate checks that the main DLL
references no APIShared assembly and adds its new types to the satellite.

## Git branches (shcde-byzantine-mod, local only)

| Branch | Tip | Contents | State |
|---|---|---|---|
| codex/medium-shared-storage-migration | 5bfa62b7 (11-26) | shared-only store, no private path | superseded by S-ARMOR-06 (0.2.6); historical |
| codex/medium-reader-save-floor-20261202 | ba79cb77 | private reader keeps a too-new APSV record (reader > 2) instead of overwriting it | the save fix; in the rollout |
| codex/medium-goods-result-session-20261202 | af80a3ec | Goods keeps the completed mission's local player slot for score counters | the save fix; in the rollout |
| codex/medium-goods-reader-compat-20261202 | bb490a75 (on af80a3ec) | Goods pins Codex's private 0.2.6 reader build 2dd2c25b | in the rollout; the pin is replaced by the 0.2.7 hash |
| codex/medium-reader-rollout-20261202 | a53823a5 (merge of ba79cb77 + bb490a75) | the save-fix rollout | rebased onto main as Armorer 0.2.7 + Goods 0.1.4 (step 2); the branch built new bytes under the unchanged 0.2.6/0.1.3 |
| codex/medium-protected-armory-20261202 | 09edd35f (on ba79cb77) | `MediumSharedStore.Retirement.cs` in the satellite behind an opt-in build flag: protected archive selection, retirement of the private owner | base of the protected line |
| codex/medium-prepare-shared-handoff-20261203 | e754e745 (on 09edd35f) | drained 2/2 source readable through the opt-in path; provider allocations staged as detached private racks | tip of the protected line; parked (step 3 branch forks here) |

## Postimage lines (not committed by Codex)

1. **Retirement and publication (12-02 00:58 to 03:50).** medium-state-publication-prerequisite-1 (APIShared
   PR145 retirement registry) -> medium-retired-private-second-save-source-1 -> -2 ->
   medium-production-retirement-adapter-source-1 -> medium-production-retirement-adapter-build-source-1 (main,
   default satellite and opt-in satellite against staged SE 2.15). Runs: retirement-cutover-failure-1/-2 fail,
   -3 passes; adapter ABI runs pass. Folded into the git line above (09edd35f, e754e745).
2. **Public Armory facade, then protected carrier (12-02 06:46 to 10:49).** archive-selector -> lifetime ->
   stock-read -> actor-detachment -> removal-consumer -> protected-startup-gate -> carrier-transaction
   (Test-ProtectedCarrierInMemory.ps1) -> carrier-dispatch -> **carrier-original-binding** (PATCH.diff on
   `MediumSharedStore.Retirement.cs`, `MediumEconomy.cs`, new `ProtectedCarrierOriginal.cs`). Each step's
   SOURCE_FREEZE names the previous one as its base. Pinned to the draft heads of APIShared #158 (4fbf3b09)
   and #159 (1fd5452f), both since merged into develop. original-binding supersedes transaction and dispatch.
3. **Incumbent drain (12-02 11:05 to 11:33), independent of 1 and 2.** medium-incumbent-production-drain-source-1
   (PATCH.diff on main 057c0c73: an ArmorerSelection setting that drains Medium production inside the private
   owner; MediumChecks 4,972) and medium-drained-checkpoint-reader-source-1 (`Inspect-MediumDrainSave.ps1`, a
   14-case save verifier that proves a `.sav` has no Forging, Ready or Carrying batch before a cutover).
4. **Protected cutover on e754 (12-03 05:54 to 09:38).** dormant-e754-provider81102 (e754e745 against APIShared
   81102a1) -> one-carrier-projected-save -> retirement-final-witness; incumbent-checkpoint-owner;
   protected-startup-composition -> carrier-admission (run -1 fails, -2 passes) -> carrier-index-integrated
   (absorbs carrier-original-binding from line 2) -> carrier-receipt -> carrier-entry -> worker-prepare ->
   **protected-cutover** (run medium-protected-cutover-20261203-1 PASS: six archive cases plus the compiled
   e754 Plugin with and without the opt-in symbol, main DLL still without APIShared) -> protected-single-build
   (-1 fails, -2 passes) -> **protected-fresh-map** (run medium-protected-fresh-map-20261203-2 PASS: red
   reproduces the refusal on a fresh map; green needs a new optional APIShared loaded-map binding; plus the
   PENDING_IMPORT_HANDOFF.md provider proposal). The newest state of the protected line. It needs
   NativeStorageArmoryCapacity, #159's removal receipts and the loaded-map binding in an APIShared release.
5. **Market lease (12-03 10:14), separate.** medium-market-lease-adoption-20261203-1: main 58cce735 (the
   installed 0.2.6 layout, Armorer source equal to 057c0c73) plus a `MediumSharedMarket`/`NativeMarketCommands`
   satellite adoption of APIShared #188 (a34b7f10). Run medium-market-lease-net481-20261203-1 PASS (the existing
   armorer-ui suites, lease command checks, probe against 0.85.0, isolation 7). It does not depend on lines
   2 to 4.

## What supersedes what

- 0.2.6 (S-ARMOR-06) supersedes codex/medium-shared-storage-migration.
- The rollout a53823a5 is superseded by Armorer 0.2.7 + Goods 0.1.4 (the same three fixes, new versions,
  new pin).
- carrier-original-binding supersedes carrier-transaction and carrier-dispatch, and is itself absorbed into
  line 4. protected-fresh-map is the current tip of the protected cutover, and e754e745 is its git base.
- The drain (line 3) and the market lease (line 5) are not superseded by anything. The drain is the
  precondition the protected cutover needs before switching a running economy. The lease can ship once an
  APIShared release contains #188.

## Status (2026-12-03)

- Staged, not installed: Armorer 0.2.7 (37cd7904) + Goods 0.1.4 (3d7c1f53), the save fixes only (they work
  on APIShared 0.73.4); bundle `_work/medium-b2b-20261203/stage-0.2.7-0.1.4`.
- Preserved: branch `claude/medium-drain-carrier-preserve` (f7c4d2e8, local only) off e754e745 with the
  drain patch, the drain save verifier (tools/medium/) and the carrier original-binding postimage
  (tools/medium/protected-carrier/), APIShared pins repointed to develop ed0c11c. Results: drain 4,972;
  carrier transaction 443 and original binding 1,018 on ed0c11c (same as on the draft pins); verifier
  14/14 on SE 2.15.0 and 2.14.6 after one fix: it read APIShared's reader-3 storage record through the 0.2.7
  floor, so the branch adds `MediumArchive.TryReadEntries(data, readerVersion, ...)`. Land that overload
  with the verifier. The controller checks need their APIShared boundary updated for ed0c11c internals.
- Parked until an APIShared release: lines 2, 4 and 5 (NativeStorageArmoryCapacity, #159 removal receipts,
  the loaded-map binding, #188).
