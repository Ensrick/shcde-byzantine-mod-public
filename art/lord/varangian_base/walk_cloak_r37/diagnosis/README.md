# R37 cape weight diagnosis

Author report: **“The cape is too bouncy, lacks weight.”** This is a read-only
analysis of the exact rejected R36 native recording, separate from the new
R37 damping trial. No native sample, source scene, body, garment fitting,
production builder, renderer, shared document, or game install was changed.

## Measured baseline

The complete protected `spine_03` transform is removed at every actual frame,
then the cloth is expressed in frame-0 world axes. The resulting attachment
residual is 0.000129 mm, demonstrating removal of the rigid torso motion. Other
actual deformation, contact and body forcing remain. Derivatives use genuine
sequential interior samples at 60 fps, without the cycle boundary.

For the displayed native 600–720 cycle, per-vertex median peak-to-peak motion is:

| Region | Vertical | Fore/aft |
| --- | ---: | ---: |
| Shoulder, rows 1–16 | 30.8 mm | 21.7 mm |
| Upper mantle, rows 0–36 | 41.3 mm | 26.5 mm |
| Lower cape, rows 37–59 | 65.6 mm | 56.5 mm |
| Hem, rows 55–59 | 73.3 mm | 91.7 mm |

The hem centroid moves through 62.6 mm vertically and 64.2 mm fore/aft. After
an **analysis-only** linear detrend, per-vertex median hem excursions remain
78.3/86.4 mm, so the visible motion is not explained only by progressive drift.
No trend subtraction is applied to an asset. The preceding 480–600 cycle also
has substantial hem excursions, 76.7/80.2 mm.

Over actual frames 240–720, lower/hem aggregate motion power peaks near 1 Hz;
less than 0.7% of vertical power lies above 3 Hz. These are finite-window
descriptors, not an identified natural frequency. The main measured motion is
broad bobbing/flutter rather than only high-frequency numerical chatter. The
author's visual rejection determines quality; the measurements do not prove a
particular damping coefficient is the cause or establish realistic fabric.

The separate co-moving wrap still measures 169.464 mm maximum/32.075 mm RMS,
equivalent to a 10.168 m/s instantaneous reset at 60 fps. It is **excluded** from
all interior speed and acceleration calculations and must stay open separately.
Actual consecutive co-moving samples in the displayed cycle have 0.134 m/s
median, 0.335 m/s p95 and 1.571 m/s maximum speed.

## Mass layout finding

Blender's mass setting is per vertex. The current aggregate coefficient is
2.6825 kg across 4380 vertices, but the refined grid is not uniform in surface
area. Allocating one third of each fitted rest triangle's area to its vertices:

| Region | Vertices | Allocated rest area | Vertex mass sum | Equivalent ratio |
| --- | ---: | ---: | ---: | ---: |
| Upper rows 0–36 | 2701 | 0.2429 m² | 1.6542 kg | 6.8094 kg/m² |
| Lower rows 37–59 | 1679 | 0.8769 m² | 1.0283 kg | 1.1726 kg/m² |

The upper/lower ratio is **5.81×**. This supersedes an early 6.4× estimate made
by assigning whole triangles on the row-36 boundary. These are uncalibrated
solver coefficients divided by rest area, not measured garment density. The
nonuniform allocation is reproducible, but its causal contribution to bounce
is **not tested**. Do not change the mesh or distribution during the first
damping trial; that would introduce another variable and invalidate current
topology/contact evidence.

## Tuning proposal and current root trial

Current controls are structural stiffness 22, bending stiffness 0.006,
structural damping 3, bending damping 0.1, air damping 1, headwind 2 with no
noise, gravity 9.81 and the fixed sparse attachment/body collision profile.

The root is testing **structural damping 3→10 and bending damping 0.1→2** as
one disclosed combined visual tuning candidate. There is no hard source/API
reason to reject those values: Blender 4.4 permits structural damping up to 50
and bending damping up to 1000. This changes dissipation without changing
mantle stiffness, rest shape, mass or the required headwind. It cannot isolate
which of the two damping terms helps. Inspect for sticky or excessively slow
shoulder motion, not merely a smaller excursion number.

For causal isolation, a bending-damping-only 0.1→0.5 probe is a smaller first
step. If the combined trial fails, change one term at a time. A separate 1.5×
mass trial is possible, but mass alone is not a damping control and does not
guarantee less oscillation. Do not apply a complete preset, increase bending
stiffness until the mantle is rigid, remove the required headwind, increase air
drag indiscriminately, or filter the native samples. Every new saved candidate
still requires its original static/motion/contact and complete visual checks.

Primary source inspected:
[Blender 4.4 RNA cloth controls](https://github.com/blender/blender/blob/v4.4.0/source/blender/makesrna/intern/rna_cloth.cc)
and [per-vertex mass assignment](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc).
`PRIMARY_CONTROLS.json` records URL, source SHA and bounded matched excerpts;
two guessed solver source paths returned 404 and are recorded as failures,
not evidence. The official manual/API requests failed to fetch in this session.

## Evidence and reproduction

External evidence bank:
`D:/CodexArtWork/Lord_Cloak_Weight_R37/diagnosis_v1`.

| Evidence | SHA256 |
| --- | --- |
| `BOUNCE_METRICS.json` | `c9a647af0da9ed74405e18e4f0e5d4dd6cbd3ad8d0f0b116420b5b26a78ca66f` |
| Current comparison consumer self-test, `COMPARISON_SELF_TEST_v3.json` | `ccffc1780b6d97c53ded391fde2dd33ca9e25ff521da6ff32b784609d8b30abb` |

Run bundled Python with `-B`:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/walk_cloak_r37/diagnosis/measure_bounce.py FRESH_OUTPUT_DIRECTORY
```

For a separately frozen new native candidate:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/walk_cloak_r37/diagnosis/compare_native_candidate.py --candidate-root FRESH_NATIVE_DIRECTORY --expected-samples-sha ACTUAL_FROZEN_SHA256 --output FRESH_JSON_PATH
```

The comparison consumer checks the original source/input, grid, faces, fixed
oriented triangle signatures and exact binding arrays. It reports **all actual
samples**, the post-warmup samples, the native build's selected real cycle and
all completed actor-aligned seams separately. It does not choose another cycle,
smooth data, run Blender, write a native file or assert visual acceptance.

The complete R36-as-candidate self-test reproduces the baseline selected
measurements. A deliberately wrong input SHA rejects before creating the output
file. Source SHA checks remain enforced, and no frozen R36 file was modified.

Later primary-source/coherent-motion findings, the rejected strong-damping
control, and the frozen comparison consumer are in [MODE_FINDINGS.md](MODE_FINDINGS.md).
The separate air-only1.5 control is in [AIR_PROGRESS.md](AIR_PROGRESS.md).
