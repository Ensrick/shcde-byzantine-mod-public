# DDS benchmark results and runtime regressions — 2026-10-18 local

PERF-01 / #60 remains OPEN. Conversion and installation are complete; the
installed DDS cohort does not pass runtime QA. Three actual startup/RAM runs
and one first-use run completed. No task or unrelated process needed closing.

## Measured startup and RAM

Three warm, sequential, windowless S0 runs per cohort; the same 20 measurement
sources and the exact reviewed installed-file changes. Values are medians.

| Metric | PNG baseline | Installed DDS |
|---|---:|---:|
| First-menu observation | 38.977–39.252 s | 41.047–41.311 s |
| Adjacent menu working set | 3.215 GiB | 3.250 GiB |
| Adjacent menu private memory | 5.857 GiB | 5.912 GiB |
| Startup OS peak working set | 3.260 GiB | 3.252 GiB |

The observed first-menu median is 1.795–2.334 seconds (4.57–5.99%) slower;
menu private memory is 0.94% higher and working set 1.11% higher. The separate
startup OS-peak counter is 0.245% lower. These runs show no startup or menu-RAM
improvement. Polling ranges are observation bounds, not confidence intervals.

The new Fire Siphoner initialization refusal changes exercised behavior. The
cohorts were sequential, not randomized; hashing warms files. These results
characterize the installed builds, not a clean causal estimate of DDS alone.
Menu snapshots are adjacent to first menu detection, not steady idle values.
GPU/VRAM, rendered appearance and interactive readiness were not measured.

[Independent exact comparison](../../../_work/bc7-dds-20261012/after-dds-benchmark-analysis-20261018-1/STARTUP_RAM_COMPARISON_ACTUAL.json):
`9e254b5669ea9ae866930cada5c56e925284b19c83cb6b0c09cbd9b9e572fc4b` (47448 bytes).

Separately, normal full-S0 startup-plus-editor runs show higher peaks. This
uses two normal PNG runs and three DDS runs, excluding the PNG run with a later
read-race/abnormal close. It includes editor work and the changed initialization
path; it is not the startup/menu/GPU comparison above.

| Full-S0 counter | PNG median | DDS median | Change |
|---|---:|---:|---:|
| Job committed peak | 8244117504 B | 10333814784 B | +25.35% |
| Game lifetime peak working set | 4320280576 B | 4972335104 B | +15.09% |
| Sampled job working-set maximum | 4274014208 B | 4848979968 B | +13.45% |

## First-use observations and failures

S1 completed with 100 PASS, 9 FAIL and 5 optional SKIP. It recorded 146
successful CPU upload-call records, 146 validated upload records and 4346
successful sprite creations. The counted operations are from four providers:
Units, Icon Bearer, Team Heraldry and Preview; Border Rider appears in other
art records. Provider hashes match the installed reviewed binaries. This is
CPU/API/contract evidence, not GPU completion, full-atlas or visual acceptance.

The nine failures remain failures:

- One combined startup-error check: new Fire Siphoner refusal plus the existing
  Animals unreviewed-SE policy refusal. BR_R138 is separately KNOWN.
- Seven editor preview checks reported stock donor sprites: Vanguard, Sentinel,
  Cataphract, Icon Bearer, Varangian Danish axe, Border Rider and Hoplite.
  Hoplite's preview was stock body_pikeman in 9/9 samples. Placement, arming,
  identity, logging and max-HP checks passed. Other body/triangle observations
  have their own scope limits. No matched PNG S1 cohort establishes whether
  these preview findings were introduced by DDS.
- PERF-02: 29 of 39 Byzantine placement windows exceeded the 100 ms limit. The
  worst frame was 1443.217 ms (Sentinel); Border Rider reached 1335.655 ms and
  Cataphract 1267.026 ms. These are frame windows, not necessarily time inside
  the placement call. The batch subset excludes presentation/GPU cost.

Six new SE diagnostic log/dump artifacts were preserved in S1. The game's
normal exit code 0 does not erase or classify those diagnostics.

[S1 closed readback](../../../_work/bc7-dds-20261012/after-dds-benchmark-readiness-20261018-1/S1_1_ACTUAL_CLOSED_READBACK.json):
`71b0e90f95dc52ee546cee315ca80cb2945b1308ab5010d9c21611ce51d654a8`.

[Independent S1, phase-marker and full-scenario companion](../../../_work/bc7-dds-20261012/after-dds-benchmark-analysis-20261018-1/S1_AND_FULL_SCENARIO_OBSERVATIONS_ACTUAL.json):
`0e2c19c8fb71993f14101b545baa8df8aab04040961e85c9e8008f8eb4211d75` (40558 bytes).

## DDS-REG-01: new Fire Siphoner source-pin refusal

Observed, high confidence, high severity: every DDS startup logs
`Fire Siphoner atlas differs from the nozzle socket source; refusing mismatched effect placement.`
All three preserved PNG logs instead report combat ready. The constructor
refusal is caught; the log says native attacks are retained. Flame construction
and the dependent combat-stream construction are skipped. Startup log states
do not themselves prove live combat effects.

