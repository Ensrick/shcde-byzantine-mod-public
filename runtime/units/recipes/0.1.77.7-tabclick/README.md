# Units 0.1.77.7: editor tab click rows (PERF-02 frame 5627)

Lead-directed (2026-11-27) after S1 run-20261127-172740: frame 5627 took 243.1 ms when the S1 harness clicked the
Byzantine editor tab, with only 8.9 ms of logged Byzantine rows (Preview driver-menu 4.5, hook-covered 4.4). The
handler (`EditorPanel.OnByzantineClick`) is ours but had no frame-phase row; it calls the game's sub-mode change, tab
report and `hud.SetupNewBuildScreen(20)`. Record: `../0.1.77.6-perf02e/README.md` ("PERF-02e result").

Status: **installed** 2026-11-27 (receipt `runtime/abi/receipts/20261127-174318.json`); S1 run-20261128-094538 and -094844 PASS with the stock-tab
baseline, see `../0.1.77.6-perf02e/README.md`. Bundle `_work/perf02-tabclick-20261127/bundle` ([`new-files.json`](new-files.json)),
four rows, `replaces` = the installed PERF-02e set; Preview 0.1.18.7 and Heraldry 0.1.7.2 stay:

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.7 | `claude/units-01777-tabclick-20261127` `b423a36e` | 0.1.77.6 `531e14a9` | `85BDCCDA...` | `3597DEEE...` |
| ByzantineCataphractTest | 0.1.1.7 | `claude/cataphract-01117-units-binding-20261127` `635ab2ac` | 0.1.1.6 `696897f8` | `0DAE5BBD...` | `B69EB308...` |

## Rows

- `stage=tab-click detail tab=byzantine`: the whole Byzantine tab handler (`OnByzantineClick`).
- `stage=tab-native detail tab=byzantine`: inside it, the game's calls only: `vm.SubMode = 51`,
  `EditorDirector.reportSubModeTabChange(51)` and `hud.SetupNewBuildScreen(20)`. tab-click minus tab-native is ours
  (stock-tab unchecking, the quiet page transition, `EditorPanel.Update`).
- `stage=tab-click detail tab=stock`: our handler on the stock troop tabs (`OnStockTabClick`). The game's own handler
  for that tab is not ours to time, so the stock baseline is the S1 frame time of a stock tab click (requested from
  stress-harness).
- Like every timed frame-phase row: written only at 2 ms or more, with `alloc_bytes` (or `gc`), `frame` = the frame
  the handler ran in. No behaviour change.

## Checks

- Units built twice: byte-identical. ParityGate against 0.1.77.6: only `EditorPanel.OnByzantineClick`, the new
  `EditorPanel.ByzantineClick`, `EditorPanel.OnStockTabClick`, the version members and the four new strings. AbiCheck
  PASS (pre-existing warnings only). First-use checks 38/38 against 0.1.77.7 with the installed Preview 0.1.18.7
  ([`first-use-checks-output.txt`](first-use-checks-output.txt)).
- CataphractTest 0.1.1.7 accepts 0.1.77.1 to 0.1.77.7 under its 0.1.77 pin; binding checks 26/26 twice
  (`../../../cataphract-test/units-binding-0.1.77.1/checks-output-0.1.1.7*.txt`); lifecycle exit 0 x8
  (`lifecycle-regression-0.1.1.7.txt`); AbiCheck PASS. The pin finder lists only its own DLL as a Units dependent
  ([`dependency-pins.txt`](dependency-pins.txt)).

Not established: installation, G0/S1 with this bundle, the split of frame 5627 in a live run.
