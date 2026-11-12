# Mandatory review after a failed or ineffective change

Required by the author on 2026-10-07. Applies to runtime, art, configuration,
packaging and deployment work. See [CONVENTIONS.md](CONVENTIONS.md) for shared
checkout ownership and [TRACKING.md](TRACKING.md) for issue records.
These detailed runtime/lifecycle gates supplement the shared
[failed-change review protocol](FAILED_CHANGE_REVIEW.md); both apply.
The design, measurement and bounded-execution gates below also apply to new
implementation work. The incident protocol remains failure-triggered.

## Trigger and immediate response

The author's report that a requested change did nothing, failed, or caused an
unintended change opens an incident. Reopen the original issue; record the
author's exact result as **FAILED live review**, separately from installation
state. Stop stacking speculative corrections onto that failed change. Preserve
the installed receipt, version, file hashes, configuration and current session
log before a launch or reinstall replaces them. Preserve the last known good
checkpoint and a rollback path. Do not ask the author to repeat the same test
with the same unexamined build.

A build passing tests, an installer copying bytes, and a plugin loading are
different facts. None proves the requested effect occurred. Never report
ACCEPTED or fixed in game without the author's actual result. INSTALLED with
live QA pending remains a valid deployment state; it is not completion.

## Formal incident record

Create a dated incident beside the affected component. Record:

1. The behavioral contract: trigger, expected result and forbidden effects.
2. The failed version/source commit, installed hashes and session evidence.
3. Facts, hypotheses and unknowns in separate statements. Follow the actual
   production path from loading through initialization, identity, decision,
   mutation and final observed output. Inspect installed dependencies, not
   merely current source that another chat may have changed.
4. The earliest failed stage, causal reproduction, and why existing tests
   missed it. Create a regression that fails on the old production path before
   changing it. Record the red result and subsequent green result.
5. The narrow correction, protected behavior, test results, remaining coverage
   limits, deployment/rollback evidence and specific live acceptance checks.
6. A formal audit pass against this document before deployment. Name the
   reviewer and evidence. A self-audit must be identified as such; do not imply
   an independent review took place. For unresolved native memory writes,
   identity leakage, save damage, or detour conflicts, require a second technical
   review or leave the candidate uninstalled until that concern is resolved.

An unexplained no-op is an unresolved defect, not permission to change more
stats, artwork or mechanics. A reasonable hypothesis is not live confirmation.

## Required engineering gates

- Test the production entry point and lifecycle, dependency readiness, exact
  identity adapter, effective decision and output assignment. Test doubles must
  name their boundaries. A fake adapter cannot prove the real adapter works;
  direct controller calls cannot prove the controller ever activates.
- Include negative cases: disabled/missing/incompatible dependency, delayed
  startup, destroyed Unity shells with surviving managed state, missing art,
  ordinary carrier units, recycled IDs, death, multiplayer and later ownership
  changes as applicable. Verify that failures leave protected behavior intact.
- Native hooks require pinned binary/offset checks, target acquisition tests
  where relevant, conflict refusal and detach/rollback verification. Disclose
  stubbed callees and do not infer live balance or audio cadence from them.
- Rendering corrections require the complete bank/facings, final assignment,
  mask/material/pivot integrity and evidence for later overwrite risks. Numeric
  checks do not substitute for visual acceptance.
- Build with warnings treated as errors. Gate the installer on the regression,
  lifecycle, native and asset tests relevant to the change. Run once from the
  committed export; repeating unrelated tests adds no evidence.
- Install only versioned committed inputs, while the game is closed. Record
  the source commit, all owned hashes, prior version backup and protected-file
  fingerprints. Preserve concurrent work and never rebuild a shared dirty
  plugin merely to deploy an unrelated correction.

## Design, measurement and bounded execution

- Give mutable state, native writes, callback publication and cleanup explicit
  owners. Separate policy/codec logic from game adapters where that creates a
  useful test boundary; use classes or interfaces to express those contracts,
  not as an extra layer by default. Reuse existing shared hook owners and
  declared composition. Document lock order and publish immutable registration
  snapshots; do not invoke consumers under registry locks.
- For frequent paths, check demand/activation/recursion before optional work.
  Keep dormant branches free of allocation, reflection and I/O; inspect emitted
  IL when closures can precede the guard. Extend relevant production-path tests
  rather than copying the implementation into a model. Keep pure decisions,
  native cancellation/closure, Unity behavior and peer execution as separately
  evidenced boundaries under the existing engineering gates above.
- For performance changes, measure compiled production paths after warm-up in
  equivalent scenarios. Record hashes, settings, cold/warm state, population and
  actions; measure allocation and timing separately, frame distributions and
  memory peaks where relevant. Do not add nested timings or infer game/FPS gains
  from host fixtures. State instrumentation cost, sample size and coverage gaps;
  retain the required [stat and timing evidence](CONVENTIONS.md#9-evidence-of-applied-stats-and-comprehensive-diagnostics-author-2026-10-12).
- Use maintained finite owned Jobs and copied child environments. Admission and
  runtime supervision require fresh, coherent whole-host physical/commit
  headroom and process visibility; a sandbox-filtered empty process list does
  not establish that the user's game is absent. Obtain permitted full-host
  read-only visibility when needed. If required visibility is unavailable,
  refuse that workload and record the unverified precondition.
  Sample GPU headroom only when relevant. A Job commit cap is not a physical
  reserve or proof of desktop responsiveness.
- Bound time, retries, progress gaps and diagnostics. Failed, stale or slow
  telemetry must refuse admission or request owned cancellation. Record the
  attempted cancellation, its result and actual retained-handle/process/Job
  closure; use an independent guardian where the supervised call can block.
  Resume checkpointable work only after fresh admission. Preserve unrelated
  applications: whole-host observation never authorizes foreign termination.
  Apply current [resource policies and workload holds](AGENTS.md), and preserve
  [shared checkout ownership](CONVENTIONS.md#1-one-shared-checkout-several-sessions)
  and [deployment gates](CONVENTIONS.md#4-installs-versions-and-changelogs).

## Observability is part of implementation

Every startup gate must produce a bounded, actionable reason. Distinguish
loaded, subscribed, callback received, driver alive, dependency ready, assets
ready, controller installed and output observed. A silent retry loop is not an
acceptable readiness strategy. Delayed prerequisites may recover; terminal
errors must identify the failed stage and fail closed.

Always (not only after a behavior failure; author 2026-10-12, CONVENTIONS.md
section 9), capture exact unit/global identity, native state, effective speed,
relevant live baseline, selected bank/slot and final output observation. Rate-limit logs and cap records/tracked units. Log observation
coverage: absence of a camera sample is unknown, not a successful draw. Keep
raw personal-path logs local and ignored; commit sanitized evidence and hashes.
Diagnostics must not send input, take focus, or mutate unrelated units.

## Reporting and closure

Before another live test, give the author the installed version, concrete change,
tests run, what remains unknown, and a short list of distinct checks. Do not make
the author read engineering guides or operate debugging tools; collect existing
logs yourself after their test. If it fails again, preserve that session and
return to this incident process before proposing another correction.

Complete [silent installed verification](CONVENTIONS.md#10-silent-background-game-runs-author-2026-10-12)
before author testing. Close only after the author confirms the behavior and
protected cases are verified. Appearance, motion/feel and audible output
require the author's verdict; automated evidence does not replace it. Record
their words and retain the regression and incident evidence.
For an example, see
[Icon Bearer startup incident](runtime/icon-bearer/INCIDENT_2026-10-07.md).
