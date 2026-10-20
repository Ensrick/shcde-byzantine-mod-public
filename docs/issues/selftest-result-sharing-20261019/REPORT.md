# BENCH-01: result polling aborts a background test

State: QA; corrected production reader observed in actual G0 on October20. Original failure observed October19 UTC (October18 local). Owner: Codex `/root`.

## Observed failure

The first background S0 run of the installed DDS follow-ups reached the main
menu, then the runner's `Select-String` read of `result.txt` raised a terminating
sharing error. Its general error handler killed its own game process. This is
a test-runner failure, not evidence of a game crash.

Failed reader: `tools/selftest/run_headless.ps1`, SHA-256
`70420f54ea237c7542e3bf8bcd4290df20fd9050a7b2f0fe6789c842aa4b8e2a`,
END-marker poll at line 784; catch at 808 and owned-game termination at 810.
The transcript retains the exception message, but no full call stack was saved.

The actual producer, `Evidence.WriteResult`, writes and closes `result.txt.tmp`,
then publishes it with `File.Replace` or the initial `File.Move`. It does not
overwrite `result.txt` in place. The unchanged real publisher and exact old
reader now reproduce both sharing violations and disappeared-file races
offline. The identity of the conflicting handle in the live run remains unknown.

## Required behavior

| Situation | Required result |
|---|---|
| A provisional result is atomically replaced while the runner polls | Keep monitoring without terminating the game for a transient publication race. |
| A complete result is published | Recognize its exact END marker and retain the existing verdict and quit grace period. |
| The file is temporarily unavailable | Remain bounded by the ordinary timeout and safety loop; never invent PASS or completion. |
| An unexpected permission, I/O or malformed-result failure occurs | Preserve an actionable failure; do not broadly swallow reader errors. |
| Memory, visible-window, foreign-game or timeout guards fire | Preserve the existing safety and restoration behavior. |

## Source correction and regression

`Read-DriverResult` owns result reading and returns one snapshot object. It
opens the file with read/write/delete sharing and disposes its reader on every
path. A missing file or native sharing/lock error yields an unavailable,
unfinished snapshot; other I/O, access and decoding errors still fail. There
are at most three attempts and two requested 5 ms pauses, not a hard I/O
wall-clock guarantee. Existing BOM handling and END-prefix recognition remain.

The live loop uses that reader for END polling and progress output. The final
verdict uses the same snapshot for both completion and driver lines. Timeout,
memory, window, foreign-process and restoration checks are unchanged. No new
supervisor or runtime-harness modification is introduced.

The six-second unchanged-publisher/old-reader replay observed 2,568 sharing
violations, 328 missing-file races and 64 producer replacement errors. The
shared-snapshot replay completed 1,205 reads and 2,629 publications with no
reader/producer errors or false END markers. These controlled host runs prove
the source race, not the unrecorded live handle owner.

The maintained runner-library suite passes **105 checks, zero failures**,
including real `Evidence.WriteResult` publication and unavailable, final,
replacement, busy-file, access, directory and decoding cases. Two preparation
failures are preserved: PowerShell coerced an untyped null backup path to an
empty string (corrected with a typed null), and an old asset-copy test still
required unconfirmed speed targets. The latter now checks explicit Boolean
confirmation metadata and citations; the author's eight confirmed targets and
10% tolerance are unchanged.

Independent reviewer: `/root/source_m_build_and_evidence`. Final review receipt:
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/runner-race/SOURCE_M_INDEPENDENT_FINAL_REVIEW.json`,
SHA-256 `8a48480274c67905ed1a21bc2404756d1cf09d68d9dc127e274aeb301a63e506`.
The repository tools are corrected. The October20 actual G0 observation below supersedes the pending-run status for that mode; full-scenario acceptance remains separate.

## Preserved run and measurement limits

Local run: `_work/bc7-dds-20261012/selftest-dds-followups-20261018-1/after-1/run-20261018-231901`.
Installed provider source: `e612ad4e334c8e6210e5889df53e736b8bb17f00`;
official SE 2.14.2. Original collector session 54879 closed with raw exit 1,
although its saved measurement reports complete data, no collector error and
stable sources. Tiny child-process probes reproduce the outer PowerShell
wrapper mapping a child exit 3 or 2 to 1. Explicitly propagating the child exit
preserves it. The original inner exit was not recorded and remains unknown;
the original raw exit 1 is not rewritten.

All six restore steps and 30 restore actions succeeded. The 5,007 protected
files, 232 configs, Saves, native ABI and shared-lock release checks passed.
No further game was launched. The user is testing another game; work continues
offline.

The saved menu observation is **39.2541–39.5161 seconds**, with private memory
**6,415,478,784 bytes** and working set **3,536,977,920 bytes**. This is one
aborted trial, not a three-run median or a complete scenario RAM benchmark.
Fire startup passes on the preserved log. No numeric art ticks were observed;
absence of the old reflection error does not establish live tick availability.

Evidence remains local:

- Closed run receipt: `_work/bc7-dds-20261012/dds-followups-20261018-1/benchmark-smoke-1-resume-20261019-0418/ACTUAL_S0_ORDINAL_1_CLOSED_READBACK.json`, SHA-256 `2fb9daafcdcad79395320790b14abf3a5be2931888664d0ef9c5df7322a810a3`.
- Independent exploratory analysis: `_work/bc7-dds-20261012/dds-followups-20261018-1/benchmark-analysis-1/EXPLORATORY_ORDINAL1_ACTUAL.json`, SHA-256 `6dec5b5ba60f205177bf125c5887fbb2bb2308302f524a244a0b65e2bf1e8e72`.

The unchanged Animals startup refusal still fails runtime QA. The Border Rider
bridge refusal is the pre-existing tracked FWP-D2-05, not a new finding from
this run. Original PNG and SourceO measurements remain immutable history.
## 2026-10-20 actual corrected-reader observation

State: QA; corrected production reader observed in a completed actual G0 run.
The historical next-background-run-pending status is superseded for G0.
Existing105 focused tests and their independent review remain valid: the actual
Read-DriverResult helper is unchanged from that reviewed test basis.

Run byz-20261020-104100-5b2d1e used RunnerLib43bf0e00 and runnerd976038b,
with24 source bookends identical before/after. Its executing6dab7ab3 harness
joins committed38443d04 and unchanged Evidence.cs75f1a81b, so the publisher is
the genuine production Evidence implementation. The final result contains
END FAIL(9PASS/1FAIL); the runner recognized driver END=True, the game exited
naturally with0, and no reader-error abort occurred. All six restoration steps,
29 actions,5,012 protected hashes, Saves, nativeABI32/14warnings and lock release
passed. The original BENCH-01 aborted run and all its raw records stay unchanged.

Raw OVERALL FAIL remains intact for Animals refusal, known Border Rider
contract/echoes and stock managed-NRE review. This is reader-path verification,
not a clean full-scenario or game-performance PASS. No per-read trace proves a
real sharing/missing-file retry occurred during this run; the controlled105-case
suite covers that race. Natural game exit also left the60s END grace-termination
branch unexercised. No extra game launch or regression rerun was needed here.

Evidence: `_work/startup-resume-20261020-1/g0-current-measured-ready-pilot-1`,
run-20261020-104055/result.txt, runner.log and overall.txt; closed readback
19f7936137c306cd24f7d16ee370bae68080becbb7b4fa6336ac4ee02a76adbf
(36,308 bytes). Menu/RAM measurements and their collector-bound correction are
recorded separately in the startup-performance report.

