# Fast export measurements, 2026-11-02

**The under-45-minute complete export is not yet achieved.** No new candidate
has been installed. The stopped full export and its233/1504 completed poses,
source scenes, approved actions and appearances are preserved.

All native runs below used one hidden owned Blender4.4.0 child, GPU Cycles64
unless explicitly marked Eevee, two CPU cores, and a6GiB Windows Job commit
cap installed before asset imports. Host physical/system commit floors were
4GiB. GPU/driver allocations are outside the Job cap. Output verification is
separate from a successful child exit.

| Bounded native pilot | Elapsed seconds | Peak resident GiB | Peak Job commit GiB | Minimum host free GiB |
|---|---:|---:|---:|---:|
| Selected material inventory, no render | 105.45 | 2.348 | 2.467 | 10.908 |
| Measured PBR AOV calibration | 92.70 | 2.325 | 4.898 | 10.009 |
| Cycles/Eevee whole-actor comparison | 81.60 | 2.268 | 4.698 | 12.572 |
| Prepared references and case/facing batch | 123.74 | 2.184 | 4.589 | 9.111 |

The initial AOV worker failed before rendering on Blender's file-slot API;
its logs and source remain preserved. The corrected worker used explicit
socket names and passed the native run. None of these runs wrote a full bank.

## What is verified

- The view pilot wrote32CLY1 packets: lance_walk phases96/97, Bay and White,
  all eight directions, preserving the source scene/receipt/approval hashes.
  Source geometry/UVs/skin/material graphs/actions and original fists passed
  the native source guards; maximum snapshot error was0.
- The source preparation cache cold build took35.187s. Its second verified
  hit took9.594s, used exactly equal typed values/Matrix shapes and bits,
  did not rediscover scenes, and left Main scene identity unchanged.
- View-pilot construction took38.297s. End guards took16.421/17.235s.
  First pose snapshot/batch/write took0.391/2.547/0.031s; second took
  0.469/1.203/0.031s. Each batch rendered16case/facing views in one call,
  retaining the original64samples and2x intermediate resolution.
- Compact field reading retains28bytes/pixel instead of80 for the original
  expanded five-RGBA-array route. Real process/Job figures above include the
  renderer and other live allocations; array arithmetic alone is not a
  whole-process memory measurement.

## Quality and time gates still open

Actual measured diffuse/glossy passes reconstruct each original source image
within4.77e-7 scene-linear error. Reusing Bay lighting for White does not pass:
opaque native-body RGB differences reach20/255, p99=9. The conservative
classifier still refuses unsupported source closure graphs; no residual-based
shortcut has been promoted.

Default Eevee is also unqualified. Its one whole-actor cold render took16.125s
versus0.906s for Cycles, including shader compilation. Hot speed has not been
measured. Lighting, alpha and depth differ; matching sample counts do not prove
equivalent image quality.

The new view layout changes Monte Carlo film positions. Raw comparison of32
horse packets differs from the original in14fringe extents,2252occupied pixels,
and23958alpha values. The unchanged original's Bay/White tiles themselves
show1160occupancy and12022alpha differences over16pairs of identical horse
geometry in different film positions. This supports a sampling contribution,
but does not qualify the new layout. A matched-film control and original native
compositor comparisons remain required. The source guard proves snapshots
match the current prepared actor, not that every assembly matches the baseline.

The view worker's literal selected-case-linear full projection is not a useful
full-workload timing claim: horse components are much larger than most shield
components. The measured full baseline sampling still projects about4.4hours.
Batching, snapshot and buffer improvements alone have not established45minutes.
Native-scale/contact tests and exact shadow-union optimization are investigation
steps; no phases, directions, variants or approved source quality have been cut.

## Reproduction evidence

- `_work/cataphract-fast-export-20261102/inventory_20261102T235554Z`; launch source `664af8f35a`.
- `_work/cataphract-fast-export-20261102/aov_fixed_20261103T001657Z`; launch source `efcf0d14d40947a81289eeeeef4d353d187d4530`.
- `_work/cataphract-fast-export-20261102/eevee_20261103T002259Z`; launch source `ac83a76612656abf00309fd110d1393f40a6dcc7`.
- `_work/cataphract-fast-export-20261102/view_20261103T010707Z`; launch source `6008fbf3ae3aea3c9a8594cdd2d62a6348ca2f95`.
- `_work/cataphract-fast-export-20261102/root/results_record/VIEW1_PRESERVED.json`
  records stable SHA/lengths of the view run and initial comparison.
- `_work/cataphract-fast-export-20261102/view_fidelity_audit/` contains direct ZIP
  packet comparisons and original-repeat/cross-coat sampling diagnostics.

Installation remains pending full representation, precision, native team color,
complete coverage and time/RAM qualification. The installed game must then pass
its supported silent launch and scripted diagnostics before author GUI review.
