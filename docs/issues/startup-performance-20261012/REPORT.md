<!-- byzantine-defect: PERF-01 -->
## Report

On 2026-10-12, the author reported that Stronghold Crusader DE now takes approximately three full minutes to start. The delay is unacceptable for normal play and testing.

The author initially suspected contention from many AI agents working, but reports the slow startup as a continuing problem. Neither agent contention nor any plugin is an established cause. The approximate duration is an author observation; launch-to-ready timing and the exact slow startup phase have not yet been measured.

This report followed installation of Byzantine SDK 1.0.0.3 for the Garrison lifecycle fix. That sequence does not establish that the SDK change caused the slowdown. Track launch performance separately from Garrison placement issue #16.

## Investigation and completion criteria

- Preserve an affected startup log and the installed versions before making changes.
- Measure launch-to-usable-menu time and the major initialization phases; identify where the delay occurs.
- Compare repeatable baselines on the same system and record cache state and concurrent workload. Use evidence to distinguish game, loader, asset, plugin and system costs.
- Correct the identified bottleneck without sacrificing required mod behavior, and demonstrate a substantial measured reduction on repeated launches.
- Keep this issue open until the author confirms acceptable startup time on the corrected installation.

The original filing preceded profiling. Subsequent read-only evidence brackets frontend linkage at 177.813 seconds and two major main-thread intervals around troop artwork at 140.313 seconds combined. An audit of the actual installed loaders identifies 520 eagerly decoded PNG references and 270,314 Sprite creations. Estimated RGBA32 page data is 20.319 GiB; this is theoretical, not a measured memory peak. See [the preserved incident and correction boundary](../../../runtime/startup-art-20261012/INCIDENT.md).

The author has made concurrent memory pressure a blocking priority. They report the delay with and without background tasks, including the present Claude Handicap support shell. Leave all those tasks running. An isolated metadata-first, demand-loaded artwork correction is being prepared against the exact installed DLLs. It must preserve required visuals/gameplay, pass actual production regression and independent review, and be installed through the shared guard. Issue remains OPEN pending measured author confirmation.

No game has been launched for this investigation. Live tests remain with the author; logs and offline analysis can be used without disrupting their work.

## Installed candidate

Preview 0.1.11 and Units 0.1.70 were installed from source 0fcff847ebb2017c5f3f4b82a70a41e8440d290b after independent exact-byte review, committed production tests and native compatibility checks. Only those two DLLs changed. Whole-install post-write native ABI and rollback dry run passed; 4955 other plugin/config/art files were preserved. [Installation, scope and test receipt](../../../runtime/startup-art-20261012/INSTALL.json). No game launch or desktop input was performed. Startup duration, first-use behavior and launch memory remain for the author to confirm.

## Continued delay after installation

The author reports: “It took a very long time.” Record this as **FAILED live review / OPEN**, separately from the historical installation. Latest logs and exact installed files were preserved before further work. Preview 0.1.11 and Units 0.1.70 loaded in the 15:01 session. Its SE Awake-to-frontend-link interval is 56.901 seconds, compared with 177.813 seconds previously; this is a log-stage comparison, not a full launch/usable-menu benchmark. Two former art intervals still bracket 40.069 seconds of initialization. No further runtime changes have been made. See [the follow-up incident](../../../runtime/startup-art-20261012/FOLLOWUP_2026-10-12.md) and [sanitized capture inventory](../../../runtime/startup-art-20261012/FOLLOWUP_CAPTURE.json).

## Residual verification correction installed

Preview 0.1.12 and Units 0.1.71 were installed from committed source a5a3501681da3e504773a023f84a5ac6aa5f96fc. The correction keeps demand loading and full artwork integrity checks, uses 24-byte PNG headers for Hoplite dimensions, and replaces six explicit artwork hash factories with the tested Windows BCrypt provider. Actual preflight RED/GREEN, public Units manifest checks, 210 exact-Mono hash checks, 51 recovery/guard checks, strict source/operand protection, deterministic output, current dependencies, independent exact-plan review and native compatibility gates passed. Only the two provider DLLs changed; 4962 other plugin/config/art files and the captured non-target executable stack were preserved. Backups, rollback dry run and whole post-write native ABI passed. [Installation receipt](../../../runtime/startup-hash-20261012/INSTALL.json). The initial full-check fixture setup failure is preserved separately; platform library selection was corrected only in the nondeployable harness. The author owns full startup, memory and artwork acceptance. PERF-01 / #60 stays OPEN; no game or desktop action and no background task termination.
## 2026-10-19 Preview metadata source correction

State: source correction qualified offline; not installed. The e612 DDS
installation and SE 2.14.2 remain unchanged. Earlier installation/version and
failed review records above remain historical.

The current Preview discovery path still hashes 314 DDS pages totaling
2,746,529,160 bytes in the closed exploratory run. Its signature has no
expected manifest hash, so deleting the hash would lose the metadata-to-demand
integrity boundary. The correction generates an immutable page index from the
existing frozen accepted conversion contract: 324 exact color/mask paths,
hashes, roles and dimensions, covering all 162 pairs. It adds no runtime data
format or content cache. Metadata reads validate bounded headers and lengths;
first use still reads and verifies both complete payloads before Unity upload.
Unknown paths, escaping paths and dimension/role/duplicate registration errors
fail closed. Cached frames retain the existing ownership and cleanup behavior.

The actual loader fixture reproduces four old metadata payload hashes and
then records zero with the correction, while retaining four bounded headers.
Its 493 passing records include all 324 actual compiled identities, first-use
and cached-pair checks, corruption with a forged mutable manifest, truncation,
header faults and existing terminal-failure/cleanup cases. Unity art boundaries
are controlled; two generated data factories are substituted only for tiny
fixture payloads. The full real compiled index is checked separately against
the frozen contract. These are not GPU, complete real-art or author checks.

Review also caught a preparation-mode regression before admission. Both
prepare and check now emit explicitly unusable, identity-free data stubs;
deployable build mode still requires the complete accepted contract. Thirteen
exact source/callsite controls pass, with old prepare/check RED retained.
This does not claim a full prepare/check CLI run. Strict build-generated data
and the qualified production index/template remain unchanged by that correction.

The separate Hoplite appearance inventory/hash pass is unchanged: its inventory
contains 542 entries, including 300 DDS files totaling 2,540,711,280 bytes.
Total startup hashing is not zero. No loading-time, RAM or per-action saving
is claimed until a measured corrected installation exists. The owning Preview
source must consume the same implementation/data seam in the future combined
cohort; committed production build, versioning, SE 2.14.3 qualification,
installation and author acceptance remain pending. Game launches are held.

