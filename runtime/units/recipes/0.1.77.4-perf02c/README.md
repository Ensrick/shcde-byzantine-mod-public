# PERF-02c: frame-phase rows (Units 0.1.77.4 / Preview 0.1.18.5) and Heraldry standing warm (0.1.7.2)

Lead-directed (2026-11-27), after the PERF-02b attribution: (1) instrument the unlogged time before our first
art-phase row in the failing windows (add rows, do not guess); (2) the ByzantineTeamHeraldry standing header reads
(73.6 ms in run-20261127-144633 #35): cache or move off the Unity thread. Offline estimate; one bundle with the
CataphractTest re-binding.

Status: **staged, not installed**. Bundle `_work/perf02c-20261127/bundle` ([`new-files.json`](new-files.json)),
eight rows, `replaces` = the installed PERF-02b set (Units 0.1.77.3, Preview 0.1.18.4, CataphractTest 0.1.1.3) and
the installed Heraldry 0.1.7.1:

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineTeamHeraldry | 0.1.7.2 | `claude/heraldry-01072-standing-warm-20261127` `e329a695` | installed 0.1.7.1 `4dc56a85` | `220EB25C...` | `8BD29A77...` |
| ByzantineUnits | 0.1.77.4 | `claude/units-01774-perf02c-20261127` `2b266fc9` | 0.1.77.3 `a42568ad` | `42FE5134...` | `28E13B34...` |
| ByzantinePreview | 0.1.18.5 | `claude/preview-01185-perf02c-20261127` `9f9da025` | 0.1.18.4 `897e3210` | `84422C6C...` | `B7B062C2...` |
| ByzantineCataphractTest | 0.1.1.4 | `claude/cataphract-01114-units-binding-20261127` `ebb72a5d` | 0.1.1.3 `d5d505bd` | `28907BEF...` | `1701756F...` |

Not carried forward: Preview 0.1.19, Units 0.1.78/0.1.79, and main's uninstalled Heraldry 0.1.8 line (f3e261f0,
42be2db5, 15950157): each must carry these changes later.

## (1) Frame-phase rows (diagnostics only)

`runtime/startup-art-20261012/FramePhases.cs` (new, compiled into Units and Preview) writes one line per phase that
took **2 ms or more** (GC rows whenever a count moved), so ordinary frames add nothing:

```text
BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=<phase start> event=frame-phase stage=<stage> frame=<n> elapsed_ms=<ms> [detail]
```

| Stage | Plugin | What it times |
|---|---|---|
| `driver-panel`, `driver-refresh`, `driver-ticks`, `driver-late` | Units | the per-frame driver: editor panel, UnitSprites.Refresh (pump, repaints), armor orders and voices, late tick |
| `driver-menu`, `driver-refresh`, `driver-ticks` | Preview | menu/buttons/lords, SpriteSwap.Refresh, voices and spear audio |
| `hook-covered` | both | the frame's total SetBodySprite time after the covered-file check (Byzantine paints only), with the paint count; written at the next driver frame |
| `place-call`, `place-native` | both | an editor placement of our variant, and its native part (spawn plus our tag callbacks) |
| `gc` | Units | GC.CollectionCount(0/1/2) deltas and heap bytes, whenever a count moved since the last frame |

`hook-covered` includes any realization already logged as art rows inside it. [`attribute.py`](attribute.py) now
prints the frame-phase rows of each slow frame beside its art rows (not added to the art self time), and ends with
a gap report per failing placement-window frame: the time no art row covers, the pre-row time, the part the timed
frame-phase rows cover, the unexplained rest, and any GC or hook-covered rows of that frame. What remains
unexplained is outside the two plugins' Unity-thread code. [`test_attribute.py`](test_attribute.py) checks the
parsing and the gap arithmetic on a synthetic run (`py -3 test_attribute.py`).

## (2) Heraldry standing files read once in the background (0.1.7.2)

The Unity thread's standing realization reads each DDS header, then the verified bytes, of a page pair. In S1 the
header read cost 5 to 10 ms per file in run-141859 and up to 37 ms per file in run-144633 (#35: 73.6 ms for two
files), while the verified read right after took 0.3 ms: the cost is the file's first open, worse while the prefetch
workers read 16 MiB pages. After the standing registry loads (the first page realization, about 10 s before S1's
first placement), one below-normal background thread now reads every DDS file of the package (340 files, 22 MiB)
once and keeps nothing. The Unity thread's reads, checks and hashes are unchanged; they find the files already
opened and cached. One `standing-color-r4|warm|files=...|ms=...` console line reports it.

[`runtime/team-heraldry/recipes/0.1.7.2-standing-warm/warm-check`](../../../team-heraldry/recipes/0.1.7.2-standing-warm/README.md),
against the built DLL's real `StandingPreview.Warm` and fresh copies of 60 real standing files (two runs):

| Header read (open + 148 bytes) | Median | p90 | Sum of 60 |
|---|---:|---:|---:|
| fresh file, never opened | 4.3-5.1 ms | 5.3-6.3 ms | 268-312 ms |
| after `Warm` | 0.05-0.06 ms | 0.10-0.11 ms | 3.9-4.1 ms |

`Warm` itself: 60 files in about 290 ms on its own thread, so the full package takes about 1.6 s after load.

## Offline estimate ([`estimate.py`](estimate.py) `--warm-heraldry`)

Each slow frame cut into its measured segments as for PERF-02b, with each Heraldry header read at the warmed median.

| Run | Today | PERF-02b alone | PERF-02b + Heraldry warm | Still over 100 ms |
|---|---:|---:|---:|---|
| run-20261127-141859 | 182.3 | 92.8 | 92.8 | none |
| run-20261127-144633 | 186.1 | 104.4 | 102.1 | #30 Vanguard: 81.7 ms unlogged before our first row |

#35 drops from 108.3 to 15.4 ms and #34 from 124.4 to 73.2. The remaining risk is the unlogged pre-row time (#30
81.7 ms, #66 74.8 ms, #38 68.6 ms): the frame-phase rows of the next S1 attribute it.

## Checks

- Heraldry warm check 4/4 PASS twice (every file and byte read, a missing file counted, header reads after warm
  not slower). Heraldry control rebuild of 4dc56a85 reproduces the installed `8BD29A77` exactly; 0.1.7.2 built
  twice identical; ParityGate: only `Load`, the new warm members and the assembly attribute; AbiCheck PASS, 0
  warnings; no installed file pins the Heraldry hash; assembly identity 0.1.2.0 unchanged.
- Units 0.1.77.4 / Preview 0.1.18.5 built twice identical; ParityGate: only the driver lambdas/Awake/Start, the two
  hooks, the placement detours and the new `FramePhases`; AbiCheck PASS (pre-existing warnings only).
- CataphractTest 0.1.1.4 accepts 0.1.77.1 to 0.1.77.4 under its 0.1.77 pin; binding checks 26/26 twice (with
  0.1.77.3 and 0.1.77.1); lifecycle exit 0. The pin finder lists only its own DLL as a Units dependent.

Not established: installation, G0/S1 with this bundle, live frame times.
