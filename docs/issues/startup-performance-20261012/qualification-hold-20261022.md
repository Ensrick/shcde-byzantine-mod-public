# October 22 qualification and installation hold

PERF-01 and PERF-02 remain **OPEN**. This record separates the actual tested
installation from later candidates. It does not establish author acceptance.

## Current installed and tested cohort

The sixteen-payload transaction `20261022-130031` remains installed: Roster
0.1.7 (`d3ec335c`), Units 0.1.77 (`442ae56e`), Preview 0.1.18 (`0d49c7cb`),
the four-pair Border Rider body-top layout, and unchanged Heraldry 0.1.7
(`15f73a3d`). Script Extender is the official 2.14.3 (`5cb1c33b`).

The actual installed candidate completed silent S1, G0 and S2 with natural exit
0 and full restoration. S1 completed 69 placements: raw 110 PASS, 2 FAIL
(Animals and PERF-02), and 2 optional SKIPs. Four placement windows exceeded
100 ms, ranging from 111.2245 to 122.8205 ms. Its peak game working set was
4,890,845,184 bytes; peak Job commitment was 10,529,361,920 bytes.

Process-launch to menu-readiness observations are approximately 26.6–28.4
seconds, derived from same-run UTC evidence with about 0.051-second rounding
uncertainty. They are warm background observations, not a new controlled
benchmark or the shorter elapsed time measured after the harness armed. G0
proved DX11 initialization and repeated render-hook callbacks, not pixels,
native Present completion, input or audio. S2 retained all eight required
measurement SKIPs. See the [actual native verification addendum](REPORT.md#october22-actual-native-verification-addendum-failures-and-coverage-gaps-retained)
and its pinned raw receipts.

## Clock and Vanguard diagnostics: offline qualified, uninstalled

Source `159501574fb7a81ff6cd33510ce802ffae179ee9` carries raw Stopwatch bounds,
frequency and managed thread identity in existing art-operation/frame records.
It preserves the Vanguard route-context diagnostic from `704b442e`, existing
emission limits and deferred output. It changes no art, gameplay or sound policy.

| Candidate | Version | DLL SHA-256 | Bytes |
| --- | --- | --- | ---: |
| Units | 0.1.79 | `1f0d1c83ed8aa9be3c8c5518444bf06fa6a792bba1781356d27776a73fccd83d` | 413696 |
| Preview | 0.1.19 | `dc2456106aab0af76e5fca390effdad116f6f9faa49597f6b2d6b12f752cacfc` | 352256 |
| Heraldry library | 0.1.8 | `5de70c3fdf39c19b4ae1071a10673d7b90b3e594ba49b72a1956f27defb729e5` | 72192 |
| Transient self-test | 0.1.9 | `7eb7fc508e0c21f76ad23d49e096554402a132680172d10cbbd336ee9a7fcd57` | 610816 |

All four original project builds passed with zero warnings/errors. Actual
compiler-input readback, finite metadata/API checks, portable Driver44 and
Binding172 passed. Candidate ABI checked four targets with zero broken/errors
and three retained warnings; the projected 33-target install, including the
transient harness, had zero broken/errors and fourteen known warnings. Earlier
private source coverage was Art98, carried Guard908 and Driver44. Fourteen
qualification actions consumed 84.672 seconds in total; their Jobs and retained
handles closed. First failures and raw comparison differences remain preserved.

Exactly five permanent payloads are staged: three provider DLLs and the Units/
Preview metadata files. Heraldry keeps its fixed assembly identity and absent
`info.json`; the test harness is temporary. The read-only before-bookend passed
against the current installed cohort. No installation or new native launch is
credited. The qualification receipt is
`art-frame-original-project-qualification-1/CLOSED_QUALIFICATION_DATA.json`,
SHA-256 `e7f49fd1835020444aad54002b613f0d7812adaa65215c650294bd635aea9624`;
its adjacent `SOURCE_ARTIFACT_MAP.json` is
`fa6afdeafdd37eac48147e76920e4532cf0163c7e0962ec27db5504711d9b7c4`.
Both live under the retained local continuation folder
`_work/startup-resume-20261020-1/resume-20261021-2017-1/`.
The five-payload staging and fresh G0/S1/S2 templates are recorded in
`clock-production-install-1/STAGED_READBACK.json`, SHA-256
`60b93c2dd263a6680600cee665754006f5cc44bc16e085603d1c7bdb0955afaf`.

The future interval analysis must require one captured process/run, compatible
Stopwatch domain/frequency, valid bounds and the same thread. Clipped interval
union avoids counting nested work twice. Such occupancy is neither CPU/GPU
utilization nor proof that an operation caused the complete slow frame.

## Hospitaller buffer correction: separate uninstalled candidate

Recipe source `515c56e935f36c8aed8c2ba90cf529d0c4d7ba94` derives a narrow
0.1.3.2 candidate from historical base
`6f87e43b1c3f5f6c686690d74cbd48f8a1693c24`; it does not replace or rewrite
the separate canonical 0.1.4 appearance/lifetime work. The patch preserves
the installed baseline's initialization and managed texture-root policy while
passing the exact verified byte array to the decoder. It also carries the
documented named-owner-field port required by the pinned Script Extender.

The original production build passed with zero warnings/errors. Candidate DLL
SHA-256 is
`d2a5b994d3741ec87d8b82b43ca90710f42bbb780fe5b1f8345e2605087099d8`
(45056 bytes). The applicable portable fixture passed 1065 assertions and
observed the historical reread control fail as expected when a real file was
replaced after verification. Selected method bodies, actual owner reads,
same-buffer flow and public API checks passed. Raw type/reference rows retain
the exact BepInEx 5.4.23.4-to-5.4.23.5 and Script Extender 2.14.0-to-2.14.3
scope differences; only those two identities are normalized in the comparison.
Candidate ABI had zero broken/errors/warnings; the projected actual 32-target
installation, replacing only Hospitaller, had zero broken/errors and fourteen
known warnings. This projection does not include the future clock cohort.

The removed duplicate logical reads total 66,228,234 encoded PNG bytes across
44 images. Their share of the observed startup interval is unmeasured. No
startup speedup, native decoder/GPU result or native lifetime proof follows
from the managed fixture. This candidate remains separate from the five-target
clock package, and installed Hospitaller 0.1.3.1 (`2505103b`) is unchanged.
Runtime callbacks and voice ownership have not been executed for this candidate.
The retained `hospitaller-0132-original-qualification-prep-1/`
`CLOSED_QUALIFICATION.json` is
`250ec94cfdf9effbb3c6a03790bf9065072c4a98531ec22c54e18c0591149599`
(52655 bytes); its `SOURCE_ARTIFACT_MAP.json` is
`fc676c2ac1ea3a7be38136cfb97fc1efbb76fceb2ee357b5cd6342d6c6d8311b`
(6176 bytes). All seven Jobs closed with zero active processes and all recorded
process/Job/target handle closures; no successful build or fixture was replayed.

## Verification still required

Free physical RAM remained below 13 GiB during this checkpoint (8.69–9.29 GiB).
The existing S2 admission
requires 13 GiB. Installation stays pending until the maintained silent runner
can verify the exact installed successor through G0, S1 and S2 with its normal
locks, resource guards, evidence preservation and restoration. No foreign
session is stopped and no guard is lowered to create a test window.

Residual placement hitches, Animals refusal, known Border Rider refusal/native
AV evidence, and interactive appearance/feel acceptance remain open. These
candidates are qualified offline; they are not ready for author testing.