Evidence is under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/preview-trusted-index-1/`:
`FINAL_HANDOFF_PREPARE_CHECK2.json` and
`FINAL_SOURCE_TUPLE_PREPARE_CHECK2.json`. Independent source review by
`/root/source_m_build_and_evidence` is
`a5fc34a81faa8a8b9b592278dca69b7878d92e1687ad270291f096e4c7d7f23d`.
The syntax error, misapplied Units-only fixture assertion, source newline
proposal and preparation-mode failures remain preserved separately.
## 2026-10-19 normal launch failure and verification gap

State: **FAILED author launch / OPEN**. The author reports that startup appears
stalled and the wait is unacceptable. The installed e612 DDS cohort and official
Script Extender 2.14.2 were captured before another launch. No source-only
follow-up fixes are part of that installed cohort.

The previous S0 run established managed menu readiness, but its batch graphics
path never entered the normal UU-ImGUI first-Present initialization. It was also
aborted by the benchmark reader-sharing defect. It cannot establish that the
author's normal launch works. Mandatory launch-before-handoff requirements now
appear in the workspace and project AGENTS.md, CONVENTIONS section 10 and the
selftest README. Historical statements assigning the first launch to the author
are superseded by that requirement.

The author launch, PID 105924, started at 15:59:39 local. Logs reached normal
graphics initialization at 16:00:14 and ended after UU-ImGUI's `dx11 init ok`.
This is the last recorded boundary, not proof that the graphics callback caused
the failure. The process subsequently disappeared without an agent terminating
it. Logs, 108 installed plugin DLLs and four native crash files were preserved
under `_work/startup-stall-20261019-1/` with hashes; dumps use verified hardlinks
to avoid another 234 MB allocation.

The earlier 15:59:48 first-chance null-read report completed its dump and startup
continued. The final 16:00:14 report lacks the native reporter's post-dump footer;
its dump has 18 zero stream-directory entries and cannot supply usable fault
ownership. The SE reporter writes dumps synchronously on the faulting thread.
That is a concrete lead for a controlled reporter-on/off comparison, not a
confirmed cause or proof that the underlying exception was unhandled.

The next verification uses an opt-in normal-graphics S0 launch on a private
desktop, without input or editor actions, under the existing lock, owned-job,
memory, timeout and restoration guards. It must observe the normal graphics
initialization witness, actual menu linkage and continued later frames. No new
usable-startup, loading-time, memory-saving or fix claim is made at this stage.

## 2026-10-19 agent normal-graphics startup verification

State: **programmatic startup observed; incident OPEN; full QA FAIL**. The
maintained G0 route now launches normal graphics on a private desktop without
activating it or sending input. Its committed harness is
9d5ec762b5c7cf93c5b645675ab59f690d528f96, DLL SHA-256
d77f3c17a665f01a22dd27cdc9303b0f299e5e49938284ab05b0407ac3c5d0f7.
It observes exact UU DX11 initialization, actual main-menu readiness, at least
60 later same-thread/swapchain hook callbacks and continued Unity updates,
then requires an ordinary zero exit. It does not establish visible pixels,
native Present completion, audio, input or gameplay acceptance.

The first on/off trials failed the diagnostic's menu deadline. Read-only
inspection of the installed game showed that IsMapEditorMode defaults true
in the frontend, so it was an invalid admission predicate. The corrected gate
retains the original readiness checks, exact menu link and stopped simulation,
while recording that field as diagnostic data. A separate launcher correction
uses SW_SHOWNOACTIVATE only on the existing private desktop; the former SW_HIDE
was an avoidable graphics-window confound. Actual-source tests passed
366 guard cases and 126 runner cases; independent reviews preceded committed
rebuilds. Both original failed trials remain preserved.

Two subsequent runs exercised the normal graphics hook successfully:

| Reporter | Run folder | Main-menu check | Later callbacks | Process exit |
| --- | --- | --- | --- | --- |
| Original enabled | g0-menu-reporter-on/run-20261019-165609 | PASS, 29.2 s after harness arming | PASS, 60 over 24.327 s | Ordinary exit 0 |
| Disabled trial, repeat | g0-menu-reporter-off/run-20261019-170929 | PASS, 30.1 s after harness arming | PASS, 60 over 20.058 s | Ordinary exit 0 |

Each recorded 80 Unity updates for the graphics progress check. Menu timings
are relative to the harness's private arming clock, not process launch. These
single runs are not a controlled loading-time or memory benchmark. Whole-run
job commit peaks were approximately 8.10/8.23 GiB and game working-set peaks
3.81/3.94 GiB respectively; these are not menu-only RAM measurements and show
no established reporter or DDS saving. An earlier disabled trial
(run-20261019-165921) reached the menu but hit the 4 GiB free-RAM watchdog
before completing graphics progress. It is an environment abort, not a crash
or accepted result.

Both completed runs retain **OVERALL FAIL**. The driver has the existing
Landscape animal-palette binary refusal; the runner also records the known
Border Rider Preview contract refusal and managed CrossThreadRolloverUpdate
NullReference findings. Seven captured exception blocks represent three
underlying occurrences plus four harness quotations of the Border Rider
failure. A passing startup subcheck does not accept those production failures
or permit a ready-for-author-test handoff.

All 29 restoration actions, 5012 plugin/config hashes, 5111 other-file
listings, Saves checks, lock release and post-run native ABI checks passed.
Native ABI remains 32 installed assemblies, zero errors and 14 existing
warnings. No foreign process was closed and no window appeared on the
author's desktop. The enabled run produced three completed first-chance
report/dump pairs; the disabled run produced none. That suppression does not
prove an underlying fault disappeared. The author's original incomplete dump
and stall were not reproduced, and their cause remains unresolved.

No causal mitigation benefit justified leaving reporting disabled.
The reviewed exact-byte helper restored EnableNativeCrashHandler=true,
configuration SHA-256
bb4f98a7fcbe6932204790c312949bdd163167ad081f7d90a4364a79688aac37.
Its before/after native ABI gates passed and the lock was released.
All 108 captured installed DLLs remain the original e612/official SE 2.14.2
cohort; no source-only performance correction or dependency update was installed.

Evidence is under _work/startup-stall-20261019-1. The closed v2 ON receipt is
g0-comparison-analysis-1/G0_V2_REPORTER_ON_CLOSED.json, the disabled watchdog
receipt is G0_V2_OFF_ABORTED_COMPARISON.json in that analysis folder, and the
latest successful disabled run is g0-menu-reporter-off/run-20261019-170929.
Its sealed comparison is
g0-comparison-analysis-1/G0_V2_OFF_REPEAT_CLOSED_COMPARISON.json,
SHA-256 ba4861003a2acc2085895b9b6db24bd49d3089c345fabc2c9fb9470bdb53e024.
The exact final restoration receipt is
[config-v2-trial-restored/RECEIPT.json](../../../_work/startup-stall-20261019-1/config-v2-trial-restored/RECEIPT.json),
SHA-256 62dcb05f2707bd14e104f6aad841a8ae9871c4bbe5f584dc66ced34e32d60ce6.
PERF-01 stays OPEN. The agent owns further feasible diagnostics before any
author test request; visual/feel acceptance remains with the author.

## 2026-10-20 resumed investigation and release reconciliation

State: **OPEN; no production stall/performance fix installed**. The author
challenged the premature stopping point. The prior phase completed diagnostic
instrumentation and documentation; its two successful startup subchecks do not
establish resolution of the original stall or acceptable action performance.
The explicit every-feasible-issue goal is active again.

The historical three-PNG/three-SourceO-DDS benchmark did not show a loading
improvement: recorded menu-stage values were about 39.0-39.3 versus 41.0-41.3
seconds, with menu private memory about 5.86 versus 5.91 GiB. The candidate also
had a Fire refusal, so this is not DDS-only causality. That cohort was subsequently
repaired to the currently installed e612 cohort. A completed repeated
loading/menu-RAM benchmark of that corrected cohort is still absent. Current G0
startup checks and the historical batch benchmark remain distinct observations.

Final C1 metadata was already committed and the coordinated seven-DLL/six-info
stage already passed offline ABI32 and SDK11. The owning-source status still
described old metadata work as pending; that stale statement is corrected
without rebuilding or rewriting the valid bundle. Fresh readback of all13
staged files and their installed replacement preimages passed; the separate
analyst verified all108 current installed DLLs still match the preserved cohort.
The original reporter configuration remains unchanged at bb4f98a7.

Fresh official currency confirms latest supported SE2.14.3, while installed SE
remains2.14.2. The existing staged SE2.14.3/seven-dependent selection is still
uninstalled. A new, bounded ABI check additionally proved the exact d77 G0
harness links against that future selection: one target, zero errors/warnings,
370/370 static SE patterns; no game/native execution is implied.

Earlier usable dump analysis found a candidate JIT .ctor token06001657 around
its earlier null-read PC. Its class fields are absent from captured memory.
This does not identify the final event, a plugin owner or the stall cause.
The final dump remains unusable. No further broad dump scan is justified by
that missing evidence. The known Border Rider refusal disables its action bank
before creating a driver and is not established as the stall cause; its rejected
R138 bank must stay disabled.

At this check no game was running and about5.6GiB RAM was free, below the existing
8GiB G0 recipe start requirement. No launch or floor relaxation occurred.
The next measurement uses the existing collector with exact selected-harness
pins; its hardcoded old-SE identity and batch labels need a small reviewed
successor before measuring an updated cohort. No G0 soak duration option exists;
raising the runner timeout cannot create one.

Current small evidence is under _work/startup-resume-20261020-1:
CURRENT_BUNDLE_READBACK.json; metadata-rebase-1/HANDOFF.json;
script-extender-currency.json; native-evidence-1/RESULT.json;
g0-se2143-abi-1/ABI.json; benchmark-readiness-1/HANDOFF.json.
Controlled installation, exact-version authorization, safe-resource launch,
native coexistence and repeated measured performance remain separate gates.
No issue is closed and no author test request is being substituted for agent
verification.

## October20 source corrections and remaining runtime work

The maintained loading/RAM observer is now committed (bc0cca12). It accepts
explicit installed-SE and selected/deployed harness identities and distinguishes
batch from G0. Actual focused checks passed73 historical-baseline and70 portable
cases. The completed October20 pilot below supersedes the unexecuted polling status.

DEP-TXN-01 is source-corrected (966657a2):16 updater and14 child cases reproduce
the old failures and check the corrected recovery. The unchanged nine-case art
rollback suite also passed against the committed child. These controlled file
tests do not establish official deployment or real native/runtime behavior.

The self-test observer now checks the published loaded flag before either lazy
MainViewModel.Instance access. Existing GuardTests compiled the actual helper:
382 total checks passed, including16 readiness/callsite controls. This prevents
possible premature construction by the observer. The identical stock exception
also appears in an October12 log with no SelfTest markers, so this does not
establish the original NRE or launch-stall cause. A committed runtime harness
build now passes with no warnings/errors; both installed/candidate static ABI checks pass. The October20 current-installation launch below completed.

Animals' current R5 binary links but its own exact2.14.1 version/hash gate
refuses both installed2.14.2 and staged2.14.3 before runtime initialization.
Its Error is a real capability refusal, not a false ABI failure. A safe port
still needs current loaded-world/SP and global-stat ownership contracts; a
hash-only refresh is not justified. Keep this separate from the unknown stall.

Static Units audit confirms on-demand page payload loading and cached later
draws. A colour/mask pair and seven materials are realized on first use and
pages remain resident. Heraldry performs two identity hashes of the same capture
buffer after the independent integrity hash. One digest within that capture may
remove redundant work; neither its cost nor a loading/RAM saving has been measured.
No cache eviction, digest-reuse or performance correction is installed here.

Current installed e612/officialSE2.14.2 and original reporter configuration remain
unchanged. RAM fell below4GiB during offline work, below the existing8GiB G0
start gate. No floors were relaxed and no foreign sessions were touched.
Actual coordinated placement, installed-candidate launch and repeated matched
loading/RAM measurements remain pending; no ready handoff or issue closure.
## 2026-10-20 measured current installation

State: one completed silent G0 observation; **startup incident OPEN and full QA
FAIL**. This is the existing e612 DDS installation with official SE2.14.2 and
the original native reporter configuration. The coordinated SE2.14.3 selection
has not been installed. Test-only harness6dab7ab3 observes the loaded view model
without constructing it. No author desktop input or automation was used.

| Observation | Actual result |
|---|---|
| Launch to menu, external UTC poll interval | 37.6303590-37.9048679 seconds |
| Main-menu private memory, nearest sample | 6,747,238,400 bytes (6.284 GiB) |
| Main-menu working set, same sample | 3,653,009,408 bytes (3.402 GiB) |
| Whole-run sampled private peak | 8,448,245,760 bytes (7.868 GiB) |
| Runner whole-job committed peak | 8,483,643,392 bytes (7.901 GiB) |
| Runner game peak working set | 4,112,809,984 bytes (3.830 GiB) |
| Game process exit | Ordinary exit0 after53.2377103 seconds |

The nearest memory sample is1.5992ms after the first menu observation. The menu
check also reports27.0s after harness arming; that is a different time origin.
The run observed the exact UU DX11 initialization witness,65 Unity Updates and
60 later same-thread Present-hook callbacks over24.494s. These establish
startup/progress for this run, not pixels, native Present completion, input,
audio, map loading, recruitment or combat behavior.

Raw OVERALL FAIL and driver9PASS/1FAIL remain intact. Animals refuses the
unreviewed SE binary. The known BR_R138 Preview-contract refusal and one actual
stock MainViewModel.CrossThreadRolloverUpdate NullReferenceException remain.
The six captured exception blocks include harness echoes; they are not six
independent exceptions. Two completed native access-violation report/dump pairs
were preserved, despite ordinary process exit. The author's final incomplete
dump/stall was not reproduced or explained.

All six restoration steps and29 actions passed;5,012 plugin/config hashes
matched exactly, with no allowlist. Saves were unchanged, the test DLL was
archived, the lock was released and no game/runner remained in the closing
snapshot. Whole-install native ABI passed before and after:32 assemblies,
zero errors and14 existing warnings. Production DLLs and the original reporter
configuration remain unchanged.

The maintained collector completed197 samples and its actual24-row source
bookends matched. Its lower-bound seconds scalar was defective: PowerShell
selected the Int32 Math.Max overload and rounded the menu lower bound to38,
above the upper37.9048679. The historical MEASUREMENT.json is preserved unchanged.
The interval above is a separate100ns UTC-timestamp derivation. Committed
ed75e4e2 corrects only the zero literal to Double. The actual event-expression
regression fails against the old collector and all78 checks pass against the
successor; independent source review passed. The corrected collector has not
been claimed as a new full-loop game run. The collector's observed outer shell
exit was1; no unsaved child exit code is inferred.

This is one warm/uncontrolled-cache pilot. Runner before-state hashing warms
installed files. It is not a repeated matched PNG/DDS comparison or a measured
performance saving. The actual plugin timeline attributes about7.951s to
Preview initialization and3.108s to Hospitaller; the remaining startup time is
not attributed here. DDS textures already enforce nonreadability after upload,
so retaining a readable CPU texture is not a demonstrated defect in this path.
The main loading/RAM objective remains unmet. Repeated measurements and the
coordinated candidate's actual installed launch remain pending.

Evidence: local ignored
`_work/startup-resume-20261020-1/g0-current-measured-ready-pilot-1`, run
`byz-20261020-104100-5b2d1e`; closed readback
`19f7936137c306cd24f7d16ee370bae68080becbb7b4fa6336ac4ee02a76adbf`
(36,308 bytes), sealed receipt36c16ec9. Original runner, collector, log,
memory.csv, exception and native-artifact outputs are retained separately.
## 2026-10-20 call-local Heraldry identity correction

State: maintained source corrected and qualified offline; not installed.
SpriteArtwork.CaptureBytes now reuses the identity digest obtained during its
standing-art registration for its shield lookup. The digest exists only within
that call. Standalone Capture still hashes fresh bytes; missing or terminal
standing data still leaves shield fallback available. DDS pre-upload integrity
verification is unchanged. No buffer-identity cache or retained byte array was
added, and no public method signature changes.

The private provider and existing fixture host compiled with zero warnings or
errors. Baseline89 and candidate89 checks passed, including reusing/mutating
one byte array, context/dimension rules, memoized standing failures, real hash
failure/retry diagnostics and resource cleanup. Healthy instrumented hash scopes
remain one in each provider; this is not a total-SHA counter. The candidate has
two genuine failed attempt scopes on the null-data callback/fallback path versus
one instrumented baseline scope, as expected. Both recover later shield capture.
Unity, DDS upload and SE target calls are fixture boundaries; Windows BCrypt
cryptography remains real. No game/codec/GPU or timing experiment ran.

Independent source review and actual1549-input bookends passed. Evidence:
`_work/startup-resume-20261020-1/heraldry-capture-digest-source-preparation-1`,
closed readback4ca66e60 (28,942 bytes), private test DLL7003efd3. The frozen
13-file SE2.14.3 selection and current installation are unchanged. Later release
packaging/versioning, installed launch and measured performance remain pending.
This correction does not establish the author's stall cause or close PERF-01.

## 2026-10-20 Hospitaller verified PNG buffer source correction

State: PROPOSED maintained source qualified offline; not installed. The actual
G0 pilot measured **3.1077 seconds** from the Hospitaller BepInEx load marker to
the next startup marker. This includes construction, Awake and synchronous
LibraryLoaded callbacks; it is not an atlas-only timer or the established cause
of the original stall. Installed Hospitaller0.1.3.1 (DLL2505103b) traces through
source6f87e43b and its documented ABI migration. The maintained0.1.4 appearance
work remains undeployed.

The installed eager atlas path creates44 PNG textures,154 materials and7760
sprites before unit demand. Each PNG is read through a SHA stream and then
reread for LoadImage:66,228,234 encoded bytes produce132,456,468 logical read
bytes. This is source/count arithmetic, not measured physical disk traffic.
The source correction reads one local byte buffer, hashes it before texture
creation/decoding, and supplies that same buffer to LoadImage. It removes the
second logical read and the distinct verify/decode-buffer gap; no historical
file-replacement race is alleged. Sha(path), eager startup/stat/save ordering,
native shader/team masks, materials and art stay unchanged. DDS scope is not
expanded and full-bank loading/retention remains.

The existing PolicyTests family now compiles actual Atlas/Manifest/Policy with
declared Unity doubles. A controlled Texture2D constructor callback replaces
the same image after verification. The old maintained loader fails the exact
verified-buffer assertion; the candidate supplies the originally verified
bytes and passes **10022 aggregate assertions** on net8. Both actual compiler
runs are recorded;197 selected inputs stayed unchanged and the owned job
closed with zero processes. The miniature manifest covers all14 required keys,
112 facing sprites, every facing/chop material mapping, shader/mask/cutoff and
sprite arguments, hash/path refusal, missing-mask and decoder-failure cleanup.
The count includes the existing managed suite, not10022 atlas-only cases.

A cleanup-only fixture successor normalizes its saved temporary parent/root,
rejects collisions and checks containment/non-reparse status before recursive
deletion. Candidate net481 compilation and10022 assertions passed with42 stable
inputs. Its18 actual effective compiler references contain no production Unity
or Assembly-CSharp assembly. **The raw outer envelope still FAILS:** its
immediate Job0 check observed one active process after child exit0. The owned
KillOnClose job handle then closed; a later exact-execution commandline snapshot
found no matches. No descendant identity was recorded, so graceful Job0 closure
is not inferred. Original net8 evidence is preserved; its earlier fixture lacks
only this later cleanup guard. No compile/test rerun hides the closure failure.

Evidence: local ignored
`_work/startup-resume-20261020-1/hospitaller-startup-source-audit-1`.
The final five-file private patch is3a6f873a (17,530 bytes), production source
ea512c8f; net8 closed readback6d1612b2 (11,775 bytes), net481 readbackf9f2ba24
(11,931 bytes). Private invocation failures are preserved as evaluation-only and
pre-Main host failures, not regression REDs. OS filesystem and standard crypto
are real; Unity/decoder operations are doubled. No native codec, GPU, game,
actual7760-frame bank, production-package build, installed launch or measured
loading/memory improvement is established. Versions, pending SE/C1 selection and
live installation are untouched. PERF-01 and author acceptance remain OPEN.

## 2026-10-20 Three measured launches of the current installation

State: current-cohort measurement complete; startup issue and runtime QA remain
OPEN. Three normal windowed G0 launches used the same installed e612 troop
assets, official Script Extender 2.14.2 and committed 6dab test harness. The
staged C1/SE 2.14.3 selection and the later source-only corrections were not
installed. All launches were muted on a private desktop, with the existing RAM,
commit, disk and job guards; the user's desktop received no game windows.

| Run | Process launch to observed menu interval (s) | Menu-adjacent private (GiB) | Menu-adjacent working set (GiB) | Sampled whole-run private peak (GiB) |
|---|---:|---:|---:|---:|
| 1 | 37.6304–37.9049 | 6.284 | 3.402 | 7.868 |
| 2 | 37.6015–37.8642 | 6.542 | 3.618 | 8.334 |
| 3 | 36.7617–37.0400 | 6.254 | 3.392 | 7.906 |

The median observation interval is **37.6015–37.8642 seconds**. This is a
current-installation baseline, not a PNG/DDS improvement or proof that the
reported stall is fixed. Menu time is bounded by the collector's last-absent
and first-observed polls. Run 1 uses its preserved UTC-derived interval: its
raw rounded lower endpoint of 38 is invalid and remains unmodified. Runs 2
and 3 use the committed fractional-timing correction. The 24 selected observer,
runner, harness and repository-source rows were stable within each repeat; the
collector literal is the only selected source change from run 1. These rows do
not claim an exhaustive SDK/build closure.

Memory is the main process, not the complete job. Menu samples are near the
first observation; later whole-run peaks include census, log capture and
shutdown diagnostics. They are not steady-menu memory measurements or memory
attribution. Files were not cache-flushed, and before-state hashing itself
warms inputs. No cold-cache or historical before/after conclusion follows.

Each launch reached the menu, showed continued Unity Updates and same-thread
Present-hook callbacks, published END and exited normally with code 0. **All
three raw QA verdicts remain FAIL.** The Animals unreviewed-SE refusal, held
Border Rider contract refusal and exception echoes, stock cross-thread Unity
NullReferenceException, and native diagnostic report/dump pairs remain under
investigation. Repeated exception blocks are not independent defects. Neither
menu readiness nor normal process exit establishes pixels, native Present
completion, input, audio, gameplay or author acceptance.

Both new repeats completed all six restoration steps and 29 file actions,
verified 5,012 protected hashes, kept the Saves listing unchanged, restored settings and pre-existing crash
diagnostics, reported no outside/foreign change, archived their test DLL and
released the install lock. Native ABI checks before and after each repeat pass
for 32 assemblies with the same 14 warnings. The external collector actually
returned 3 for each completed raw-QA-failing repeat; run 1's separately observed
outer exit 1 remains preserved. No test process is authorized to remain running.

Evidence remains under the local ignored startup-resume directory:
`g0-current-measured-ready-pilot-1`, `g0-current-measured-ready-repeat-2` and
`g0-current-measured-ready-repeat-3`. The source-only Hospitaller correction is
recorded separately in commit 856748dc3. No production runtime or asset payload
was changed by these measurements. PERF-01 remains OPEN; no author test handoff.

Independent saved readback: `current-cohort-repetition-analysis-1/
CURRENT_COHORT_THREE_RUN_COMPARISON.json` (SHA-256 4fcf874b, 27,300 bytes).
It joins all three identical 108-DLL cohorts, harness identities, exact UTC
intervals, memory samples, raw verdicts and restoration; no live process census
is claimed by that reviewer. Root separately observed both collectors exit 3,
no matching game/runner/conhost PIDs after closure, no test DLL installed, and a
free install lock after the third release.

The saved pilot LogOutput.log also records 314 distinct Preview DDS hash
operations totaling 3,378.6854 ms before the menu (`event=art-phase`, Preview,
`stage=hash`). This work is nested inside metadata and plugin loading; these
timers must not be added together. Installed template 34273c96 performs full
stream hashing during metadata admission. The existing held C1 loader
6855bca4 instead uses trusted identity plus header/length/dimension checks,
retaining full verification at first use. This is an already implemented
staged correction awaiting release qualification and installed measurement,
not another newly fixed path or a measured saving.

## 2026-10-20 Test-only published-instance observer correction

Source correction qualified; full harness build and silent runtime verification
remain pending. The previous flag-only observer still called the lazy Instance
getter. Current game IL sets viewModelLoaded before the constructor returns and
the getter publishes instance. A true flag therefore does not prove an existing
published object. The helper now reads only the current private instance field,
with exact declaring-type, private/static and runtime-type checks. It retains
the readiness flag and both existing caller locations. BindingCheck guards the
actual field contract before launch.

Actual linked-source regression: old helper 378 PASS / 7 FAIL, corrected helper
385 PASS / 0 FAIL, including 19 view-model cases. The real no-harness BindingCheck
CLI passes 163 targets versus 160 before; five malformed field contracts are
rejected by the actual candidate checker. Independent source review passed.
Candidate test and checker jobs closed cleanly. The expected old-negative wrapper
stopped before its job-zero query; that missing observation is retained, with
its job handle closed, rather than replaced by a rerun.

Current Assembly-CSharp MVID matches all three saved G0 stacks. The recurring
stock rollover exception is localized near a HUDmain call, but the exact null
and live cause are unproved. This harness correction does not diagnose or fix
that exception, change game code or qualify the staged production update.
Evidence: local ignored `view-model-published-instance-source-preparation-1`,
closed readback bc5e3d68 (27,691 bytes), original source packet 3182cf25.

## 2026-10-20 Published-instance observer: committed build and actual G0

The committed harness build and one silent G0 run have now completed. This
supersedes the pending build/runtime state above; **raw overall QA remains FAIL**.
Exact source `55a5f2b4ecd706408aaab96b13d79052990e1b2c` exported 20 harness
files and built test-only `d39e3b1b` (327,168 bytes) with zero warnings/errors
against the installed SE 2.14.2 baseline. Its emitted source version passes the
maintained runner provenance check. Existing static ABI checks pass for that
installed baseline and staged SE 2.14.3 plus its seven replacements. The normal
BindingCheck tool was rebuilt from the same committed project and passes 166
targets with the harness; its prior nine ignored output files are preserved for
rollback. All three build/check Jobs exited 0 with zero active processes and
recorded handle closes of 1. These are transient test-tool qualifications;
installed SE 2.14.2 remains OUTDATED and no dependency update is implied.

Run `byz-20261020-122030-81308f` used that exact selected, deployed and executing
harness in actual Mono. It reached menu readiness through the published-instance
observer, then recorded 80 Unity Updates and 60 later same-thread Present-hook
callbacks over 19.300 seconds. The production 108-DLL path/hash map equals the
previous three-run cohort, and all 24 selected source bookend rows are stable.
This run remains separate from that earlier cohort's median.

| Observation | Value |
|---|---:|
| Process launch to observed menu interval | 34.5903761–34.8516422 s |
| Nearest menu sample, private / working set | 6.350140 / 3.485123 GiB |
| Sample lag after first menu observation | 0.0008597 s |
| Diagnostic-inclusive whole-run private peak | 8.129982 GiB |

The menu interval is an external last-absent/first-observed poll bound, not an
exact engine timestamp. The memory peak includes later census/log capture and
shutdown work. A single changed-test-harness run with uncontrolled cache state
establishes no startup or RAM saving, PNG/DDS comparison or original-stall fix.

The game exited naturally with code 0; Root observed collector outer exit 3.
The genuine driver published END FAIL (9 PASS, 1 FAIL). Animals' unreviewed-SE
refusal, the known Border Rider refusal and its echoes, the same stock
`CrossThreadRolloverUpdate` NRE, and two native text-report/dump pairs remain
preserved. The observer path works with the installed Mono private-field
contract; neither that success nor the persistent stock error establishes its
cause or a correction of it. Pixels, native Present completion, editor/input,
full gameplay and author acceptance remain unverified.

Restoration passed all six steps and 29 actions: 5,012 protected hashes,
233 configuration files, 5,111 other listings and the Saves check; native ABI
before/after passes 32 assemblies with the same 14 warnings. The test DLL was
archived, original settings and pre-existing diagnostics restored, no outside
or foreign change recorded, and the install lock released. Root separately
observed no matching game/runner/conhost or Stronghold process after closure.
The one-run `ROOT-PUBLISHED-INSTANCE-20261020` execution claim is retired. S1
remains pending; Root's post-run resource check reported 10.56 GiB available
against its 11 GiB start floor. No further launch is authorized by this claim.

Compact local evidence: `_work/startup-resume-20261020-1/
g0-published-instance-closed-readback-1/READBACK.json`, SHA-256
`ed56a8cfb32d78e4d0b4ffb3e49ba52a80f79ad0d2d25bb65cc9643f89a2137e`
(13,431 bytes). The committed build/tool/static-ABI readback is `4ddb0af9`
(16,460 bytes). Production updates and an author-ready handoff remain pending.
## 2026-10-20 current installed S1 placement test

The maintained silent batch runner completed S1 against unchanged installed e612 and SE 2.14.2 using the committed published-instance harness (`55a5f2b4`, DLL `d39e3b1b`). Available RAM passed the unchanged 11 GiB start guard. The game exited naturally with code 0; the driver recorded **100 PASS, 9 FAIL and 5 SKIP**, with no required skips. Raw `OVERALL FAIL` remains the result.

All 30 stock and 39 Byzantine placements ran. Every one of the **27 Byzantine windows loading new pages** exceeded 100 ms; all **12 windows reusing loaded pages** stayed below it. The worst frame was Sentinel at **1,485.891 ms**. The fully logged Vanguard window 34 recorded an **832.609 ms frame**, including **751.296 ms in Heraldry capture**, compared with 9.549 ms DDS reads, 19.925 ms loader hashes and 31.415 ms SE factory calls. Capture contains nested hashes; inclusive intervals must not be added. Eleven other windows cap their detailed logs, so these numbers do not establish whole-run phase totals.

The installed path is verified DDS, not PNG decompression. Its `DecodeAttempts` counter counts wrapper attempts; `ResidentRgbaBytes` is a theoretical color-plus-mask size, not measured RAM. Installed Heraldry uses two slow hash factories in the capture path. The held coordinated candidate changes both to FastHash, and later source additionally reuses a digest. That candidate still requires installation and repeated runtime measurement; no saving is claimed from source inspection.

Seven stock-donor editor previews, the existing Animals refusal and PERF-02 failed. No new companion Error/Fatal appeared after the menu. The stock rollover NRE remains in the log. The runner recorded **10.03 GiB peak job commit** and **4.64 GiB peak game working set** across the whole batch scenario; these are distinct measures and are not comparable to menu-only G0 values. Batch mode does not establish presented-frame/GPU, input or audio behavior.

All six restoration steps and 29 actions passed, including 5,012 protected hashes, 5,111 other listings, Saves, native ABI (32 assemblies, the same 14 warnings) and lock release. Root observed the original game and runner gone; a reused former conhost PID belonged to an unrelated later process and was left alone. The one-run claim is retired. [Closed readback](../../../_work/startup-resume-20261020-1/s1-current-placement-validation-1/CLOSED_READBACK.json) records exact inputs and per-kind results. Runtime repairs and author-ready handoff remain open.

## 2026-10-20 Landscape Framework catalog correction

The prior actual G0 identifies a separate late-startup cost: Landscape Framework spends **4,553 ms indexing 86,392 resources**, inside a **4,996 ms HUD-pack operation**. GUI atlas preparation is separate. This is not the LandscapeThemes DLL in the pending coordinated bundle, nor the per-unit Heraldry capture bottleneck.

Companion source `266d29ba` reads each manifest into one bounded buffer, hashes and parses those exact bytes without a normal UTF-16 copy, and validates world metadata before publishing a reopened registry. All resource fields, IDs and category order match on net9 and the shipping net481 parser. Required checks pass (58 Python tests, 103 Core assertions and repository/diff policy). Its full committed-source Game 0.3.3 build and both-target static ABI/native checks pass against the current installed baseline; one existing Cecil build warning is retained.

One offline net9 pair reduces Open allocations from 671.8 to 401.0 MB; a separate desktop-CLR pair reduces peak working set from 397.9 to 267.7 MB. These are not Unity/Mono or installed loading/RAM improvements. The production candidate is **not installed and not deployable**: fresh official currency still reports SE 2.14.2 outdated. It needs the approved current stack, an exact rebuild, locked installation/verified rollback and actual silent G0 before author testing. Existing installed Framework and the pending13 bundle remain unchanged. [Companion source and loading record](../../../../shcde-landscape-framework/docs/FREEZE_FIX_2026-10-17.md#2026-10-20-catalog-read-correction); compact local evidence is `_work/startup-resume-20261020-1/landscape-content-buffer-private-1/committed-production-build-1/CLOSED_PRODUCTION_READBACK.json`.
## 2026-10-20 historical issue-board detail

The following notes were retained when the active issue-board row was shortened. Current state and acceptance remain in the sections above.

<details>
<summary>Earlier PERF-01 board notes</summary>

OPEN / MEASURED2026-10-18 local: converted983DDS and5loaders installed SourceOa19/planf311 on
SE2.14.2;32-assembly ABI PASS/14existingwarnings, installation receipt historical. Three actual
warm/windowless PNG vs DDS S0 medians: menu38.977–39.252s→41.047–41.311s (4.57–5.99%slower);
menuprivate5.857→5.912GiB, workingset3.215→3.250GiB. No startup/menuRAM improvement observed.
Separately fullS0 editor-inclusive peaks higher (2normalPNG vs3DDS; changedFireinit confound).
All4runs OVERALLFAIL: newFireSiphoner transportmanifest pin refusal plus baselineAnimals;
S1also7stock-donor editor-preview failures and29/39placement windows>100ms, worst1443.217ms.
Introduction of preview findings unknown without matchedPNG S1. CPU DDS146uploads/4346sprite
creations observed across4providers, no GPU/visual acceptance. Before-menu checksum
work520calls/5454769312B totals6.305–6.788s; not a proven causal saving. All4runs
restore5007paths/232configs/Saves/locks, gameclosed; installedbytes unchanged. DDSremainsinstalled,
no repair/rollback. [Benchmark and live regression
record](../../../runtime/troop-dds-20261012/release/STARTUP_REGRESSION_20261018.md), [exact
comparison](../../../_work/bc7-dds-20261012/after-dds-benchmark-analysis-20261018-1/STARTUP_RAM_COMPARISON_ACTUAL.json),
[closed
cohort](../../../_work/bc7-dds-20261012/after-dds-benchmark-readiness-20261018-1/ROOT_ACTUAL_BENCHMARK_COHORT_CLOSED_ACCEPTANCE.json),
[GitHub #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60). Runtime repairs and
author acceptance remain open. 2026-10-19 UTC correction INSTALLED from e612ad4e: five reviewed DLLs
only, no atlas reconversion. Actual Units replay removes four duplicate metadata hashes while all147
integrity/lifecycle checks retain complete first-demand verification; exact Fire manifest and
noncreating timing fixes also installed. Whole native ABI32/0errors/14existingwarnings,
rollbackdryrunPASS, protected5002otherpaths unchanged, lockreleased. First new S0 on2026-10-19UTC is
one aborted exploratory trial: menu39.2541-39.5161s/private6415478784B/WS3536977920B; no new median
or full-scenario RAM comparison. BENCH-01 reader sharing error killed ownedgame;
all5007/config232/Saves/nativeABI/lock restoration PASS. Source correction105runner checks PASS; no
next launch while author tests another game. Preview still314hashes/2746529160B, Units0; causal
loading/RAM improvement unproven. Prior SourceO measurements above remain historical. Runtime and
author acceptance OPEN. [Installed
follow-up](../../../runtime/troop-dds-20261012/repairs/FOLLOWUP_20261018.md),
[BENCH-01](../../../docs/issues/selftest-result-sharing-20261019/REPORT.md).  Additional source-only
correction2026-10-19: Preview discovery now binds immutable324 accepted page identities and uses
bounded headers; full first-use hashes/cleanup remain. Actual old4metadatahash RED/new0 GREEN
and493fixture records incl324real compiled identities; independent reviewPASS. Nondeployable
prepare/check regression corrected with13source-callsite controls; strict build data unchanged.
Canonical7source paths admitted, no production build/install/performance claim. Historical542-entry
appearance pass remains separate. Current default-off C1/f98 offline qualification now passes five
fully-held deterministic provider pairs, exact5/selected32 static ABI and maintained
entry16/corpus16 (714 entry assertions); raw656 comparisons stay FAIL. Final maintained consumer
PASS and original publisher FAIL/DATA-only recovery are explicit;168 references per fixture host are
terminal-only, not full SDK closure. Nondeployable/not installed; native, author and measured
performance gates remain open. [Current
qualification](../../../docs/issues/owning-dds-source-20261019/REPORT.md#current-c1-offline-qualification-2026-10-19).
[Source correction and
limits](../../../docs/issues/startup-performance-20261012/REPORT.md#2026-10-19-preview-metadata-source-correction).
2026-10-19 diagnostic tooling containment: an owned metadata shell reached 68.0GB private/20.7GB
working set; Root verified its identity, terminated it and observed 19.9GiB free afterward.
[Incident and process prevention](../../../docs/issues/diagnostic-shell-memory-20261019/REPORT.md). This late
diagnostic incident does not explain the historical three-minute startup or change
benchmark/acceptance state. 2026-10-19 author normal launch FAILED/apparently stalled; current
e612/SE2.14.2 bytes and logs preserved. Prior aborted batch S0 did not exercise normal Present.
Final native report/dump incomplete; synchronous dump writing is an unproven stall lead. Mandatory
agent launch-before-handoff documented. Corrected G0 now observed actual menu and later
graphics-hook progress with ordinary exit0 for exact original reporter-on and repeated reporter-off
cohorts; full QA remains FAIL for existing Animals/Border Rider/managed NRE findings. No causal
stall fix or performance saving established; original reporter=true restored with exact hashes/ABI.
Agent verification precedes any author test request. [Current startup
evidence](../../../docs/issues/startup-performance-20261012/REPORT.md#2026-10-19-agent-normal-graphics-startup-verification).
[Incident](../../../docs/issues/startup-performance-20261012/REPORT.md#2026-10-19-normal-launch-failure-and-verification-gap).
2026-10-20 measured current e612/SE2.14.2 G0: menu37.630-37.905s, menu private6.284GiB/WS3.402GiB,
sampled private peak7.868GiB; ordinary exit0 and graphics progress, rawQAFAIL retained. One warm
pilot establishes no saving or stall cause. All restoration/hash/nativeABI checks pass; historical
collector rounding error preserved and source-corrected in ed75. [Measured
result](../../../docs/issues/startup-performance-20261012/REPORT.md#2026-10-20-measured-current-installation).
Separate2026-10-20 catalog startup lead: Framework4,553ms index inside4,996ms HUD load.
Companion266d29ba verified-buffer/reopen fix passes58Python/103Core and production/static checks
offline; candidate remains nonpromotable on outdatedSE, no Unity timing claim. [Catalog
correction](../../../docs/issues/startup-performance-20261012/REPORT.md#2026-10-20-landscape-framework-catalog-correction).

</details>
### Staged SE 2.14.3 consumer qualification

Companion `9f975568` also builds the corrected parser against staged official 2.14.3: Game `a969c7f5`, Core `840ef049`; both targets pass static ABI/native checks with no errors/warnings. This is a separate data-only two-DLL candidate. Existing baseline artifacts and pending13 are unchanged. Version approval, exact package/currency and whole-cohort checks, locked rollback and actual G0 remain pending. Receipt: `_work/startup-resume-20261020-1/landscape-content-buffer-private-1/se2143-qualified-build-1/CLOSED_SE2143_QUALIFICATION.json`.
### Passive rollover field diagnostic source

The next diagnostic harness now records a bounded `rollover-witness.json` for
the stock startup NRE. It reuses the existing quarter-second view-model read,
keeps at most 16 recent and 4 following value records, and reads private scalar
fields only on the first matching Unity log. Output occurs once at Finish,
outside the producer lock, with a 16 KiB limit. No new hook, lazy getter,
gameplay mutation, retained game object or exception suppression was added.

Independent source review passed. The actual helper and `LogCapture`, with
explicit game/logger test boundaries, pass all 452 managed checks (the existing
385 plus 67 new cases). A first test attempt failed in a live temporary-file
census before C# output; that raw failure remains preserved. The narrowly
corrected watcher keeps strict final storage checks. The successful retry closed
with Job active count zero and stable source/environment bookends.

This records the earlier source-only qualification. The following actual build
and G0 results supersede its pending stages; no NRE fix is claimed.
Samples are quarter-second and post-log, fields are non-atomic, and identity
hash tags can collide. Unavailable scalars, incomplete windows, transitions,
inconsistent samples, thread/order differences and faults are inconclusive.
Raw QA failures remain unchanged. Evidence:
`_work/startup-resume-20261020-1/startup-rollover-field-witness-private-1/CLOSED_FOCUSED_TEST_READBACK.json`
(`55287f84`); source packet `8ad7012a`.
### Actual rollover diagnostic launch, 2026-10-20

Committed `b3e95777` full harness `0ff4f249` builds with zero warnings/errors;
BindingCheck passes 171 installed targets and current/staged static ABI passes.
All three jobs closed empty with stable inputs and environment values/types.
Closed qualification `81e73601` is under
`_work/startup-resume-20261020-1/startup-rollover-witness-runtime-qualification-preparation-1/`.

Actual G0 `byz-20261020-141934-bfde13` reached the menu in **39.1575-39.4220s**;
nearest process private memory was **6.384 GiB**, working set **3.462 GiB**.
There were 74 Updates and 60 later same-thread graphics-hook callbacks over
23.066s, then natural game exit0. Diagnostic-inclusive peak job commit was
8,690,040,832 bytes. This single current-installation diagnosis establishes no
new median, corrected-production improvement or pixels/input/audio acceptance.

**Raw QA remains FAIL**: Animals/known Border Rider refusals, stock rollover
NRE and two native report/dump pairs remain preserved. The diagnostic failed
its runtime purpose: raw Unity lines2389-2391 contain the NRE and both frames,
but `target_seen=false`, four recent samples, no post/event scalar data. The
artifact is inconclusive; no matched record does not mean no exception.

Actual BepInEx passes separate message/stack arguments through a lossy branch:
Error/Assert discard the separate stack, while Exception appends it. The dropped
stock listener payload was not retained, so no exact parser cause is proved.
A bounded original condition/stack/type capture is the next empirical step.
Separately, GraphicsStartup returns before the existing sample section; late
post-event sampling needs a bounded lifecycle correction. Neither finding is
an NRE cause or fix claim, and an unchanged rerun is not justified.

All6 restoration steps/29 actions, 5,012 hashes/5,111 listing entries, Saves,
native ABI32/14existingwarnings and lock release passed. All4 owned PIDs were
absent after closure; all29 selected source/tool pins stayed stable. Collector
raw3 retains QA failure while numeric data is complete. Production/settings
are restored and author handoff pending. Closed record `4f98dbc6`:
`_work/startup-resume-20261020-1/g0-rollover-witness-validation-1/CLOSED_READBACK.json`.

Framework0.3.3 also has its complete seven-file native offline package
(134,122 bytes), reusing qualified9f975568 DLLs. Package integrity passes;
native validation correctly refuses older liveSE. Review2efeeaaf/closed42844405
are in the staged qualification folder. No install or pending13 change occurred.
### Preconversion diagnostic correction, source qualification

The revised G0 diagnostic listens to the supported public Unity log event before
BepInEx converts its separate condition/stack/type arguments. It retains three
bounded original records plus one converted record and removes the exact callback.
Quarter-second sampling now continues through GraphicsStartup; graphics progress
still runs each Update. Six reviewed source/test files preserve the original log
filter, counters, exception and QA verdict. This does not correct the stock NRE.

Independent source review and one focused managed run pass: **540 PASS, 0 FAIL**
(385 existing plus 155 witness), exit0, empty stderr, 5.109s. Job active count was
zero, recorded handle closes returned1, and source/environment value/type bookends
were stable. Tests execute the actual helper and LogCapture with declared managed
Unity/BepInEx boundaries; embedded Tick/Arm ordering checks are source assertions.
They do not establish actual Unity lifecycle behavior.

Bounded exception prefixes are retained explicitly; private VM string contents
remain absent. Output is capped at16KiB, with original lengths, truncation and
copied-prefix sanitization facts. Incomplete/non-atomic/transition/thread/order or
detach evidence remains inconclusive. Full committed harness, actual event
metadata and new real G0 qualification remain pending; the preceding raw failure
is unchanged. Source packet5725c675 and closed focused receipt6ce40b09 are under
`_work/startup-resume-20261020-1/startup-rollover-preconversion-private-1/`.
No installed file, dependency approval or author-ready state changed.
### Original callback capture and exact frame correction

Full committed `abfba1d4` harness `25f65184` builds without warnings/errors;
maintained checker `efd3d310` passes172 targets. Current/staged static ABI each
passes one target with no broken links/errors/warnings. All three jobs close at
zero with stable source/reference/environment bookends (closed `cdd988ef`).

Actual G0 `byz-20261020-145701-e1fba4` reaches menu in **39.555-39.830s**,
nearest private memory **6.323 GiB** and working set **3.438 GiB**. Natural game
exit0 and collector raw3 preserve **OVERALL FAIL** (driver9PASS/1FAIL).
Restoration6steps/29actions/5012hashes/5111listings and29 selected pins pass;
the documented owned process scope is absent and the lock is free. Production
is unchanged. This is one diagnostic run, not a new median or improvement claim.
Closed `3a0fc1d5` is in
`_work/startup-resume-20261020-1/g0-rollover-preconversion-validation-1/`.

The tap records an intact Unity Exception4, condition76/stack161 UTF16 units,
without truncation/sanitization. Its two original frame lines use
`Method () (at <module>:0)`; rendered unity.log uses `at Method () [offset]`.
This proves the current classifier mismatch. Fourteen samples and confirmed
exact-delegate removal also verify the previous lifecycle correction. Scalar
capture still says no-match/inconclusive; the stock NRE cause remains unknown.

A minimal two-file correction retains Mono matching and accepts exactly the
observed raw two-frame grammar, complete identities/order, equal32hex module
IDs and exact boundaries. Independent source review and one focused run pass
**548/0** (385 baseline+163 witness), raw0/empty stderr/Job0 with stable source
and environment values/types. Existing actual G0 is the baseline negative;
no separate failing job was run. Receipt `fddc3e63`, packet `2a8ed534`:
`_work/startup-resume-20261020-1/startup-rollover-unity-frame-grammar-private-1/`.
New committed harness and actual field-capture G0 remain pending. No stock fix,
pixels/input/audio acceptance or production deployment is claimed.
### Successful field capture and current launch result

Committed `e6432f4a` harness `c58965dd` builds with no warnings/errors and passes
current/staged static ABI; the actual G0 preflight passes all172 maintained
metadata checks. Normal BindingCheck was reused unchanged. Two bounded build/ABI
jobs close at zero with stable source/reference/environment bookends. A UTF8
preparation read error is retained; no actual build was retried. Closed build
receipt `11be7c21` is under
`_work/startup-resume-20261020-1/startup-rollover-unity-frame-runtime-qualification-preparation-1/`.

Actual G0 `byz-20261020-150834-47988d` reaches menu in **37.862-38.129s**;
nearest private memory is **6.316 GiB**, working set **3.463 GiB**. There are
73 Updates and60 later graphics-hook callbacks over19.499s, followed by natural
exit0. Raw driver9PASS/1FAIL, **OVERALL FAIL** and collector3 are retained.
This is one diagnostic run, not a new median, speedup, steady residency or
pixels/input/audio acceptance. Existing plugin refusals, stock NRE and native
report/dump pairs remain preserved.

The diagnostic now captures the exact original Unity target once, with intact
condition76/stack161, available scalars, two pre-samples and four post-samples.
Contract/subscription/removal facts pass; no diagnostic fault. At callback the
published VM has managed-null HUD, Show_HUD_Troops=false, both structure values0
and a non-null empty string. The nearest pre-sample0.777s earlier has the same
identity tag/HUD state; first post9.085s later has a changed tag and a HUD.
The artifact correctly remains **partial/transition/inconclusive**.

Retained exact installed IL selects HUDmain.SetRolloverSelected in that branch;
reported0x15 is its entry, not a proven dereference. Post-report scalar reads
cannot identify the throwing receiver, its throw-time fields or initializer.
The remaining question is whether that rollover receiver was the observed
HUD-less VM and which initialization path exposed it. No stock NRE or original
stall cause/fix is established; another unchanged launch is not justified.

All6 restore steps/29 actions,5012 hashes/5111 listings,29 selected source pins
and108 production DLL metadata rows pass unchanged. The documented owned PID
scope is absent and the lock is free. Production/settings are restored; no
optimized cohort or SE update was installed. Exact SE2.14.3 approval remains
pending before promotion. Closed `b20cf6e4`:
`_work/startup-resume-20261020-1/g0-rollover-unity-frame-validation-1/CLOSED_READBACK.json`.
The preceding pending G0 stages are superseded by these actual results.
### Medium goods UI publication audit and source correction

The exact installed MediumGoods0.1.1 DLL `e39abdd2` has a concrete observer risk:
GoodsPanel.Update calls MainViewModel.get_Instance at its first instruction.
Eight bounded Cecil method reads confirm LibraryLoaded registers Integration.Update
with GoodsDriver; its LateUpdate forwards to the panel with only a disposed guard.
The separate EditingTrading getter also calls the singleton after grid visibility.
The one metadata job passes with unchanged11 input pins, raw0/Job0/typed closes1.
Closed `e500da79` and selected IL `cc4f39a3`:
`_work/startup-resume-20261020-1/medium-goods-installed-observer-readonly-1/`.
This proves the installed static route, not execution order or the stall cause.

Source0.1.2 removes those observer getter calls. A small typed reader validates
cached declared/private/static/exact-type publication metadata before hooks attach,
waits for the loaded flag and actual publication, and reads replacement values
without retaining a VM. Direct Update decisions use one captured VM; native
All/None forwards once then uses its supplied context. Trade policy, saves,
counters, assets and native algorithms are unchanged. Claude stewardship stays
recorded; this narrow correction follows the later author goal to work every issue.

Independent source review and one existing GoodsChecks build/run pass113 assertions,
no warnings/errors, raw0,3.484s/Job0/typed closes1,52 stable input pins and unchanged
environment values/types. Actual reader runs against a declared managed VM boundary;
real shipped publication fields are checked as metadata. Native GoodsPanel/AllNone
UI behavior is not executed. No separate old failing job was manufactured; the
installed IL supplies the old path evidence. Focused closed `cb47b7d0`, packet
`4a3b7562` under `_work/startup-resume-20261020-1/medium-goods-published-vm-*`.

The separate Goods0.1.2 package is now offline-qualified from committed c0d69a1f:
one actual production compile against staged official2.14.3, zero warnings/errors;
candidate ABI1/0errors/0warnings and proposed ABI32/0errors/15 retained warnings.
Eight actual compiled readiness methods and exact version/provenance match.
DLL7bd83010/info75d8b0c7 have explicit replacement hashes; four bounded Jobs
closed with stable source/ref/environment bookends. Closed c3588f5c and Root
readback ae250294 are under `_work/startup-resume-20261020-1/medium-goods012-se2143-production-package-execution-3/`.
Preparation/controller failures remain preserved and were not SDK attempts.
Live Goods0.1.1, live SE2.14.2 and immutable pending13 are unchanged. Exact2.14.3
approval, current coordinated selection, locked deployment and actual installed
launch remain pending; native UI/coexistence, NRE cause and latency benefit
remain unverified.
## Current S2 startup exceptions: finite offline readout, 2026-10-20

The actual current-cohort S2 run captured two complete null-read AV report/dump
pairs, continued through every movement leg and exited naturally with code 0.
The first report's 31 mapped module/RVA frames match prior G0 and S1; the second's
18 mapped frames match S1, with only one later Unity loop frame differing from
G0. This is recurring exception evidence, not a new terminal-crash diagnosis.
Faulting JIT addresses remain unmapped to a PE module or managed method.

One new bounded offline cdb inspection of the second dump observed the actual
fault: `cmp dword ptr [rax],0`, with RAX/RCX null. Preceding instructions loaded
the receiver from `[RSI+0x1328]`, a signed Int32 from `+0x2AC8`, and another
reference from `+0x1B50`, before a call through R11. The shipped
CrossThreadRolloverUpdate IL loads HUDmain, xThreadStruct and xThreadString before
HUD_Main.SetRolloverSelected(Int32,String). That ordered shape supports a join
hypothesis; the captured JIT method, runtime named-field offsets and call target
have not been bound. It is stronger evidence than post-log global sampling,
while still not establishing the NRE's cause or a corrective patch.

Raw cdb exit0, source/dump/settings bookends and process/Job handle closes are
retained. The debugger's directly polled commitment and the outer Job peak
counter differ; explicit membership in that owned Job was not queried. Neither
escape nor aggregate-cap enforcement is independently proved. Review this
accounting before heavier debugger reuse; do not promote the observation into a
fully qualified resource envelope. No second debugger, heap scan, symbol server,
game launch or runtime change was performed.

Text readout `81eb4916` and the debugger readout `f6289dd2` / closed `6198dc37`
are under `_work/startup-resume-20261020-1/s2-av-text-readout-1/` and
`s2-second-av-cdb-job-1/`. Existing translation/static-initialization evidence
remains a qualified lead. The original author's incomplete startup stall,
causal ownership and interactive latency benefit remain unresolved.
## Proposed 18-file update: offline compatibility, 2026-10-20

A new coherent candidate contains the unchanged thirteen required dependent
payloads plus Roster 0.1.6, Goods 0.1.2 and HopliteBalance 0.3.1. Its eighteen
DLL/metadata files total 1,259,553 bytes; no atlases are copied or converted.
Every destination is unique and has a fresh installed preimage. The maintained
bundle parser selects the same thirty-two assembly bodies checked offline.
Existing held packages and the game installation remain unchanged.

The whole projected cohort against official staged SE 2.14.3 passes with
32 targets, zero broken references/errors and the same fifteen prior warnings.
A separate execution of the existing SDK checker passes all eleven contracts
against that exact staged SE and game assembly, without recompiling tools.
These are joined offline results, not an invocation of the maintained all-in-one
installer gate or evidence of a successful launch. Both bounded Jobs reached
zero active processes with successful handle closes; their 188/203 input and
persistent environment bookends stayed exact.

The package retains the qualified Heraldry FastHash candidate. The later digest
reuse compiler projection is excluded. Framework 0.3.3 remains a separate locked
native installation, preserving its pointer/config/receipt contract, followed by
its own G0 measurement. This avoids conflating its catalog change with the first
update. No in-game loading, RAM or placement improvement is established here.

Static receipt `9207d87a` and coherent manifest `5d898961` are under
`_work/startup-resume-20261020-1/main18-offline-cohort-qualification-1/`;
the joined SDK receipt `d4ee8529` is under `main18-sdk-contracts-1/` in the same
parent. Installation still requires approval for SE 2.14.3, fresh maintained
dependency/cohort gates and the shared lock/rollback transaction. Actual silent
G0, placement measurements and native gameplay verification precede any author
handoff. The original startup and per-action slowdown issues remain open.
## October21 installed main18: actual launch and bounded runtime checks

Official SE2.14.3/5cb1c33b plus frozen18 manifest5d898961 is installed. Actual
Preview0.1.15/6d904c3e already contains C1's immutable metadata index and bounded
DDS-header route; older source-only paragraphs above are historical. Units is
0.1.74/9a49091d; Heraldry79277508 contains FastHash. Digest reuse is still held.
All32 installed assemblies pass native ABI with14 unchanged overlap warnings;
the eleven SDK contracts also pass. Existing configuration and unrelated files
are preserved. The installer failure and exact typed-null repair are recorded
in DEP-TXN-01 rather than concealed as a successful first attempt.

Actual silent G0 byz-20261021-162752-12d9ff used the committed f4c645b1/f93fde9a
harness, ordinary muted windowed graphics on a never-activated private desktop,
180s outer/90s driver,12GiB cap and unchanged11GiB startup/4and8GiB kill floors.
The external menu observation interval is28.7317273–28.9922177s. Nearest process
memory is6.482563GiB private and3.607010GiB working set. Sampled private peak is
8,937,730,048B; authoritative Job committed peak is reported separately in the
closed receipt.79 Unity Updates and60 subsequent render-hook callbacks over
17.209s passed; this does not prove pixels, Present completion, audio or input.

The game exited naturally0. All six restoration steps/30 actions succeeded,
5,011 protected hashes and5,111 other listings matched, Saves remained unchanged,
all owned processes exited and the lock released. Raw overall remains FAIL:
Animals refuses the unreviewed SE; the known Border Rider Preview guard also
refuses. Five exception blocks include echoed versions of that refusal.
SE also emitted a native read-null access-violation report/dump while the process
continued to exit0. Its cause and first-chance/unhandled origin are unestablished.
Preserved artifacts are not dismissed by a successful menu observation.

This first new-cohort observation is uncontrolled-cache. Earlier runs and
preflight hashing warm files; the old37.6–37.9s median belongs to a different
cohort. No repeated median, cold-launch, memory reduction or causal DDS/SE claim
follows. Current Framework0.3.2's catalog stage still records4,695ms for86,392
resources; its enclosing HUD-pack5,182ms is inclusive and must not be added.
Subsequent Framework0.3.3 installation/launch is a separate controlled change.

Actual S1 completed all69 placements and both identity/owner/HP readback phases;
PERF-02 remains open for14 over-limit Byzantine windows. S2 measured all11 keys
on8 clean legs, with8 required writer/gait gaps. S3 reached ordinary FreeBuild
but refused native Keep creation before employment. These remain separate
coverage facts, not full-game acceptance. See the linked placement, speed and
economic audit records.

Closed evidence under `_work/startup-resume-20261020-1/resume-20261021-2017-1/`:
`g0-main18-1/CLOSED_READBACK.json`, `s1-main18-1/CLOSED_READONLY_ANALYSIS.json`
(c72fb6b5), `s2-main18-1/CLOSED_READONLY_ANALYSIS.json` (c2600103), and
`s3-economic-main18-1/CLOSED_READONLY_ANALYSIS.json` (7a0359ba).
Author handoff remains pending the raw diagnostic failures and visual/feel QA.
## October21 Framework0.3.3 installed and actual launch measured

The separate committed9f975568 Framework0.3.3 correction is now installed:
Core840ef049, Gamea969c7f5, info2a944117 and ownerreceipt57e45022. The maintained
ABI transaction wrote exactly four targets with locked journal, preimages and
rollback. Whole installed native ABI passes32targets/0errors/14unchanged
warnings, owner verification passes, and pointer25961565/config6680871e plus
the complete SE5cb/main18 remain exact. Build child settings were confined to
the child environment; persistent environment values/types were unchanged.

Actual silent G0 byz-20261021-165650-7c660a used the same f4/f93 harness,
collector and11GiB start/12GiB job cap/4and8GiB kill floors/202GiB disk guard.
Menu observation is27.9636005-28.2268281s. Nearest private memory is6.191124GiB,
working set3.334629GiB; authoritative Job peak8.234589GiB and game working-set
peak3.830738GiB.84UnityUpdates and60later render-hook callbacks over16.824s
passed. Natural exit0, complete restoration, exact source/control bookends,
absent owned processes and released lock are verified.

Only the four Framework inventory entries differ from the preceding main18
baseline. First menu observation is0.765390s earlier; polling permits a
0.504899-1.028617s difference. Catalog indexing still takes4,457ms for86,392
resources (previous4,695ms), enclosingHUD4,903ms (previous5,182ms). These are
nested timers. This modest single comparison does not establish causal,
repeated or cold-cache savings; the remaining catalog cost needs investigation.

Raw overall remains FAIL:9PASS/1AnimalsFAIL, with the known Border Rider
rejected-art guard and native read-null report/dump retained. Natural exit0
does not dismiss that diagnostic or establish its origin. No pixels, completed
native Present, audio/input, whole-atlas readiness or gameplay acceptance is
claimed. PERF-01 and author handoff remain pending their outstanding gates.
Closed local evidence: `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/framework033-install-1/CLOSED_INSTALL_READBACK.json`
and `g0-framework033-1/CLOSED_READONLY_ANALYSIS.json`, SHA256 `8667e5c75e2bf7b1438f9f33b1f43a6eebbf2f4eb17aff4213ce3ea4bf4382d0`.
## October21 retained native exception comparison and offline limit

Read-only comparison of main18 G0, S1, S2, ordinary-economic S3 and the later
Framework0.3.3 G0 finds one new native read-null report/dump pair in each run.
All have64 frames with the same31 mapped Mono/Unity module-relative frames.
Actual dump exception contexts show `cmp dword ptr [rax],0` (`83 38 00`) with
RAX and RCX zero. The captured64-byte code neighborhoods agree after masking
absolute address literals; their RIPs have no listed PE module attribution.
These observations do not identify a managed method or responsible plugin.

Report creation occurs4.468-4.861s after launch,13-20ms after the
GetRadarFromFile detour-success log and480-611ms before the first lookUpText
detour-success log. Exact released2.14.3 source4014ca67 places first translation
Hook construction/trampoline generation in this interval. This is a supported
initialization lead; the inspected setup contains no explicit null probe and
its exact faulting JIT method/operand owner remains unresolved. Current Unity
logs have no original NullReferenceException block for these five events.

Tagged2.14.3 handler source writes the selected exception report/dump and returns
EXCEPTION_CONTINUE_SEARCH. It records no first/second-chance or eventual handler
disposition. The independently recorded natural exits0 do not erase the native
exceptions or establish their cause. The native diagnostic remains open.

Bounded offline JIT-resolution feasibility stops: all five dumps omit the exact
eight-byte operand slot referenced by their captured code. Their Mono module
records share one PDB identity; the corresponding PDB is absent from the checked
runtime sibling and recorded build locations. The pinned Mono file is6ef9f938;
no file/product version resource or exact Unity-fork JIT table layout authority
was established. Earlier generic Mono layout comparisons remain leads only.
No assumed table/pointer search, debugger, new capture, hook, build, game launch
or dump copy was performed; no runtime correction follows from this readout.

Closed local evidence is under `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/native-av-readonly-1/`: `COMPARISON.json` (2072790f),
`TIMING_AND_FINDINGS.json` (df44df3e) and `MONO_JIT_FEASIBILITY.json` (40991277).
Raw reports/dumps remain preserved outside this sanitized comparison.
## 2026-10-21 offline catalog phase profile

State: **offline profile qualified; production Mono cost remains unresolved**.
The installed Framework0.3.3 G0 still records4,457ms indexing86,392 resources.
A separate net481 desktop-CLR probe now subdivides the exact production Open
source through a private profiling overlay. This was one clean SDK build,
23 existing reader/boundary checks and one actual pointer/catalog Open;
no game, native hooks, installation or production source change occurred.

All86,392 resource fields and sorted category/ID digests match the previous
production-catalog qualification. The actual files contain83,394 graphics
records and2,998 source-media records. Five metadata inputs total66,971,259
bytes; nine installed parser dependencies and source/input/emitted bookends
remain exact. The observer records at most eight file reads and two whole
record loops, with zero drops and no per-record timer or logging.

| Exclusive work inside the desktop Open | Observed ms |
| --- | ---: |
| Resource construction, validation and dictionary population | 1,023.319 |
| JSON parsing | 428.800 |
| Existing SHA verification | 35.770 |
| Metadata reads | 20.366 |
| Encoding validation | 3.266 |
| Remaining Open work | 23.584 |

The inner Open totals1,535.105ms; the existing outer host timer records1,538.743ms.
These are nested measurements. The resource loops account for66.66% and JSON
parsing27.93% of this desktop observation. Source inspection identifies repeated
JSON property extraction, identity checks, lexical path normalization, supported
format/hash/dimension validation and two dictionaries in the loops. Their
individual contributions are unmeasured. Open already avoids per-resource
filesystem stat calls and performs no image decode.

Desktop CLR and Unity Mono can choose different SHA256.Create providers and
have different parser/JIT/GC costs. The probe did not capture the actual hash
object type. These phase percentages cannot be assigned to the installed
4,457ms interval, and fast desktop hashing does not rule out a Mono-only hash
cost. The entitlement boundary is injected; no Steam/Unity/SE lifecycle evidence
follows. One source-only next step is bounded production per-manifest/whole-loop
phase diagnostics, including actual SHA provider and runtime/parser identities.
That requires a separate reviewed release; no speculative optimization or
unchanged G0 repeat is justified by this profile alone.

Hospitaller remains installed0.1.3.1 (2505103b) with a2,963.2ms load-marker
interval in the current G0. Its committed single-buffer PNG correction is still
uninstalled. The current0.1.4 project includes other appearance/bank/lifecycle
changes, so building it would not isolate that correction. The eager texture,
material and sprite work remains; eliminating one duplicate read does not prove
removal of the full startup interval.

Closed local evidence: `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/content-open-profile-source-plan-1/`,
CLOSED_READBACK.json (56b24927), PROFILE_INTERPRETATION.json (a927c095),
source preparation01605c28 and resource/input planf67ff3e1. All three bounded
jobs ended with active count0 and successful process/job handle closes;
persistent environment values/types were unchanged. Raw measurements and
runtime/provider limits are retained. PERF-01 remains open.

## October21 Heraldry 0.1.4 installed: placement result is separate from startup

The fixedFramework0.3.3/SE2.14.3 cohort now includes the one-DLL Heraldry0.1.4
replacement53bda65a, installed from28be1944 through the locked ABI transaction.
Actual baseline/candidate S1 launches, restoration and nativeABI32/14warnings
are closed. Thirty-two identical protected DDS page pairs show caller-capture
median35.4938→17.23395ms while independent preupload verification remains.
Candidate8/39placement windows still exceed100ms, worst218.7016ms; raw QA/native
and metadata/guard issues remain OPEN. These S1 scenario durations and small
memory differences do not measure startup/menu savings. See the
[measured placement closeout](../placement-freeze-20261012/REPORT.md#october21-installed-heraldry-014-actual-fixed033-comparison)
for exact assets, scope nesting, randomized-bank/cache limits, production capsule
qualifications and remaining acceptance. PERF-01 stays OPEN.
## October21 S3 partial placement observation remains a fixture failure

One maintained S3 on SE5cb/Framework033/Heraldry53b used qualified source04be4ee1
and fresh harness1d3f1ebd. Six fault-free scalar snapshots show the typed
placement-blocked getter flipping during validation; they do not establish the
actual native branch/receiver or Original call count. Raw8PASS/2FAIL/1required
SKIP and the native AV pair remain preserved. Natural exit0 after37.8804s,
6.786079GiB peak job commit and full restoration/owned PID absence/free lock
are verified. These S3 measurements do not measure startup/menu improvement.
The [S3 closeout](../../../runtime/economy/DEPOSIT_HOOK_AUDIT.md#october21-one-s3-partial-prefab-observation-on-fixed033heraldry014)
records exact producer ordering, default ForceBlock semantics, bounded static
mapper60 conditions and the remaining measurement boundary. PERF-01 and
economic/Garrison acceptance remain OPEN.
## October21 missing plugin metadata: packaging decision remains open

Exact official SE2.14.3 source4014ca67 confirms that a valid loose-folder
info.json admits an asset provider. Manifest1 (BepInEx) does not disable that
path. Registration indexes the folder and can register Override/Patches,
Locales and Scripts/init.lua; AssetMode Local only suppresses global Override
indexing. Missing metadata therefore cannot be corrected as a display-only
change. No direct Bep config rewrite appears in this loader path.

Saved S3 inventory/log evidence retains all three missing-info errors. Audio
contains DLL+BowShots.dat, Hoplite one DLL, and Heraldry339 flat files including
333 DDS pages; none has the special registration subtrees. Heraldry is a shared
art helper, without an established separate Bep plugin loading row. Adding its
metadata creates a new provider/lobby entry. Audio/Hoplite metadata can override
their existing Bep lobby declarations. Omitted NetworkMode defaults clientside,
whereas bare Bep plugins currently use gameplay-affecting fallback. Every new
asset registration also changes the aggregate GUID/version hash, even with
explicit NetworkMode1 and Local mode. Manifest1/Local/NetworkMode1 with exact
owned GUID/version and no update URL is only a conservative proposal, requiring
a packaging/network-policy decision and later compatibility validation.

No metadata was added or activated; no build/runtime/network test occurred.
Bow-only and10% hurt-filter policy/quarantine remain unchanged. These errors
and PERF-01 stay OPEN. Exact source paths/lines, defaults, inventory hashes and
uninstalled proposals are frozen at
`_work/startup-resume-20261020-1/resume-20261021-2017-1/`
`se2143-missing-info-source-audit-1/CONTRACT_READBACK.json` (18d6d82d).
## October22 Framework 0.3.4 installed: actual Mono catalog phases

State: **INSTALLED; actual menu/normal exit and restoration verified; raw QA
FAIL / PERF-01 OPEN**. The three-target maintained transaction installed
Game0.3.4 (528c76f8) from companion source1372a5aa, info metadata and the native
owner receipt. Installed Core840ef049, SE2.14.3/5cb1c33b, Heraldry0.1.4/53bda65a,
content-library pointer/config and unrelated DLL/config bytes remain exact.
The version retains AssemblyVersion0.3.3.0 and sets FileVersion0.3.4.0.

One original committed Game.csproj production build and the mandatory checks
closed before installation: Python58, Core103 existing assertions plus22
maintained diagnostic cases, source/history policy, public API/normalized body
qualification and candidate/projected32 native ABI. The pre-existing Cecil
reference warning remains recorded. Raw parity diffs89/1/1 are preserved and
reviewed against the scoped diagnostic/version changes; they are not raw PASS
results. The original checks capture was path-only for its owned generated
Core reference; its terminal content/provenance limitation remains explicit.
The production build hashed actual Core6sources/113references and
Game20sources/136references before their respective Csc invocations. No full
SDK import/runtime dependency closure is claimed.

The installed diagnostic publisher is bounded per service to two publications
of at most11lines each, including fresh/write-only records and capture-fault
notices. It retains existing catalog checks, retries and result/exception
identity; identical full exception stack text and zero timing overhead are not
claimed. This G0 observed one closed publication, not exhaustive Mono fault or
retry coverage. All86,392 resources loaded:83,394 graphics and2,998 sources.
Open measured4,465.9315ms; the existing outer ready marker reported4,467ms.

| Exclusive work inside this Mono Open | Observed ms | Share of Open |
| --- | ---: | ---: |
| Row construction, validation and indexing | 2,521.6505 | 56.46% |
| JSON parsing | 1,304.7881 | 29.22% |
| Existing SHA verification | 574.0711 | 12.85% |
| Metadata reads | 53.1837 | 1.19% |
| Encoding validation | 5.3571 | 0.12% |

These phase totals sum4,459.0505ms. The6.8810ms remainder includes uninstrumented
work and possible observer overhead; it does not measure observer overhead by
itself. The65,381,595-byte graphics manifest accounts for560.7968ms hashing
and1,283.9651ms parsing; graphics rows take2,445.7899ms. The1,587,851-byte source
manifest takes12.9832ms hashing and20.7235ms parsing; source rows take75.8606ms.
The106-byte pointer,232-byte selection and1,475-byte library manifest also
completed. All five metadata captures are nonlegacy/completed, both row
captures completed, and faults/capture_faults/dropped are all0.

Runtime identity is Mono/4.0.30319.42000 with mscorlib4.0.0.0 and
System.Text.Json10.0.0.12. Actual hashed manifests report
System.Security.Cryptography.SHA256Managed in mscorlib; pointer/selection
report provider not-requested. The Framework runtime census matches Game528c,
version0.3.4 and informational source1372. Its captured log source has no
Error/Fatal/Warning. This is a measurement of the existing work; no optimization,
allocation-zero, absence of harmful effects or startup saving follows.

The private-desktop, windowed/muted graphics G0 reached the typed menu within
the external poll interval28.8520829-29.1171269s from launch. The nearest sample
records6.107372GiB private/3.281582GiB working set. Sampled process peaks are
7.831997GiB private/3.720222GiB working set; the separate runner records
7.901264GiB peak Job commit and3.751884GiB game working set. There was no memory
floor stop. Natural game exit0, all30restore actions,5,011protected hash and
5,111listing comparisons, lock release and seven owned PID absences are closed.
Current108DLL/32plugin cohort and selected source/tool/control pins remain exact.

Raw OVERALL FAIL and collector exit3 remain authoritative: the unmatched
ANIMALS_REFUSED error, known Border Rider contract refusal and five captured
Unity exception blocks persist. Several blocks are echoes of the same known
exception in diagnostic summaries; no scanner verdict was rewritten. Three
missing-info asset-provider scan notes remain. A new native0xC0000005 null-read
report and46,259,518-byte dump are preserved despite natural exit0. Dynamic/JIT
addresses followed by Mono/Unity frames do not identify a faulting Framework
method or establish causation. Whole ABI before/after remains32/0errors/14exact
known warnings; the attached temporary harness makes the runtime guard count33.

The DX11 entry witness plus71Unity Updates and60later same-thread Present-hook
callbacks establish bounded progress. They do not prove pixels, completion of
a Present, audio, input, editor/simulation behavior or visual/feel acceptance.
The historical033 ready marker was4,457ms and its menu interval
27.9636005-28.2268281s. Its harnessf93 differs from current1d3f, and the cohort,
cache and resource state are not matched controls. These are descriptive
observations, not a causal comparison or regression/performance verdict.

Closed local evidence is under `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/`: Framework034 install
`framework034-install-1/CLOSED_INSTALL_READBACK.json` (cd6b8603), production
`content-open-profile-source-plan-1/framework034-production-qualification-1/`
`CLOSED_READBACK.json` (e278ed16), and G0 `g0-framework034-1/`
`CLOSED_ACTUAL_G0.json` (312ee335), `CLOSED_READONLY_ANALYSIS.json` (b7a5a462)
and `measurement/MEASUREMENT.json` (d52eb177). Persistent environment values
and types remain unchanged. PERF-01, native/QA defects and author acceptance
remain OPEN. Any optimization requires a separate supported proposal and
qualification; no additional implementation or game run was made for this
read-only closeout.
## October22 UTC S3 target-cell capture still leaves setup unresolved

The current SE5cb/Framework034/Heraldry53b S3 closed with six complete fixed-cell
records:0x8000 IsLand/Free, border mask0 and height8 matching fixture8. Native-
consistent footprint25/4/4 does not identify a refusal branch, missing cursor
setup or native footprint origin. Raw8PASS/2FAIL/1requiredSKIP and native
artifacts remain; natural0/full restoration/all seven owned PIDs absent are
closed in receipt2029856c. The [target-cell evidence and bounded native proof](../../../runtime/economy/DEPOSIT_HOOK_AUDIT.md#october22-utc-target-cell-s3-complete-samples-fixture-still-refused)
retain exact hashes and the qualified-public-getter limit. Employment, Medium,
economic/Garrison acceptance and PERF-01 remain OPEN or untested; no new
performance result, fix or unchanged runtime rerun is claimed.
## October22 UTC paired hash-text scan: keep Framework 0.3.4 installed

State: **private offline semantics qualified; no 0.3.5 promotion**. A proposed
indexed lowercase-hex scan replaces only the LINQ Any check inside
ImportedResource. The64-character rule, field/error precedence and message,
parser, actual metadata/payload hashes, source distinctions and atomic
publication are preserved. Canonical framework source/version and the installed
Framework0.3.4/Game528c/Core840e cohort were not changed.

One bounded ten-job desktop .NET Framework net481 sequence compared committed
1372a5aa baseline source with the exact private overlay. Both variants used the
same nine new constructor/reader cases inside33maintained reader assertions,
plus23established boundary cases. Both passed all56checks and the complete
86,392-resource field/category digests, category/editor/world fields, selected
payload lookups, image hash and missing-resource exception checks. Actual Csc
captures contain12sources/19references each, with stable before/after bytes.
No full SDK import/runtime byte closure is claimed.

Four separate sample processes used fixed ABBA order. Each performed one warmup
and two measured fresh-library Opens, giving four observations per variant.
Catalog references ended before the next sample's untimed GC. The timed Open
excluded digest walks and report serialization. The results are desktop CLR
counters, with process/AppDomain background work, fixed counter overhead,
forced-GC, warmed-cache/JIT and finite-order limitations.

| Per-Open observed range | Baseline | Private indexed scan |
| --- | ---: | ---: |
| Elapsed ms | 1,398.6587-1,539.6019 | 1,381.1324-1,510.8926 |
| Process CPU ms | 1,421.875-1,515.625 | 1,375.000-1,500.000 |
| AppDomain managed allocated-byte counter | 499,542,528-499,598,176 | 496,715,112-496,740,160 |

All four candidate allocation-counter values are below all four baseline
values, separated by at least2,802,368bytes (2.6725MiB). This is a narrow offline
counter observation, not an exact per-enumerator allocation, retained/native
memory or game-RAM attribution. Elapsed/CPU ranges overlap and median
differences are within baseline spread/counter resolution. The predeclared
speed criterion therefore yields **NO_SUPPORTED_CPU_BENEFIT**. Neither these
medians nor allocation bands establish Mono or startup savings.

The reviewed decision is **KEEP034INSTALLED**. Do not promote the proposed0.3.5
for startup on this evidence. The prior actual0.3.4 Mono4.466s catalog Open and
28.852-29.117s menu interval remain separate measurements; the private desktop
experiment does not replace them or alter their raw QA/native failures.

All ten jobs exited0 with active counts0 and typed handle closes1. The sequence
closed in35.187346s (29.877399s summed jobs), with296,484,864-byte peak process
commit,310,439,936-byte peak Job commit and16,318,464-byte conservative owned
allocation, below the existing caps. All30recorded PIDs were absent and the
owned command-domain check was empty; input/emitted pins and persistent
environment values/types held. No installation, native/Mono/game launch or new
runtime measurement followed. The SDK window was returned to the owner.

Exact local evidence is under `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/content-open-profile-source-plan-1/`
`framework035-paired-offline-plan-1/`: `CLOSED_READBACK.json` (1bf178d8),
`ROOT_REVIEWED_INTERPRETATION.json` (dea1c7a1), `ADAPTER_FREEZE.json` (90707bec)
and per-side Csc/emission/fixture/catalog/sample receipts. The e129draft closure
assumption is preserved separately; before execution the reviewed correction
used GetExitCodeProcess rather than treating every opened process object as
live. No active process was killed or retried. PERF-01, native/QA defects and
author acceptance remain OPEN; no author-ready handoff is made.
## October22 UTC actual Imperial Garrison editor route

All four S4 checks pass on the actual installed Garrison6e40723b/SDKed3b4af6,
SE2.14.3/5cb and Framework0.3.4 cohort. The maintained silent run
`byz-20261021-205007-d15f47` invokes the exact already-bound production button
handler body, establishes its cursor, places an ordinary Barracks and then a
distinct Imperial Garrison through the native mapper route. This is internal
handler/native-placement verification; desktop clicking and Noesis input hit
testing were not exercised. Installed production plugins were unchanged by this
test/admission continuation; the temporary harness and controls were restored.

Harness source `58907f7cf4d459880a0cc1c9fdf4345e35659cd3` produced the494,080-byte
DLL `a75bfa68957a222abb54be2a00a7e7994d2032af7dec514151fb4c4d0d75925a`.
Its current-source suite passed908checks, including53S4cases; both GuardTests
and harness compiler source/reference bookends matched, build warnings/errors
were0/0, BindingCheck passed172targets and the harness ABI passed1/0/0.
The [closed SDK receipt](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-s4-publication-sdk-1/CLOSED_CANCEL_SENTINEL_SDK_PASSED.json)
is3928dca7712a2a92d84b41ff569e90028436cadfbb0b1a479a44d49b4b7a66cb.

The eight native parts have independent live, owned identities. Ordinary main
slot/global1 is type9 at382,382, scale5, alive2 at simulation ticks120/121.
Its grounds2/3/4 have types57/58/56, locations387,382 /382,387 /387,387 and
parent1. Custom main5 is at414,414 at ticks123/124, with grounds6/7/8 of the
same three types at419,414 /414,419 /419,419 and parent5. Owner is1 throughout.
The production identity getter classifies main5 as custom and main1 as ordinary;
the ordinary registry remains1. Main1 and its three unchanged grounds were
independently reacquired after the Garrison at tick124.

The41captured events contain three distinct starts: sequence1 mapper87/result87,
sequence22 mapper0/opaque result-1, then sequence23 mapper87/result87. The reset
observation captures action0 once at tick121, across sequence21 to22; that same
scalar is classified. The opaque-1 is an observed clear sentinel, not a declared
native-success code. A fresh production trace records entry, native-unpaused,
begin and cursor-armed. Custom public Build captured Pre28 and original-input
echo Post39 both carry mapper87/player1/top-left414,414/size5/free=true/Unknown1=0.
These differ from the ordinary native control's free=false/Unknown1=15. Custom
mapper commit observations40/41 have SkipOriginal=true. The nested Build/spawn
records precede our mapper-Pre observation because of subscriber ordering;
captured Pre and echo Post do not prove final Original arguments or absence of
later subscribers. All five observers detach with0in-flight copies,0faults,
no overflow and no cleanup reason.

The preceding failures remain preserved. Admission first needed the typed
memory-loaded game owner; exact Cecil0.10.4 round-trip evidence then reproduced
preserved-MVID token remapping, leading to the finite12-member/3serialized-body
qualification. The fixture's old56/88reservations were outside the native map
diamond; the current17-square376/408reservations retain every native bound,
tile-ID, occupancy and walkability check. Finally, the reset classifier's
nonnegative-result assumption was corrected only for the actual-1clear result;
fresh epochs and the separate nonnegative arming rule remain required. Earlier
closed failures3e4ea308, e37d2722,7959dd5a,1f3ef760 and8e5d89bd remain under the
corresponding S4 evidence roots; no raw failure was rewritten as a pass.

The entire run remains raw OVERALL FAIL:12PASS/1FAIL/0SKIP, solely the existing
Animals dependency refusal. The known Border Rider contract refusal,
missing-info notes and native access-violation report/dump remain unresolved.
Natural exit0 does not establish that the native exception is harmless.
Root's [terminal closure](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s4-cancel-clear-native-1/CLOSED_ACTUAL_S4.json)
is8e9b22ee46c9e2d9e07a18353592db573c908f54c8fd02ceb5044f1eeedc0247:
254source/tool/cohort pins exact, all30restoration actions verified, all seven
owned PIDs absent,0visible-window hits and no memory-floor stop. The independent
[raw readout](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s34-native-prep-1/closure-prep/S4_ACTUAL_PASS_INDEPENDENT_FACTS.json)
is dbe9ecea68e8274c1c413b73914cc16d15e1cd28740284e207833c8c3855aedc.

S-GARRISON-01 remains OPEN. Author GUI clicking/hit targets, appearance/cursor
artwork, elevation/flattening, actual Skirmish resource rejection/payment,
recruitment, rally, save/load and audio acceptance are unverified by this run.
S3 employment, other Garrison work items, native/QA defects and performance
issues remain OPEN or unchanged; this is no new loading/memory comparison or
whole-project acceptance.
## October22 current native reports and reporter-setting coupling

State: **OPEN; no fault owner, eventual exception disposition or correction
established**. Read-only checks of the installed Framework0.3.4 G0 and the
passing production Garrison S4 preserve the same normalized null-check machine
signature as the earlier comparison: `cmp dword ptr [rax],0`, with RAX/RCX zero.
Both current dumps omit the exact eight-byte operand slot. Natural exits0 and
later successful placement do not resolve the native exception.

Official SE2.14.3 source4014ca67 additionally couples
`EnableNativeCrashHandler` to a detour of the game's AV handler
(`BulkVEHDetours.cs:23-33`). The source describes the original routine as
fail-fast and replaces it with `xor eax,eax; ret` when enabled. That description
has not been independently established by decoding the original routine.
Saved logs show the specific detour enabled in both runs, after the initial
report was created:

| Saved run | Report filename time | Specific AV-handler hook enabled | Interval |
| --- | --- | --- | --- |
| Framework0.3.4 G0 | 19:02:27.318 | 19:02:31.041 | 3.723s |
| Garrison S4 | 20:50:28.958 | 20:50:32.275 | 3.317s |

These local-clock report-creation and log timestamps do not measure the exact
hardware-fault instant. They show that the later detour cannot establish how
either initial AV was handled. Any future reporter-toggle comparison must
account for both reporting and this later game-handler detour. The reporter
continues to return `EXCEPTION_CONTINUE_SEARCH`; it records no eventual handler
outcome. No exact source-to-installed native-DLL execution correspondence or
contemporaneous handler ordering is established here.

No speculative Mono-table search, debugger, SDK, target assembly loading, game
launch, installation or dump copy occurred. The existing native diagnostic
remains open; this evidence creates no separate issue or runtime correction.
[Closed local readback](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/native-av-readonly-analysis-1/CLOSED_READBACK.json)
has SHA256
`1518b9e97f4b7007bed84d89d65903f0a741c066429d463dc54078c057fe1455`;
its pinned children preserve current dump, source, configuration and log evidence.
## October22 Heraldry 0.1.5: committed source and static qualification

State: **source/build/API/ABI qualified; candidate not installed**. Installed
Heraldry remains0.1.4 (`53bda65a`). Commit
`cd2f122c0a631ef6daea8493ec27f5ac89827d19` makes standing capture consume the
same verified colour buffer supplied to DDS upload. It removes the later
colour-file reopen while preserving validation/order, transactional publication
and failure cleanup. The prior actual-class fixture reproduced upload-A with
capture-B on the old path and capture-A on the correction; its Unity/SE upload
and diagnostic boundaries remain controlled. This does not establish a cause
or improvement for the measured startup stalls.

One original Heraldry project net481 build produced candidate
`c331b72edaa58c98fe3b39344a8f850aa7369c10de02749e136228f8d3ff0556`
(67,072bytes), product/file0.1.5/0.1.5.0, AssemblyVersion0.1.2.0 unchanged.
The build had0warnings/0errors. All17 public/protected API rows match installed
0.1.4; full ArtEvidence metadata checks221PASS; candidate ABI1target/0errors/
0warnings and projected current-cohort ABI32targets/0errors/14warnings pass.
Actual Csc used10committed sources plus2generated sources and16references;
actual arguments equal the before/after hash capture, with all references
preheld. SourceRevisionId is cd2f. The separately observed SourceLink debug URI
points to later documentation HEAD e836; its ten manual-source leaf bytes match,
but no full SDK closure or artifact reproducibility is claimed.

Raw ParityGate remains **FAIL/exit2**, with six machine-unexplained differences;
Root separately reviewed exactly the version attributes, Ready, Texture,
public Load and two new byte-returning helpers against the scoped source/IL.
The first observer-only attempt stopped before Csc on MSB4012 and is retained.
The completed operator's raw `passed=false` also remains unchanged: one final
PID identity was observable during exit rundown. Fresh Win32 ownership/exit
checks subsequently found all31 recorded identities absent, with Jobactive0,
typed handles closed and source/input/persistent-environment bookends exact.

The [closed static receipt](../../../_work/startup-resume-20261020-1/heraldry015-production-release-1/CLOSED_SHIPPING_QUALIFICATION_V2.json)
has SHA256
`387020f9800a16a03e16850ea2ca406da903a8510fe69119c23ab5d3056a2ade`.
The installed014 helper is unchanged. Candidate packaging/installation, actual
silent native activation, loading/memory measurements, visual/author acceptance
and existing issue completion remain pending. No fixture replay or other
provider rebuild occurred in this shipping qualification.
## October22 PERF02: desktop comparer contracts, runtime still unproven

The private, inert loaded-body comparer passed20/20 desktop CLR groups,
including11 original method contracts (freeze895e7905, plan29057e32).
The two owned jobs exited0/0; actual Csc used2sources/17references, and165input
and persistent-environment values/types bookends were exact. Both Jobs closed;
five owned identities were absent and the sixth matched its recorded creation
identity with exit0 and a closed handle. Owned output including the receipt was
5.13MiB. This is an offline contract result, not an S1 timing measurement.

Earlier Q1 token-renumber setup failure47391165, Q2 signature/type failure
15d6ab0a and Q3 duplicate Unity Type/Assembly identity diagnosis962d4d84 remain
preserved. The Q3 target/copy had equal bytes/MVID but distinct loaded type
identity. Q4 fixes only fixture prebinding; strict comparer helper9cfb remains
unchanged and its checks are not relaxed. The original33 wrapper cases were
reused from their closed qualification, not replayed.

[Closed comparer qualification](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/perf02-dds-loaded-body-source-1/comparer-fixtures-source-4/CLOSED_QUALIFICATION.json)
(11,170bytes) has SHA256
`0f3aed1c3fd368c6b755b63c40d3f7d159b2113f3a9d0e0042e4ed5b0b8b2e7a`.
Mono/API availability, Hook construction/apply, S1 instrumentation/timing and
native performance remain **UNPROVEN**. No original target method or hook was
called, and no candidate probe was activated. Installed Heraldry remains
0.1.4/53b; static-qualified0.1.5/c331 is not installed. Root's04:41:26.5551373Z
readback found8.980GiB physical available, below the11GiB native start guard;
there is no installation or native-run admission. Existing issues and all
art/project acceptance states remain unchanged.
## October22: installed Heraldry0.1.5, actual G0 and S1

The maintained one-DLL transaction installed Heraldry0.1.5/c331 from source
cd2f, retaining the verified014/53b backup and passing exact rollback dry-run.
Whole native ABI is32targets/0errors/14existing warnings; other107DLLs,
338Heraldry assets,233configs, SE5cb/Framework034 and environment are preserved.

Actual private-desktop G0 reached the menu in the external observation interval
**29.1659–29.4303s**, nearest main-process private memory**6.200GiB**.
There is no matched speedup or cache-controlled comparison. G0 remains raw
FAIL:9PASS/1AnimalsFAIL, known Border Rider refusal,5Unity blocks and native AV
report/dump retained.

Actual batch S1 observed**35complete cold Ready/capture/hash chains**,70nested
verified texture loads,**zero direct Ready colour rereads** and1,031successful
standing realizations under exact015/c331 owner identity. All2,884observed
operation IDs are unique/contiguous with complete parents and successful valid
clock records. The Heraldry global ArtSummary is absent: global drop/sink
counters and failures outside these observed graphs remain unobserved.

S1 remains raw**103PASS/2FAIL/9optional SKIP,0required SKIP**: Animals and
PERF02, with10over-limit placement windows and worst Border Rider200.058ms.
Job committed peak was9.97243GiB under12GiB. Both runs exited naturally0,
completed all30restore actions, passed post-run ABI32/0errors/14warnings and
preserved protected files/environment/history with lockfree closure. Retained
actor handles exited/closed; an exact-creation game object still queryable at
exit0 is distinguished from an active process. Animals/BR/nativeAV and PERF02
remain OPEN. Batch scope does not establish GPU/pixels/audio, all pages/facings,
performance improvement or readiness for user acceptance.

Pinned closed evidence (SHA256):

- [Install](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/heraldry015-install-1/postchecks-root-1/CLOSED_INSTALL_READBACK.json): `b9821bdbe9ae89b39c8eb924f4537fc5de08cd521ec764894017d19c0d7b7427`.

- [Install supplement](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/heraldry015-install-1/postchecks-root-1/CLOSED_INSTALL_READBACK_SUPPLEMENT.json): `2fdcdfad9612cc9f073c1d722c51ad9787837bb1b97e4e89dc331b24cbe0b7dd`.

- [G0](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/g0-heraldry015-1/CLOSED_ACTUAL_G0.json): `fbb937766b3e57ca5894d9aba8d0c85ccbc691fd440b7300dbab594ee45ea127`.

- [S1](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s1-heraldry015-candidate-1/CLOSED_ACTUAL_S1.json): `945bf395c2ccf6bd49492b16732dce1d09128fdd3cf17897213fe79e20f8e80d`.

- [S1 observed chains](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s1-heraldry015-candidate-1/CLOSED_STANDING_CHAIN_ANALYSIS.json): `f8428c859e46a6077b612f204c8cfa6b86e07cdd85958e5080dc763343e8aec6`.
### 2026-10-22: selftest0.1.1 Mono body gate, actual OFF/ON pair

Both runs used committed source `71fd1785` and qualified harness `61945654`, with installed Heraldry015c331/SE5cb unchanged. OFF completed S1 with raw **107 PASS / 2 FAIL / 5 optional SKIP / 0 required unmeasured**; Animals and PERF02 remain failures (10 windows over100ms, worst Cataphract197.672ms), with known Border Rider refusal retained.

ON stopped before the editor map: six owners appeared once, five qualified, and `UnityEngine.CoreModule` refused `owner-path`. The helper never entered; eleven bodies, ManualApply and Mono body API availability remain unqualified. Actual loaded Unity location/identity/MVID were not reported; emitted expected fields are contract values. Decoded-mode/raw-MethodDef-check-false declarations were not exercised. Raw **7 PASS / 2 FAIL / 3 required checks unmeasured**; map/placements/PERF02 were unmeasured. No fallback, forced load or replay occurred.

Each game exited0 (runner raw1), four retained actor handles signaled/closed, all30 restore actions/six steps completed, current108DLL/338assets/233configs/source/tools/history/metadata/environment/lock matched, and fresh whole-install ABI was32/0errors/14 exact baseline warning identities. Native AV artifacts remain OPEN. The independent OFF dump audit identifies a Windows dynamic-unwind range, with no MonoMethod/image culprit or disposition. Different stopping stages/cache conditions support no matched performance or memory comparison. No Hook, GPU/pixel/audio/input or user-ready acceptance is claimed.

- [Closed OFF](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/mono011-off-admission-1/CLOSED_OFF.json): `3d83a9c8c76ba911022b0aabeab0aa6719c748a16c2d98922bbea84ae53d7d22`.
- [Closed ON](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/mono011-on-admission-1/CLOSED_ON.json): `4d72d9be3dc068a12854843601cbafdb0766f94c27bd9b2abb651fbc9362b12b`.
- [Actual ON owner/terminal records](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/mono011-on-admission-1/postchecks-1/ON_RAW_QA_ANALYSIS.json): `5eb0e0afad92593fccdf420e1a275e44aa99f96f83ffa71e7f0abc7f0e01da59`.
- [OFF dump audit](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/native-av-dump-audit-1/CLOSED_READBACK.json): `0879d610f5330d15d1fb3c3c22dbb0fad9497ede492d09285398a6ff5a6bcb73`.

The dump audit uses its corrected V2 derivation; the first derived sentence is superseded.
### 2026-10-22: corrected selftest0.1.2 gate passes on actual Mono

One maintained opt-in S1 used source `bfc52a1e` and qualified harness `c5059b0a` (525824 B). All six loaded owners qualified; the exact rewritten Core `06001154`/`0600115b` targets and all eleven bodies/ManualApply passed on Mono. Core reported empty Location and a dynamic `data-00000230A2BC8040` module name. The six selected config values were observed in the file at the checkpoint; this does not independently prove bytes previously consumed by Preloader. Decoded signatures were checked; raw MethodDef blobs and the whole loaded image were not hashed. No entry-added Hook or selected-target invocation occurred; Hook construction/application remains unqualified.

Ordinary S1 retained raw **107 PASS / 2 FAIL / 6 optional SKIP / 0 required unmeasured**, with69 placements (30 stock/39 Byzantine). Animals and PERF02 remain failures: seven Byzantine windows exceeded100ms, worst Border Rider206.422ms. Known Border Rider refusal and the startup native null-read AV log/dump remain OPEN. These observations establish no overall PASS, matched speedup, GPU/pixel/audio/input or user-ready acceptance.

Natural game exit0/raw runner1, four retained actors signaled/closed, all30 restore actions/six steps, hashes5011/listings5111 and current108DLL/338assets/233configs/source/tools/environment/history/metadata/lock matched. Peak Job commit was10739924992B (10.0023GiB), game WS4960129024B (4.6195GiB), job-wide WS4861427712B (4.5276GiB), under12GiB with no memory-floor abort. One authorized fresh post-ABI reported32/0errors/14 exact baseline warning identities; its Job and three typed actors closed. Production Heraldry015c331/SE5cb remained unchanged.

- [Closed corrected ON](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/mono012-on-admission-1/CLOSED_ON.json): `08d94b3bd6a4f77aa58cec623045051423017176386233726cf211c537505465`.
- [Actual gate records](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/mono012-on-admission-1/postchecks-1/GATE_ACTUAL_ROWS.json): `2980c4380dde1119e97cec425aee883662fe03c64d7f278c74761ec6292495e4`.
2026-10-22 native selftest0.1.3/sourcefcc0a656 qualification: defaultOFF S0 byz-20261022-072605-901764 reachedmenu19.2safterarmed (~29.5safterlaunch), editor98ticks, raw8PASS1AnimalsFAIL, noDDSentry/sidecars. Opt-inS1 byz-20261022-073918-591323 passedfresh6owner/11body/ManualApply gate and sixHookinstall; checked78DDSsamples(56Units/22Preview),316rows,0faults, exactcountercoverage, requiredprofilePASS+END. Raw109PASS2FAIL(Animals/PERF02),4optionalSKIP0required; all69placements;9Byzantinewindows>100ms,worst174.993ms. Actualprocess12:39:35.522–12:41:14.595naturalexit0; peakgameWS4.533GiB/jobcommit9.953GiB. Bothrunsrestoredall6steps/5011hash5111list/nodiff; all4actorhandlesclosed andfresh108DLL/338Heraldry/233configs/environment/meta/history/sourcebookendsexact. Rootreceipts _work/startup-resume-20261020-1/resume-20261021-2017-1/mono013-{off,on}-admission-1/CLOSED_{OFF,ON}.json (fa41c6b6/0858d759). RawstartupAVdumpspreserved/open. BatchprivateDesktop uses -batchmode -nosound, no -nographics: nointeractiveinput/audio/pixelacceptance, noGPUcompletion/exclusiveCPU/exactframejoin orcontrolledspeedupclaim. Readertwoformatrefusals areseparatefromsuccessfulcapture; no gamereplay.
2026-10-22 actual DDS phase result: 78 qualified samples (56 Units, 22 Preview), 316 exact rows, zero faults; final required check PASS and END (ordinary overall FAIL remains Animals/PERF02). Inclusive SE factory total **938.718 ms** across all samples: Pfim.Create **404.632 ms**, Unity LoadRawTextureData **69.720 ms**, Unity Apply(false,true) **206.672 ms**, unattributed factory residual **257.694 ms**. Factory median **9.812 ms**, p95 **27.681 ms**, maximum **36.193 ms**. Dispatch of record rows **2.101 ms**, separate. Do not add inclusive factory to its child sums or infer GPU completion/exclusive CPU/frame causation/coldness/improvement. Root-accepted exact evidence: mono013-profile-analysis-1/ACTUAL_PROFILE_ANALYSIS.final.json SHA5304e1f4f1c1debcba15dbda83ac70660d7ef82780d404e339fd75ff40833288; four input hashes and all34 unrelated duplicate BZSTAT payload records retained. Two parser-format refusals were corrected on the same immutable data without rerunning the game. Nine >100ms placement windows persist; existing outer realization read/hash/capture timers are the next engineering target.
### 2026-10-22 matched baseline before verified-page change

The unchanged installation ran S1 with selftest **0.1.3/e45f1fcd**, profiling off, to provide the same harness and flags for the upcoming comparison.

- Run: `byz-20261022-081823-0793c6`; all 69 placements completed (33 Units, 6 Preview, 30 stock).
- Main menu: 17.9 seconds after arming, about 28.9 seconds after launch.
- Placement stalls: six Byzantine windows above 100 ms; worst **209.5469 ms**. Raw result: 108 PASS, 2 FAIL (Animals and PERF-02), four optional skips, no required skips.
- Peak job commitment: 10,834,923,520 bytes; peak game working set: 4,902,498,304 bytes.
- Game exited naturally with code 0. All four retained actors closed; restoration and protected installation/environment checks passed. Startup AV artifacts remain preserved and open.

Receipt: `_work/startup-resume-20261020-1/resume-20261021-2017-1/mono013-matched-baseline-1/CLOSED_BASELINE.json`, SHA `f714c410330a4e73f37839fa2cf2e7c83af68beba537c8a5d01d8a71effa206a`.

Variant/page counts and OS cache state can differ between runs. Compare actual page/byte counts and hashes per verified load; one before/after observation does not establish a controlled speedup.

### 2026-10-22: verified atlas capture installed and measured

The installed Units/Preview path now performs one full integrity hash before upload and reuses that verified identity for capture. It removes the second hash without adding a persistent atlas-byte cache. Production commit `2bc6e34034dbb48233bdac212297d0a6f8c55071`: Heraldry 0.1.6 (`ed424d52`), Units 0.1.75 (`481e745d`), Preview 0.1.16 (`d865daa1`). All three original net481 builds passed with zero warnings/errors; metadata/API checks and projected 32-plugin ABI passed. Two receipt-reader failures were preserved and corrected against actual compiler/resource/reference evidence; none of the three builds was repeated.

The maintained five-file installer completed with rollback receipt `_work/startup-resume-20261020-1/resume-20261021-2017-1/production-perf-trio-install-1/receipts/20261022-090815.json`. It preserved 5,006 other files. Fresh native ABI: 32 targets, zero broken/errors, 14 existing warning sites; rollback preflight passed for all five targets. Root verified all 108 DLLs, 338 Heraldry assets/registries, 233 configurations, metadata absences and persistent environment. Installation closure: `63686b7d438806034980bf8d6a5136171951ffb473fc86ba70e1f938737e5876` (2,336 bytes).

Actual silent batch S0, `byz-20261022-091119-d575d6`, reached the menu, loaded all 22 declared Byzantine/companion plugins, ran the disposable map and exited naturally with code 0. Raw result: 8 PASS, 1 FAIL (Animals). Closure: `mono013-after-verifiedpage-s0-1/CLOSED_S0.json`, `674d0fcf0d0701e6b78a74a9cd75a5af14f17fe0b652c23a798dd450681b7fbd` (7,804 bytes).

Matched default-off S1, `byz-20261022-091507-33dc1b`, used the same e45f selftest, scenario, flags and guards as the recorded baseline. It completed all 69 placements (30 stock, 33 Units, 6 Preview), then exited naturally with code 0. Raw result: 104 PASS, 2 FAIL (Animals/PERF-02), 8 optional SKIP, 0 required SKIP. Both runs fully restored six steps, 5,011 hashes and 5,111 listing entries with no differences; all four retained actors closed, and protected files, source/tools, Core, historical marker and environment checks passed.

The actual trace contains 80 successful Units/Preview read/hash/upload/capture paths (58 Units, 22 Preview), totaling 1,107,144,256 bytes. All 80 use `SpriteArtwork.CaptureVerified` with zero identity-hash children. Their independent integrity hashes remain. The 37 ordinary captures retain exactly 37 hash children. Owner operation IDs are contiguous; Units/Preview summaries report no dropped/suppressed records, sink or clock failures. Partial pre-initialization/tick-coverage limits remain explicit.

| Matched S1 observation | Before | Installed fix |
| --- | ---: | ---: |
| Byzantine windows above 100 ms | 6 | 5 |
| Worst Byzantine frame | 209.5469 ms | 147.9168 ms |
| Menu after harness armed | 17.9 s | 16.9 s |
| Whole-run peak game working set | 4.5658 GiB | 4.5835 GiB |
| Whole-run peak Job commit | 10.0908 GiB | 10.0400 GiB |

These are two observed runs with random variants, different page counts and uncontrolled cache state, not a controlled speedup or material RAM-reduction result. The change conclusively removes one redundant hash per verified Units/Preview load; PERF-02 still fails. Four additional optional second-hover preview checks skipped: Fire Siphoner, Cataphract, Hoplite and stock Skirmisher. The engine supplied no qualifying preview renderer within their bounded hover windows. Attribution remains open; the skipped cases are not converted to passes.

S1 closure: `_work/startup-resume-20261020-1/resume-20261021-2017-1/mono013-after-verifiedpage-s1-1/CLOSED_S1.json`, `e23bc9f177d57e4bc6ada12dc25c9c01a2d86b43df008cc52bcf836a0414fa1b` (5,992 bytes). Actual aggregates: `mono013-after-verifiedpage-analysis-1/AFTER_AGGREGATES.json`, `a6eba49a38ce4622042161176bd8c30c912ba7d9a1755fd1594adc73bf374e86` (31,419 bytes), under the same work root. Animals, the pre-existing Border Rider bridge refusal, startup native AV, frame stalls and interactive graphics/input/audio acceptance remain open. No user-ready or overall-PASS claim follows.
### 2026-10-22: direct DDS payload upload installed, matched S1

Source `9fdc82888df12728c27995b2ccb0a478991f817a` is installed: Heraldry **0.1.7/15f73a3d**, Units **0.1.76/710d47b5**, Preview **0.1.17/823f4bdd**. The validated compressed DDS payload is borrowed from its pinned input buffer for synchronous upload; the independent integrity check remains. The maintained five-file transaction `20261022-100731` preserved 5,006 other files, retained rollback and passed whole native ABI: **32 targets, zero broken/errors, 14 existing warnings**. Installation closure `5313cece5768fd6ded9fa79ba2b53d118a11a3506af76e575fe4005e50ec2014` records the exact protected installation.

The current 146-file source export is qualified as **two raw-Git-byte matches plus 144 LF-to-CRLF-only transformations**, with no other difference (`COMMITTED_EXPORT_CORRECTIVE_DATA.json`, `809ebff9ae32b64ac473bf546d7152b68bbab24095135b9cc23729ba2ffdeb6e`). This corrects the retained manifest's mislabeled `gitBlobSHA256` fields; it does not rewrite that manifest or rebuild. The preceding verified-page export's 146 raw-byte matches remain separately supported by historical summary `c7b6e0c98f5a4e556604dcad62f7baccd63cbd0a10d18c07cfa0b6b8965d1126`.

Actual silent batch S0 reached the menu, loaded all 22 declared plugins and completed the disposable map: **8 PASS / 1 Animals FAIL**, natural game exit 0. Matched S1 used unchanged selftest **0.1.3/e45f1fcd**, both DDS flags off, and completed all **69 placements (30 stock, 33 Units, 6 Preview)**: **102 PASS / 2 FAIL / 10 optional SKIP / 0 required SKIP**, natural exit 0. Both runs completed all six restoration steps, 5,011 hash and 5,111 listing checks without differences; four retained actors closed, and protected 108 DLL/338 asset/233 config, source/Core/history/environment checks passed.

S1 logged **80 successful verified read/hash/upload/capture paths** (58 Units, 22 Preview), covering **1,091,644,992 full DDS bytes**. Each retained its independent loader SHA; all 80 `CaptureVerified` operations had zero capture-hash children. The **38 ordinary captures retain 38 identity hashes**. All four emitted owner operation-ID sequences are contiguous. Units/Preview summaries show zero drops, suppression, sink or clock faults, while partial-preinitialization/tick-coverage limits remain.

| Default-off S1 observation | Earlier baseline | Verified-page change | Direct DDS upload |
| --- | ---: | ---: | ---: |
| Byzantine windows above 100 ms | 6 | 5 | 3 |
| Worst Byzantine frame | 209.5 ms | 147.9 ms | 120.4 ms |
| Menu after harness armed | 17.9 s | 16.9 s | 17.3 s |
| Whole-run game peak working set | 4.5658 GiB | 4.5835 GiB | 4.5303 GiB |
| Whole-run Job peak commit | 10.0908 GiB | 10.0400 GiB | 9.9091 GiB |
| Successful Units/Preview full loads | 86 | 80 | 80 |
| Optional skips | 4 | 8 | 10 |

These are individual runs with differing selected pages, byte counts, variants and uncontrolled cache/resource conditions. They establish neither a controlled speedup nor a material RAM reduction. Whole-run commitment and working set are different scopes; neither is menu-only or GPU memory. Current inclusive Units/Preview sums are metadata **1,023.9 ms**, retained integrity SHA **597.4 ms**, upload **506.7 ms** and read **372.5 ms**. Nested realization totals must not be added as exclusive work or joined causally to slow frames. No GPU completion, pixels, input, audio or author acceptance follows.

**PERF-01 and PERF-02 remain OPEN.** Three placement windows still exceed 100 ms (Sentinel, Cataphract, Border Rider). Animals refusal, known Border Rider bridge refusal and startup native AV remain unresolved. The two additional optional skips are the second-hover **Varangian one-hand axe and stock Knight** checks, both previously PASS: no qualifying preview renderer was observed in 360/361 hover ticks. The preceding eight skips remain; none is converted to a pass or attributed to this upload change.

Closed evidence under `_work/startup-resume-20261020-1/resume-20261021-2017-1/`: installation `production-directdds-trio-install-1/CLOSED_INSTALL_READBACK.json` (`5313cece...`), S0 `mono013-after-directdds-s0-1/CLOSED_S0.json` (`bcb3c9d15db3e7a26dac0458be45a0b1a1ce3c24d6bb2828f441182a68465a4f`), S1 `mono013-after-directdds-s1-1/CLOSED_S1.json` (`83e974cdaf8f79cfa6913bafbca3e060352a4941031d5dcb3dcdc1ea58a12f74`) and exact three-run comparison `mono013-after-directdds-analysis-1/COMPARISON.json` (`374f9ca92f4e9a854cf6b5d46af8ea1ae61fcce01f5c20e1b222a4f86a573389`). No issue closure or user-ready claim is made.
### 2026-10-22: actual Mono Garrison helper preparation refused

The temporary selftest **0.1.4/e0cb9d037**, DLL `413e2106`, ran actual silent S0 with `-S3PrepareOnly` against the unchanged installed direct-DDS trio, SDKed3 and official SE2.14.3. The maintained runner first refused the earlier build's missing source revision before launch; its corrected successor passed the unchanged provenance gate. Both artifacts and the first refusal remain preserved.

Actual run `byz-20261022-105529-441679` reached the menu **18.5 seconds after harness arming**, completed END and exited naturally with code0. The prepare-only check **FAILED**: `InvalidOperationException: Actual Mono typed Original pointer roundtrip differs.` No structured prepared-identity success record was emitted. The pure .NET fixture did not establish Mono's native delegate behavior. No complete pointer/mapping/preimage qualification, enabled hook, native forwarding, receiver lifetime, placement or GUI acceptance is credited; a source investigation is active before any correction or further native execution.

Raw outcome is **7 PASS / 2 FAIL / 0 SKIP**: the pointer assertion and existing Animals refusal. Known Border Rider refusal and the startup native AV report remain preserved/open. All four retained process handles signaled and closed, all six restoration steps passed, **5,011 hashes/5,111 listing entries** matched, and the install lock released. Fresh **108 DLL/338 asset/233 config** and owned-target/Core/environment checks match. Peak Job commitment was **6,712,360,960 bytes**, peak game working set **3,640,750,080 bytes**; this diagnostic S0 is not the matched placement benchmark.

Closed evidence under `_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-prepare-native-1/`: `CLOSED_NATIVE.json`, SHA `e3380945ca00ed19711abf715f4b04b15f781908d648be99a653d2999c79142b` (12,339 bytes), and `POST_RUN_BOOKENDS.json`, SHA `ad7939987bcb676ac5432864d276520f33c2ef71fc3506afccedc51f4762727e` (34,335 bytes). The temporary harness was archived; production files are restored. Garrison placement and performance issues remain OPEN.

### 2026-10-22: bounded Mono Original pointer diagnostic retains rejection

Temporary selftest **0.1.5**, source `8b0a142579181737bc62aa4c30076b4d686d130f`, DLL `6692b08c` ran prepare-only S0 as `byz-20261022-111016-b62b1e`. The first prelaunch DryRun retained raw exit **3** for a claim-argument mismatch; its clerical correction returned **0**, before any native launch. Actual outcome remains **7 PASS / 2 FAIL / 0 SKIP**: Animals and the unchanged `Actual Mono typed Original pointer roundtrip differs` assertion. No prepared-identity success or probe PASS is credited.

Result row203 observes cached/fresh Marshal addresses both `0x2034b2e41c0`, differing from native Original/trampoline `0x7ffdc0794190`. Both delegates expose identical public `wrapper_native_00007FFDC0794190` metadata, static=true and target=null; `ReferenceEquals` is false. **Equals was not observed.** These are observed wrapper addresses, not native-target identity proof. `no_calls_or_reads=true`; no helper/Original calls, Enable, scalar reads, forwarding or placement qualification follows. The owner's source-policy correction remains pending.

The menu was reached **18.8s after harness arming**, game exit was naturally0, all four retained actor handles signaled/closed, all six restoration steps and **5,011 hash/5,111 listing** checks passed, lock released, and current108 DLL/338 asset/233 config/Core/environment bookends matched. Production direct-DDS trio/SDKed3/SE5cb remain unchanged. Known Animals/Border Rider refusals and native AV remain OPEN; Garrison/economic and performance issues are not closed, and no user-ready claim follows.

Closed evidence: [CLOSED_NATIVE.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-prepare-native-2/CLOSED_NATIVE.json), SHA `e6ecc765033687d069ac17b0fdcae7ae16d87fe3bc66a2bc66f61e78bb3831f2` (13,610B); [POST_RUN_BOOKENDS.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-prepare-native-2/POST_RUN_BOOKENDS.json), SHA `dce70623cfa1b94d00fbed910e609f72c1e9111239fa649e9ff0345c9fe9e942` (34,335B). Raw DryRun receipts/stdout and native evidence remain unchanged.
### 2026-10-22: actual Mono prepared factory identity qualified

Temporary selftest **0.1.6**, source `1ebab8ea0e4d92055a02c7aed1f80c23e463877b`, DLL `646ee3bb`, passed the prepare-only check in actual S0 run `byz-20261022-112810-e1e35f`. Cached/fresh delegates have public delegate/Method/Target equality **true**, singlecast invocation lists of one and `ReferenceEquals=false`; their Marshal wrapper addresses still differ from native. This qualifies the pinned factory and public delegate semantics, **not reverse native-pointer extraction**. Native1/2 failures remain preserved.

One prepared-identity record confirms all **64 target bytes unchanged**, executable mappings, an11-byte trampoline,7 displaced bytes, chain depth1 and `Indirect` scheme. Capture was unarmed, with **zero Original calls, Enable attempts and scalar reads**. This does not qualify relocation semantics, native forwarding, live receiver/world lifetime or placement. Root's missing host/history-pin input failure occurred before DryRun and is retained; after completing that input, the one actual DryRun passed. No native replay occurred.

The current source-review authority is [5af57733...](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-mono-factory-identity-source-1/INDEPENDENT_SOURCE_REVIEW.json), full SHA `5af577332b6cec13d6e8f2bd2a7af35338e30d6aeab1160f72d636154c4d73ec`. [FINAL_SCOPE_ADDENDUM.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-mono-factory-identity-shipping-1/FINAL_SCOPE_ADDENDUM.json), SHA `3f9a5600b5e427490a1b70152d66f69cc8a28d7c3d5c9f5212943e1b7ccc4e04`, preserves the raw qualification's stale014/a0ff attribution as historical only; its native-pending note predates this run.

Raw END remains **8 PASS / 1 Animals FAIL / 0 SKIP**, menu **19.0s after harness arming**, natural game exit0. All four retained actors closed; six restoration steps, **5,011 hash/5,111 listing** checks, protected108 DLL/338 asset/233 config/Core/environment and lock checks passed. Production direct-DDS trio/SDKed3/SE5cb remain unchanged. [CLOSED_NATIVE.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-prepare-native-3/CLOSED_NATIVE.json), SHA `d2405b65448f9636db06cbc3c5cad386b23074000b0a6cb22b20c965ffa2bf2f` (15,091B); [POST_RUN_BOOKENDS.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-helper-prepare-native-3/POST_RUN_BOOKENDS.json), SHA `8aa0810b3ba1267c22ecd64d4ea8b361230b6ae0b5c316ac3f0f269c94056eba` (34,335B). Animals/Border Rider/native AV and Garrison/economic/performance issues remain OPEN; no overall-PASS or author-ready claim follows.
### 2026-10-22: actual placement-storage descriptors collected

Temporary selftest **0.1.7**, source `c2d153bc124732ba1b4203175c17a1405c820eba`, DLL `eedd0820`, passed prepared factory and storage-descriptor collection in run `byz-20261022-120127-f89161`. Module base was `0x7ffe305e0000`; cached and published receiver addresses both `0x7ffe3463edb0`, matching module+`0x405edb0` and stable at collection end. PE/mapped image size matched `0x8903000`; the full receiver extent lay within `.data`. The seven field descriptors were all **MEM_COMMIT / PAGE_READWRITE / MEM_IMAGE**, with AllocationBase equal to the module and readable ranges observed.

These are bounded pointer/PE/OS-descriptor observations: **zero scalar reads, Original calls or Enable attempts**. Storage/world lifetime remain explicitly false; mapping readability establishes no dereference authority, synchronization, live forwarding or placement acceptance. The eight unverified semantics remain unverified.

Raw END is **9 PASS / 1 Animals FAIL / 0 SKIP**; menu **18.0s after harness arming**, launch-to-exit **39.832s**, natural exit0. Peak game working set was **3,742,294,016B**, peak Job commitment **6,821,736,448B**. All four retained actors closed, six restoration steps and **5,011 hash/5,111 listing** checks passed without differences; protected108 DLL/338 asset/233 config/Core/environment and lock checks matched. Animals, known Border Rider refusal and native AV remain OPEN; no issue closure or author-ready claim follows.

[CLOSED_NATIVE.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-placement-storage-native-1/CLOSED_NATIVE.json), SHA `6671e65e975e6fdb351a09fccbfc2cf9d82ed65608b4d1b3fc07f25b42171ce5` (22,762B); [POST_RUN_BOOKENDS.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-placement-storage-native-1/POST_RUN_BOOKENDS.json), SHA `700ff603c1e9d4b28cf0a046bbd67ca58c6a62ee05e424ee4577dd49c54d8589` (34,335B).
### 2026-10-22: leased sequential raw-cell diagnostic observed

Temporary selftest **0.1.8**, source `6b6f8b3a7504da5c52afe370878f61ac77915709`, DLL `1e13b41d`, passed factory, descriptor and leased sequential raw-cell checks in run `byz-20261022-124324-aace96`. Snapshot opt-in was **true**, prepare-only **false**. All seven signedInt32 observations were **0**: `HeightLimit`, `MinimumTerrainHeight`, `MinimumEffectiveHeight`, `MaxHeightDelta`, `AllowsFlag80`, `Mode`, `AllowsFlag40000000`. They are raw sequential values, not verified gameplay meanings or a coherent snapshot.

Module `0x7ffe305e0000` and validated/cached/published receiver `0x7ffe3463edb0` matched. Ordered read addresses were `0x7ffe3668d4d4`, `0x7ffe3668d4d8`, `0x7ffe3668d4e0`, `0x7ffe3668d4e8`, `0x7ffe3668d4f0`, `0x7ffe3668d4f8`, `0x7ffe3668d4fc`. The flags4 module reference was acquired and release attempted/succeeded, both errors0; seven read attempts/successes. It qualifies fixed-storage residency for this read interval only. **World validity, coherence, writer exclusion and placement authority remain false**; helper/Original calls and Enable attempts were0. The separate prepare-only/descriptor stages retain their zero-read contract.

Raw END remains **10 PASS / 1 Animals FAIL / 0 SKIP**, menu **17.8s after harness arming**, launch-to-natural-exit **41.843s**, exit0. Peak game working set **3,702,972,416B**, peak Job commitment **6,740,766,720B**. Four typed retained handles closed; six restoration steps and **5,011 hash/5,111 listing** checks passed without differences, lock released, protected108 DLL/338 asset/233 config/Core/environment exact. Animals, known Border Rider refusal and native AV remain OPEN; no live forwarding, placement or author-ready acceptance follows.

[CLOSED_NATIVE.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-storage-snapshot-native-1/CLOSED_NATIVE.json), SHA `129a49a6dff2f97226be9b37d587b363b89d03ec36180a96a25c75ed65d8093f` (25,290B); [POST_RUN_BOOKENDS.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-storage-snapshot-native-1/POST_RUN_BOOKENDS.json), SHA `b6027aa1a76caf88f88ca723d3785657c8bbebb85e4ee0d7b76ffc879190c0a1` (34,335B).
### October22 combined installation addendum: native verification pending

Root installed the exact **16-payload** cohort with the maintained locked ABI installer at **2026-10-22 18:00:57 UTC**: Roster **0.1.7** (`d3ec335c`, 60,928B) and Units **0.1.77** (`442ae56e`, 412,672B) from source `b9413082c4b8c5339ee6d541ddf7c46bd2fc2ca1`; Preview **0.1.18** (`0d49c7cb`, 351,232B) and ten fresh bank outputs from `40caa70634947baf82a76df37e7eb29fdbf28cee`. The bank is a lossless BC7 block layout of existing Border Rider `body_horse_archer_top` pixels: four paired 2048 pages (eight DDS), `frames.tsv` and `manifest.json`. Raw committed metadata accompanies all three DLLs. Portable proof correction `0769b11ab4c3dda09a1fde3fa2a51d7f057488b4` preserves the qualified candidate/assets; it required no bank or build replay.

The single combined projected ABI and actual whole installed native ABI each report **32 targets, 0 broken, 0 errors, 14 existing warnings**. The actual receipt records all16 exact payloads and **5,001 other files preserved**; rollback dry run passes. Targeted post-install bookends verify the **108-DLL, 338-Heraldry-asset, 233-config** cohort and **989 DDS filenames**, with the existing metadata absences and persistent environment intact. The targeted reader does not rehash981 unowned DDS files; their byte preservation is established by the maintained installer's full foreign-file inventory. Rollback remains available under the receipt's recorded backup.

This records **installation only**. Actual silent **S1, G0 and S2** verification is pending at this installation checkpoint. No startup/RAM improvement, native Vanguard gait assignment, explicit faster/reset or unknown-intent fallback result follows from the build, ABI or receipt. The historical eight required S2 SKIPs remain unclosed here. Border Rider's existing source approvals, incomplete action/variant work and known refusal remain separately open; the bank layout is not new action approval. Preserve Animals, native AV chance/cause/disposition limits, sound quarantine/bow-only reopening, the remaining DDS/runtime limits and author visual/feel acceptance. No author-ready claim is made.

Local retained evidence is under `_work/startup-resume-20261020-1/resume-20261021-2017-1/production-gait-layout-install-1/`: [CLOSED_INSTALL_READBACK.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/production-gait-layout-install-1/CLOSED_INSTALL_READBACK.json), SHA256 `e9d7ca7cc14a7883fee9e0969e0f394afec53ef05d49929df95f2c66b3f0b9ff` (2,477B); [receipt20261022-130031](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/production-gait-layout-install-1/receipts/20261022-130031.json), SHA256 `b15049ff40b0bd129ce3268317bcd075e1113e39286736a9d0e70fd825d338b1` (7,001B); [CURRENT_INSTALLED_BOOKENDS.json](../../../_work/startup-resume-20261020-1/resume-20261021-2017-1/production-gait-layout-install-1/CURRENT_INSTALLED_BOOKENDS.json), SHA256 `ab6c33d8fe88cb41a08d61442c8ad1ce5b7205200790e74762e7f15080e3333e` (39,246B). Raw local receipts are retained as evidence; this addendum exposes only portable paths and bounded conclusions.
### October22 actual native verification addendum: failures and coverage gaps retained

This supersedes the preceding installation checkpoint's pending **S1/G0/S2** stage for the same installed Roster0.1.7/Units0.1.77/Preview0.1.18 sixteen-payload cohort. Root's three actual silent runs closed; author readiness remains pending.

| Actual run | Retained result | Observed scope |
| --- | --- | --- |
| S1 `byz-20261022-130522-7c8660` | **110 PASS / 2 FAIL / 2 optional SKIP** | Animals and PERF-02 fail;69 placements, four windows above100ms, worst122.8205ms. Menu17.6s after arming; whole-scenario peak game working set4,890,845,184B and Job commitment10,529,361,920B. |
| G0 `byz-20261022-131026-e3ec12` | **9 PASS / 1 Animals FAIL** | Menu16.9s after arming;69 Unity Updates and60 later same-thread Present-hook callbacks across14.2s. Native Present returns, pixels, fullscreen, input and audio remain unproved. |
| S2 `byz-20261022-131310-522852` | **269 PASS / 1 Animals FAIL / 8 required SKIP** | Both Vanguard kits expose configured desired delay2 and travel1.00552368x Crossbowman over8 clean legs each. Strict assigned WALK is retained only for shield shape1/global28. Shape0 is unmeasured under dedup; no both-kit/per-leg/all-facing gait pass. |

All eight author-confirmed S2 target SKIPs remain literal measurement gaps, including Sentinel/Icon writer/field-consistency and drawn-gait coverage. Numeric pace, configured intent and one retained route row do not close default/faster/reset/unknown-intent fallback or author gait acceptance. The next private diagnostic candidate is not installed by this closeout.

The exact Border Rider page0 colour/mask demand pair decreased from29,360,424 to8,388,904B read; the other three pairs had header validation only. Observed read time rose9.7802 to20.2392ms, while hash fell15.9154 to4.7898ms and upload fell15.2487 to4.694ms. Healthy loads76 versus80, selected variants, cache and harness differ. No controlled net startup/placement speedup or resident-RAM saving follows; all four slow windows remain failures.

Each game exited naturally0 and completed all six restoration steps with **5,017 protected hashes / 5,111 NONHASH listing entries**, no differences, exact108-DLL/338-Heraldry-asset/233-config/989-DDS membership, Core/environment and released lock; all four retained actors closed per run. **5,117 is not the listing count**: the six new DDS files belong to the hash zone. The installer's5001 foreign-file preservation and rollback evidence retain their earlier scope. Animals, known Border Rider refusal, native AV origin/chance/cause/disposition uncertainty, PERF-02, sound restrictions, remaining DDS/action/variant work and author visual/feel acceptance remain OPEN.

Retained local files under `_work/startup-resume-20261020-1/resume-20261021-2017-1/`: `production-gait-layout-native-s1-1/CLOSED_NATIVE.json` SHA256 `93d94c2a0e0fe010ea3d9410704d7629d7e7cd3c09cc79030da058cb0a274a42` (64,858B); `production-gait-layout-native-g0-1/CLOSED_NATIVE.json` `6c6e5c4c46776b7a3ab6b1b347a6335a0216a3799eadb2f48f06cfc086e88ace` (9,570B); `production-gait-layout-native-s2-1/CLOSED_NATIVE.json` `3bb94e395cb28763b90d5438d713dad4737cb86663d1f9fbdebafb1dec41beec` (133,508B). Scoped gait readout `CURRENT_VANGUARD_RUNTIME.json` SHA256 `c5a378b2780185b46ba0ed06447fd2bb9b727a1431c09ad4b3a15dac62d1a624` (37,683B); installed-owner `after-s1-analysis/COMPARISON.json` `cefa5d7404790bd91c7c692f368c40fc66ce926c98f4a37df6ed891db784fe40` (35,005B).

One compact evidence comment was read back on each existing public issue: [startup #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60#issuecomment-6348117098) and [placement stalls #61](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/61#issuecomment-6348128420). Bodies, titles and OPEN state are unchanged. This closes the current installation/native recording activity, not the defects or the Root goal.
Approximate process-launch to observed-menu readiness was **26.6–28.4 s** (S1 **28.359 s**, G0 **26.670 s**, S2 **26.641 s**; rounding allowance ±0.051 s), derived from each closed run's maintained runner `LaunchAtUtc`, same-run harness-armed UTC and rounded menu check (`startup-launch-timing-1/DERIVED_TIMING.json`, SHA256 `ba8e5484422c69212a497014f5812bd290c02496836dfe3261ead61cf85c7973`). These UTC-based warm background observations are not a fresh monotonic end-to-end benchmark or controlled speedup; the original **17.6/16.9/17.0 s after harness arming**, raw failures/statuses and user-input/audio/pixel/author-acceptance limits remain unchanged.
