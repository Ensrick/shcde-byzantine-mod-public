# RAM admission and installed-candidate verification, October 26

PERF-01 and PERF-02 remain **OPEN**. The inherited 13 GiB admission is corrected;
it must no longer be reported as an intrinsic game requirement. The first actual
candidate launch exposed a new Cataphract dependency refusal, and its five-file
installation was rolled back before author handoff. A qualified atomic seven-file
successor is prepared. Final installation and verification remain conditional on
the live resource checks below.

## Corrected admission policy

Committed source `8ee1ab6f8780c3953bcf9ef8f074fe30425d8f30` separates resident
capacity from commitment and reports the physical shortfall explicitly:

| Scenario | Resident budget | Physical reserve | Start requirement | Job commitment cap |
|---|---:|---:|---:|---:|
| G0 graphics startup | 4.5 GiB | 4 GiB | 8.5 GiB | 12 GiB |
| S1 placement | 5.5 GiB | 4 GiB | 9.5 GiB | 12 GiB |
| S2 movement | 5.5 GiB | 4 GiB | 9.5 GiB | 16 GiB |

The physical estimates round the previously measured 3.907/4.555/4.562 GiB
game peaks upward. They remain admission estimates for the new candidate.
Unmeasured plain S0, S3 and S4 retain their previous policy. Explicit larger
reserves remain supported. Native/runtime abort floors remain 4 GiB available
physical and 8 GiB available commitment; commitment margin remains 8 GiB.
Negative/nonfinite parameters refuse, and physical capacity cannot imply a
commitment pass.

The targeted production regression failed 15 checks against the old policy and
passes all 35 against the correction. The existing suite passed 131 checks; its
one sandbox hardlink refusal passed separately in the unchanged four-hardlink
control outside the sandbox. Raw refusals were retained. Root independently
reviewed the source. No native kill-floor code changed.

## Helper ownership and actual system pressure

The initial system-wide snapshots attributed 5.41 to 5.74 GiB private residency
to Codex/ChatGPT over approximately five minutes. Its Node/repl population grew
132 to 138, partly during active diagnostic work. This establishes cost and
short-term growth, not a lifecycle leak or an inactive-helper identity.

The app's process registry, thread database and MCP startup logs do not provide
a sufficient PID-to-inactive-context mapping. No unknown helper or active chat
was terminated. Root reset only this chat's unused generic JavaScript kernel
through its supported tool; no amount of reclaimed RAM is attributed to that
reset. The active VT2 publication process was protected. A later census showed
that it had exited and its old PID had been reused, demonstrating why creation
identity must be checked before any cleanup.

The later census measured about 6.79 GiB available physical RAM and 6.05 GiB
Codex/ChatGPT private residency. A two-minute window ranged from 6.51 to 7.63 GiB
available. A real G0 preflight also refused at 8.42 against 8.50 GiB, before any
game launch. These are genuine current capacity holds, distinct from the fixed
13 GiB policy defect. Shared working sets are not summed as exclusive RAM use.

## Actual five-target trial and rollback

The qualified Units 0.1.79, Preview 0.1.19 and Heraldry 0.1.8 trial installed
five files through the maintained locked installer. Its current-cohort
projection and post-install checks passed: 34 assemblies, zero broken/errors,
14 existing warnings. All 5,249 other plugin/config files were preserved.
Fresh readback covered 110 DLLs, 233 configs, 989 DDS names, the established
ownership/Heraldry assets, both newly added companion DLLs and current persistent
environment values/types. Rollback dry-run passed.

Actual G0 used the maintained private-desktop runner and qualified retained-handle
host with the new admission policy. The game reached the main menu, initialized
DX11 and produced 68 Unity updates and 60 subsequent same-thread Present-hook
callbacks. It exited naturally with code 0; all four retained actors closed,
restoration completed and the install lock was released. No memory floor fired.

| Trial measurement | Result |
|---|---:|
| Approximate process launch to main menu | 31.52 s |
| Main menu after harness armed | 18.3 s |
| Whole-G0 peak game residency | 3.776 GiB |
| Whole-G0 peak Job commitment | 7.912 GiB |

Process-to-menu is derived from captured UTC plus the rounded 0.1-second harness
duration. These are not menu-only/GPU memory, pixels, Present completion,
input/audio acceptance or a controlled PNG-versus-DDS speedup.

Raw QA remains `OVERALL FAIL`, nine passing and one failing driver check. The
error check contains the new Cataphract Units-hash refusal plus the pre-existing
Animals refusal; the known Border Rider refusal is also retained. Cataphract's
guard correctly prevented its driver from activating on the changed dependency.
Root rolled back all five targets, rechecked the whole ABI, and proved the
original current-cohort hash domain, membership, dependencies and persistent
environment equal to the pre-install baseline. No author readiness was claimed.

## Qualified Cataphract binding correction

Source `222304ee821e0293aeb81e71a40d4cbb056da6f8` adds a separate versioned
binding recipe without editing the existing Cataphract runtime/release/art source.
It retains the Cat DLL `fa8e2cc3…`, info and artwork. Only `art/units.sha256` and
its entry in `art/sha256.tsv` change, revision `units-0.1.79-binding-1`.

Eleven focused controls pass, including stale/wrong Units, altered manifests,
foreign files, protected art/info drift and art drift after qualification.
The existing real metadata/clock checker passes 639 checks against actual
Units 0.1.77 and another 639 against actual 0.1.79, including its three negative
field mutations. Four defining bridge source files are byte-identical between
the source revisions. All 234 original Cat files and 241 dependency pins remain
exact before/after qualification; persistent environment values/types remain
exact. These offline checks do not establish native activation or appearance.

The extension combines the original five payloads and two qualified data files
for one seven-target maintained installation. It rechecks the original family,
qualification, dependencies and exact pair immediately before packaging; final
freshness and install occur under one outer install lock. Actual combined ABI,
seven-target readback, rollback dry-run and fresh G0/S1/S2 are still required.
No refusal is whitelisted to make QA pass.

Retained local evidence is under `_work/ram-recovery-20261026-1/` and
`_work/ram-diagnosis-20261026-1/`. Key closures:

- RAM source readback: `514bc365d1fe505804860c8672a03dab6b7fa22581dec2b0a9f55939f04296b7`.
- Cat binding qualification: `ffad722d891bcd9c692c65f92dec2cd5ac467536fd0d4f19481a79793ddc4c21`.
- Seven-file manifest: `e6ffbb1bd571633014a0a103ad738acf078f0acd17db7f07eb07378a3880b337`.
- Seven expected targets: `c32f270732ff322b5176fa2d6760f86b33da6786b3881623c7037a21a5502df8`.

## Final checkpoint, 23:10 UTC

The guarded seven-file installer observed 151 samples over five minutes. Available
physical RAM ranged from 7.007 to 8.265 GiB and never provided its stable 8.5 GiB
G0 window. It refused before acquiring the install lock or writing game files.
The final read measured 8.234 GiB available physical and 40.155 GiB available
commitment. The install lock is free and the prior I1 cohort remains restored;
the seven-file successor is qualified but uninstalled. No native test or
installer is left running. Full final loading/placement/movement measurements
remain pending. This is not a request for the author to perform the first launch.

Existing placement hitches, Animals/Border Rider errors, native AV reports,
required movement gaps and author visual/feel acceptance remain open. The
separate Hospitaller read-deduplication candidate remains staged for its own
post-I3 measurement; no saving is inferred from its offline fixtures.