The source pins raw manifest bytes in `FireSiphonerFlames.cs` (constant line24,
constructor guard45–47), before reading sockets or subscribing. Original SHA
`a33678a6903d0365542024b742ca048a933a5d1d30f05a20c55cc2368803174f`
matches the old pin. Planned and installed DDS metadata SHA is
`27a752cdaff41313c6ecd0ea88a8fbd57ce5becc0779b2bafe1cfe45829125e6`.
Only two pages' image/mask names and four page hashes differ semantically. All
other manifest fields, dimensions, spriteScale, provenance and all 3496 frame
records are unchanged. Frames SHA remains
`7e02f66e36c0d63165e30b050afbc065320341bbefb85602c96ed10c9b149514`.
This identifies a raw transport-metadata pin incompatibility, not a changed
frame layout. It does not prove BC7 pixel bit identity or justify bypassing
unknown-manifest refusal.

A proposed repair can be confined to a separately reviewed, committed Units
DLL transport-pin rebind; the 983 DDS pages need no reconversion/restaging for
this defect. Preserve socket resources, exact frame/layout policy, native and
audio/quarantine behavior. Reuse the existing actual-constructor fire-startup
fixture for old RED/new GREEN, unknown/missing-manifest negatives and cleanup;
then exact IL-scope, ABI, protected-inventory and guarded install/rollback
checks. Existing generic audio tooling does not authorize this non-audio patch.
No repair source, build or installation has been made in this benchmark task.

## DDS-REG-02: unresolved timing capability and startup work

Observed, high confidence: all art evidence reports phase=preinit/tick unknown,
including operations externally located after the menu. Each S0 has 4320
records carrying time-capability AmbiguousMatchException notices; S1 has11917.
External UTC/PID collector timing remains valid; ready-tick/phase attribution
from these fields is unavailable. Lookup behavior and diagnostic overhead
require inspection, not an assumption that each notice is a new thrown exception.

Before each DDS menu observation, existing markers record 552 header reads,
520 hash operations and158 metadata scopes. The hash operations read
5454769312 bytes and report summed elapsed times 6.305/6.620/6.788 seconds.
Metadata scopes include those hashes and must not be added to their totals.
Six successful upload calls per S0 occur after the menu observation; their
97.2/123.2/131.0 ms totals are not startup texture-upload time.

These are observed work and timing locations. The PNG loader lacks matching
phase instrumentation, so this does not establish an exclusive bottleneck or
how many seconds a change would save. Profile/defer only where production
identity and first-use refusal remain correct; repair capability discovery
and bound diagnostics without inventing successful ticks.

## Failed baseline, requirements and preservation

Installed source `a19df96b5816443e8b7cea91bb623f8ec31968b5`; exact plan
`f3113d0e95ecc97004df1d8a2d1f98f1f609b8f8ba0ad1330fd10cf9e7698762`,
operations `d835b0744ebb7416fa6b76fdcc40d90bde13a9efa426c84810aab48b308da4b2`,
receipt `3123cef5704331596bebaf90d6b2dba37b2909c8ffcb1fbb53acf09366d15780`,
SE2.14.2/577f9a. All four runs used this unchanged installed cohort.

| Requirement | Observed result / remaining work |
|---|---|
| Actual loading/RAM measurements | Three complete S0 records, independently audited; no improvement observed |
| Actual DDS first-use path | S1 CPU calls observed; runtime QA FAIL and visual/GPU acceptance pending |
| Preserve sprites/team colours and other unit behavior | Existing format/mask/geometry gates pass; Fire initialization regressed; seven preview findings need classification |
| Preserve user work and settings | All four runs restore5007 protected paths,232configs and Saves; game/job closed and locks released |
| Keep failures visible | Raw OVERALL FAIL, error lines, known-issue policy, logs and native diagnostics retained |
| Correct behavior before acceptance | Production regression, minimal correction, independent scope review, guarded installation and author verdict still pending |

Root read FAILED_CHANGE_REVIEW.md and ENGINEERING_REVIEW.md before further
correction. The first unexpected failure stopped additional dispatch until
source and baseline audits identified its bounded refusal; Root then explicitly
authorized the remaining unchanged-cohort statistical observations with FAIL
retained. No known-issue entry was added to hide it.

Each run exited itself with code0, completed six restoration steps and30
actions, and passed all eight required restoration/Saves/ABI rows. All seven
failure arrays were empty, complete5007 before/after hashes matched, configs232
were unchanged, and whole-install ABI remained32assemblies/14existingwarnings.
All three S0 collectors have complete valid data and stable direct20-source
inventories. S1 has no collector by design: pre-S1 rows are in after-3's
source-after.json; post-S1 equality is owner/tool-attested, not separately
saved S1 inventory rows. This limitation is retained.

Immutable closed readbacks are under
`_work/bc7-dds-20261012/after-dds-benchmark-readiness-20261018-1/`:

| Run | Closed readback SHA-256 |
|---|---|
| after-1 | 562d0725ff5f42f1ff1fa2455033eae5d636559ec67fb81a4cdbc53d4a05bf6a |
| after-2 | 5652bc549eaf6b377af89d49b0947e4ece4ad77fefd90d92c3889f214070b5e4 |
| after-3 | 359c87a83d397693e5ea4d903a5533e871aafeda42ab7699da8982ceaa3727eb |
| S1 | 71b0e90f95dc52ee546cee315ca80cb2945b1308ab5010d9c21611ce51d654a8 |

Final current-state readback:
`f706e5c64ad5991be0748204cb7494c3e485d7738b86a442c35ccaab096697dc`.
All five installed DLLs and SE match the reviewed cohort, game/test plugin
are absent and the lock is free. DDS remains installed. Original PNG backups,
failed Source N evidence, all measurements and approval records are preserved.
No repair or rollback occurred. PERF-01, DDS-REG-01 and DDS-REG-02 remain OPEN.
