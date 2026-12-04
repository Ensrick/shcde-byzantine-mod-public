# Codex fold: Units 0.1.77.10, Preview 0.1.18.12, CataphractTest 0.1.1.11 (2026-12-03, installed 18:07, receipt 20261203-180731)

Lead-directed (claim CODEX-FOLD-20261203): fold the candidates an audit found on Codex's local branches into the
installed lines, each reviewed and tested. Built from commits only (the main tree holds another session's uncommitted
Units edits). Staged by Claude startup-perf; the lead installs and runs the launch checks.

| Plugin | Version | Source commit (branch) | DLL SHA-256 | Replaces (installed) |
|---|---|---|---|---|
| ByzantineUnits | 0.1.77.10 | `a647ec09` (`claude/units-017710-codex-fold-20261203`) | `0B9AC789...` | 0.1.77.9 `993CDCF6` |
| ByzantinePreview | 0.1.18.12 | `1de5abb0` (`claude/preview-011812-codex-fold-20261203`) | `8DA4C5B2...` | 0.1.18.11 `89E86DFF` (receipt 20261203-173531) |
| ByzantineCataphractTest | 0.1.1.11 | `d86ac3c2` (`claude/cataphract-011111-codex-fold-20261203`) | `32B94A2F...` | 0.1.1.10 `FABAA886` |

