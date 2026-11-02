# Blender-to-game delivery budget

Author requirement, 2026-11-02: "I want the process to take under 45 minutes to
get graphics from Blender into the game. If it doesn't, we have an issue. A big
one." Also: "It shouldn't take a massive chunk of ram for days on end."

This is the export acceptance target, not an achieved result. Preserve all
approved animation phases, facings, equipment, appearances, team colors and
visual quality. A larger RAM admission threshold is not an export optimization.

## Current state

The author paused heavy work to examine the architecture. The owned controller
was stopped through its own run STOP; state OWNED_STOP_OR_72H and writer-lock
release were observed. No foreign process was stopped. Completed work remains:
mace_walk128/128 closed, lance_walk103/128 partial, mace_rest2/72 partial:
233/1504 poses. Existing sources, banks, receipts and quality proofs are retained.

Latest controller pointer:
`_work/cataphract-speed-audit-20261029/root/FULL_LAUNCH6.json`.
Requirement/pause evidence:
`root/pipeline_budget_20261102/REQUIREMENTS_AND_PAUSE.json` under the same audit.
This investigation used existing files and logs; it launched no new renderer
or stress test.

## What changed from Ranger and Hobilar

| Aspect | Earlier pipeline | Current full-variant exporter |
| --- | --- | --- |
| Sampling | Ranger and Hobilar already used Cycles64. Ranger had no full-frame supersampling. | Cycles64; width and height doubled, four times the pixel area. |
| Representation | Complete unit beauty/mask sprites, projected shadows; pose/output reuse and native-name aliases. | 74 component appearance contexts plus six silhouette streams, with depth/team/coverage fields for recomposition. |
| Actual scope | Ranger1232 semantic views/1392 atlas entries. Hobilar944 unique renders mapped to2080 names across five donor clips. | 1504 source phases, eight facings, 80 streams:962560 component/shadow packets. These are not962560 separate render calls. |
| Render invocations | Hobilar rendered the944 unique selected views and reused1136 native aliases. | Three tiled batches for every facing:24 calls per phase,36096 calls for the complete bank. |
| Resident scene | One assembled game actor. Hobilar horse493 vertices/405 triangles. | Full-context temporary object copies, per-context lights and material-dependent mesh copies. Existing profile reports2936 tile objects,170 posed copies,245 tile meshes and412 tile materials. |
| Source complexity | Existing game-budget models and textures. | Existing inventory shows live subdivision/shrinkwrap/solidify on horse armor; whole-actor polygon/evaluation comparison remains unmeasured. |
| Changes | Existing output/pose reuse and aliasing. | All17 actions must close for the new full-pool catalog; full-bank work has become a delivery bottleneck. |

The accepted Cataphract first-test renderer also used native-size rendering
without this doubling. NativeLayer.cs later averages four subpixels; the extra
resolution belongs to the new component compositor, not the motion source.

These counts describe different output units. Do not infer a700x cost ratio by
dividing component packets by complete-unit atlas entries. The current system
already factors1104 appearances rather than rendering1104 whole sprite banks;
that factorization still introduces substantial scene and render work.

Historical timing limit: one retained five-worker Hobilar v2 bake totals about
63m37s for942 fresh views plus two prior smoke views. This does not establish the
author's earlier/change-run duration. It is not evidence that old jobs took days,
or a justification for accepting today's multi-day workflow.

## Measured bottlenecks

The existing efficient two-phase trial took123.326s. Its48 render-operator calls
took51.635s; the scopes overlap other timings and must not be summed. At that
rate, render-operator work alone projects10.786 hours for1504 phases. The full
45-minute budget permits only1.795s per phase before packing/install/launch work.
Queue fixes and smaller resident chunks alone cannot close that gap.

`TiledCapture.batch` reads each of five EXRs into an RGBA float32 allocation,
including four scalar fields. Channel-zero views retain their full backing
allocations:80 bytes per packed pixel before crops, temporaries or Blender's own
buffers. The raw Depth field is loaded but not used by the production batch;
packet depth comes from the other depth/coverage fields. These are concrete
buffer costs, not a measured explanation of all host RAM consumption.

Confirmed diagnosis: workload/representation and implementation overhead grew
substantially. Polygons, procedural materials and live modifiers may contribute;
no complete old/new geometry profile establishes their relative share. Free
assets as a category, PNG-to-DDS conversion and animation quality have not been
shown to require this architecture or its RAM thresholds.

## Engineering direction and acceptance

- Time one complete current unit through render, finish, native packing,
  installation and supported silent launch within45 minutes; report exact scope.
- Preserve the required variant pool and animation quality. Do not meet the
  budget by silently dropping frames, appearances, facings or mesh quality.
- Reuse unchanged poses, components, materials and finished native assets;
  local edits should invalidate only affected outputs.
- Redesign the repeated-context render work and retain only bounded live data.
  Removing unused/expanded buffers is a lossless candidate, not a45-minute fix.
- Reuse source/quality evidence when its content is unchanged. Keep performance
  and memory measurements distinct from artwork acceptance and game validation.
- Measure the worker tree's RAM, VRAM, host physical/commit headroom and elapsed
  time under normal PC use. Fit the measured job to available resources; retain
  safety floors rather than repeatedly raising the prerequisite to run it.

Sources: sibling `ranger-sprite-prototype/WORLD_GRAPHICS_PIPELINE.md`49,80,84,98;
`HOBILAR_KNIGHT_TARGET_RENDER.md`7,21,43; five selected Hobilar v2 Blender logs;
current `art/cataphract/production/full_variants_20261028/README.md`,
`capture.py`, `tiled_capture.py`; `runtime/cataphract-low-memory-pilot-20261029/`
`cache_capture.py`, `continue_bank.py`, `full_driver.py`; existing efficient
profile manifest/TIMINGS/source guards. Independent read-only audits:
old_shc2_pipeline_audit and current_workload_audit.

The reported forced restart remains unattributed. Existing export logs prove
some memory interruptions, not that Claude or this exporter caused that freeze.
