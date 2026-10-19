# BENCH-01: result polling aborts a background test

State: open; observed October 19 UTC (October 18 local). Owner: Codex `/root`.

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
The repository tools are corrected; the next full background run remains
pending while the author tests another game. This issue is not accepted yet.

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