Bundle: `_work/codex-fold-20261203/bundle` (6 rows, [`new-files.json`](new-files.json); `replaces` read from the
installed files). Each DLL built twice, byte-identical. The pin finder lists only CataphractTest as a Units dependent
([`dependency-pins.txt`](dependency-pins.txt)); 0.1.1.11 requalifies against the new Units in this bundle. The
installer `--dry-run` refused at staging only because the game was running (the lead's S1 run); it wrote nothing.

## What was folded in

Picks keep Codex's author and message plus a cherry-pick note (index-free `git merge-tree`, no shared index use).

**Units** (on 0.1.77.9 `289770db`):

| Codex commit | Pick | Notes |
|---|---|---|
| fb39feac4 shared selection HUD behind the flag | `ebbdead2` | clean |
| 492e31245 clear missing legacy archives after world start | `bd545c7f` | `UnitPlacement.Dispose`: kept our `sharedTick` dispose, then Codex's `#if` archive dispose |
| b7d6fe321 opt in to shared troop groups | `1ddd237b` | `EditorPanel` keeps our `editorWasOpen` and Codex's icon loader; driver runs Codex's HUD completion block before our `FramePhases` frame start |
| 0a035b217 Preview-owned troops in the shared HUD (Units part) | `1f6f8023` | clean |
| editor-ghost pump (editor-ghost-pump-source-1), #63 diagnostic (vanguard-resolved-sprite-assignment-source-1) | `b17f0f6c` | by hand, see below; also the Vanguard page 1 prefetch and the version |
| main's c112a6c13 identity history by bytes (builds #68, Astra) | `694d7bfc` | landed on main without a version bump "for the plugin owner's next Units build"; README: both new sections kept |

**Preview** (on 0.1.18.11 `693de15f`): 817459f3b Hoplite metadata reuse and narrower cursor prefetch (`a7912bbc`;
`SpriteSwap` keeps our editor-open warm and catch tail, then Codex's `PrefetchHopliteGhost`), then by hand
(`0d7f4d57`): the Preview part of 0a035b217 (`HasSelectionTag` in both placements, `PreviewPlugin.TroopSelection.cs`,
`partial`), the ghost pump, the version.

**CataphractTest** (on 0.1.1.10 `44bdd559`): 737bf99a7 trim snapshot on demand, made on 0.1.1.7 and ported onto
0.1.1.8's deferred pages (`1351a0ef`: the byte total and the eviction keep the pending-page accounting; the active set
keeps each binding's pending action). Codex's own `WarmTrimDemand` check then failed on the port: 0.1.1.8's LINQ `Sum`
boxes the dictionary enumerator every warm frame. `85b5aa75` makes both totals plain checked loops (`ArtBank`,
`CatDdsBank.PendingBytes`), after which 8192 warm calls allocate 0 bytes (eager path 2,228,224). `d92ad603` +
`d86ac3c2`: version, and `UnitsBridge` accepts Units 0.1.77.1 to 0.1.77.10 (`0b9ac789`) under the unchanged file pin.

## Behaviour of each change

- **Both #64 HUD routes are default off.** `Hud.DistinctTroopGroups` (new config entry, default `false`): while false,
  `sharedHudStartup` stays null and the driver tests one null per frame. The compile-time
  `EnableExperimentalSelectionBar` route (needs APIShared 0.84 with #172/#173 and ByzantineSdk 1.0.0) is compiled
  out: ParityGate lists no `SelectionHud*` type and no new assembly reference ([`parity-summary.txt`](parity-summary.txt)).
  Preview's `GetTroopSelectionMatcher` is only called by Units with the config switched on. Not tested switched on.
- **#63 diagnostic:** the same sprite is assigned as before (`SpriteArtwork.Resolve(renderer.color, frame.Sprite)`);
  only the Vanguard route record now compares against that assigned sprite instead of `frame.Sprite`.
- **Vanguard page 1 prefetch:** `firstUsePages["byzantine:vanguard"]` = `{0, 1}`. Page 1 (alert idle) gave four of the
  five Unity-thread page reads of cold S1 run-20261203-155841 and both reads of read-delay #38; it is now read on the
  prefetch workers when a Vanguard is armed or placed and uploaded in a later frame.
- **Ghost pump vs the editor-open ghost warm** (the comparison asked for): complementary, neither replaces the other.
  The warm (Units 0.1.77.8 / Preview 0.1.18.8) reads the ghost pages' files on a lowest-priority thread when the editor
  opens, so a cold disk read leaves the frame. Codex's pump change (QUALIFICATION.json: S1 frame 6265, 109.9 ms, the
  refresh realized a prefetched Vanguard page4 in a 42.8 ms first-use step) keeps the one-per-frame upload off the
  tab-click frame: a page queued by `PrefetchFrame` is not advanced by the pump on that frame; a draw, an urgent request
  or `EnqueueFirst` clears the mark, and direct ghost draws stay synchronous. Codex's 28-check fixture, run against our
  `DeferredArt` (one no-op stub added for `ApplyReadDelay`): unpatched control fails `SAME_FRAME_GHOST_PUMP_UPLOADED`,
  candidate passes 28 ([`ghost-pump-checks.txt`](ghost-pump-checks.txt)).
- **817459f3b** also adds raw clock and thread endpoints to art rows (`clock_domain`, `clock_frequency`,
  `start_timestamp`, `end_timestamp`, `start_thread_id`, `end_thread_id`), in Units and Preview (shared `ArtEvidence`;
  CataphractTest keeps its own copy without them). Row parsers must accept the extra fields.
- **#68:** the identity history is bounded by one 8 MiB serialized budget across Add, Save and Load; a new row over the
  budget is refused before mutation.

## Not folded

- **FrameSpec reuse 9ff2755 + 99172531:** imported at `refs/preserve/codex/a20261130/preview-frame-spec-private-135/`;
  `evidence/CODEX_PRESERVATION_2026-12-03.md` was not present at staging, so they wait as instructed. Reviewed
  (`DeferredArt.Create` copies every field into its own descriptor and keeps no reference) and picked as `21078f68`
  (applied inside 817459f3b's `RegisterFrames`) + `7a5f5841`, parked on `claude/preview-framespec-picks-for-011813`. A
  test build differed from this Preview only in `RegisterFrames`' body (the csproj item change leaves the DLL
  unchanged); it was deleted so no second 0.1.18.12 exists. They ride Preview 0.1.18.13.
- **398ce0477:** the same trim change made on the main base (057c0c73e); its `src` part is covered by the port, its
  `full-variants-v1/Plugin.cs` part is not in the shipped DLL (`CataphractTest.csproj` compiles `src\*.cs` only).
- **165297d4f** shadow-decode reuse: only `full-variants-v1` and its shared-cache checks, not compiled into the shipped
  CataphractTest; it belongs with the 0.2.0 full-variants candidate.
- **6413fca09:** admits Codex's HUD Units build `904c9b93`, never staged or installed; superseded by 0.1.1.11
  admitting `0b9ac789`.
- **85a6eb6c1** (`action_export.py` prefix folder resolution): tool only, landed on main with this record; not run
  (the Cataphract export resource hold stays in force).

## Checks ([`checks-output.txt`](checks-output.txt))

- AbiCheck `--native` PASS for all three; warnings only the pre-existing ones (Units 2 Fire Siphoner, Preview 1 Hoplite
  audio guard, Cat 0).
- ParityGate against the installed builds ([`parity-summary.txt`](parity-summary.txt)). Cat's `ByzantineUnits`
  reference version moves 0.1.77.8 to 0.1.77.9 because it compiles against the installed Units, as before.
- first-use checks 43/43 (with both final DLLs); engine-read checks; prefetch checks 27/27 (both); Preview
  spear-audio-checks PASS (PRV-05 carried); UnitsChecks `--identities-only` (16 + 5) and `--vanguard-route-logs-only`
  (18) PASS. `startup-art-20261012/tests/CoreChecks` no longer builds (stale stubs, unchanged since 2026-10-12): not a
  gate here.
- CataphractTest: BindingChecks 26/26 twice (`--new` 0.1.77.10, `--also` 0.1.77.9 and 0.1.77.1); lifecycle
  `build_check.py` exit 0 x8 ([`cat-lifecycle.txt`](cat-lifecycle.txt)); dds-checks complete including
  `WarmTrimDemand` ([`cat-dds-checks-RESULT.json`](cat-dds-checks-RESULT.json)).

Not established: installation, G0/S1 with this bundle, the frame-time effect of the page 1 prefetch and the pump, the
HUD routes switched on, visual correctness in play.
