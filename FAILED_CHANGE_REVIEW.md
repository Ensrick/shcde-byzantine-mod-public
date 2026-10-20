# Mandatory failed-change review

This checklist supplements [ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md), which
defines the project's runtime lifecycle/identity/output and deployment gates.
Read both; component-specific incident records implement them without replacing
the shared policy.

Standing instruction from the author, 2026-10-07: “The changes do not work.”
“You must adhere to the highest strictest engineering standards possible.”
“Never close an issue unless it's verified as fixed.” This applies to every
project component and every AI session, including companion repositories.

## Failure protocol

1. Reopen the issue immediately. Preserve the exact author report. Separate
   installed bytes from behavior: an install receipt remains historical evidence,
   but does not imply acceptance. Never edit a receipt to manufacture a verdict.
2. Claim the investigation in WORK_LOG; respect other sessions' files. Freeze
   the failed source commit, installed version, hashes, dependencies and logs.
   Preserve evidence before restarting or overwriting it. State collection time,
   whether the log changed during collection, and any missing session boundary.
3. Recover the current requirements from the author's actual words. Write an
   acceptance matrix covering scope, preserved behavior, failure conditions,
   lifecycle, persistence and coexistence. Label superseded instructions.
4. Audit the complete production path, not only the changed function. Review
   initialization ordering, ownership/cleanup, callback forwarding, concurrency,
   native ABI, bounds, save/load, rendering/cache invalidation, compatibility and
   rollback as applicable. Each finding needs severity, source location,
   evidence, confidence, remediation and a verification gap. Separate an observed
   symptom, a reproducible code defect and a hypothesis about the live cause.
5. Build a minimal reproducer. Prefer actual production source with controlled
   boundaries to a rewritten copy. Show the failed baseline failing first.
   Explain what stubs/emulators cannot prove. Include failure injection and
   startup/lifecycle tests when those boundaries caused the incident.
6. Add bounded, machine-readable diagnostics at each relevant stage. Report
   capabilities independently; “loaded/ready” is not a working feature. Preserve
   native forwarding, avoid hot-loop I/O, record errors without log floods,
   disclose instrumentation cost and make high-frequency counters switchable.
7. Apply the smallest justified correction in a separate candidate. Keep the
   failed release reproducible. Run the same regression against both sources;
   unexpected failures must stop the runner. Review the complete diff again for
   unintended changes. Record unresolved risks instead of declaring them passed.
8. Before deployment, complete the applicable build/static/integration gates,
   version and changelog, committed-source installer, baseline verification and
   rollback receipt. Before author testing, verify the installed candidate through
   the silent background launch in [CONVENTIONS.md](CONVENTIONS.md) section10.
   Never operate the desktop. If required live evidence is unavailable,
   say so and keep the candidate/issue pending; do not invent results.
9. Close only after the original failure and **every in-scope acceptance
   condition** are verified on the corrected installed version. Record exact
   source/version, scenario results, evidence and the author's in-game verdict
   for visible/gameplay changes. A compile, pure unit test, emulator result,
   screenshot from another version, elapsed time or silence cannot close an issue.
   An intentionally deferred requirement remains open or a linked open issue.

## Required incident record

Keep one live record per incident with: issue ID; failed baseline; author report;
requirements matrix; evidence inventory and hashes; findings ranked by severity;
root-cause confidence; baseline RED and candidate results; instrumentation guide;
open risks; exact installation state; remaining verification; reviewer and date.
Cross-link companion and main backlog rows. Do not create duplicate status claims
in historical handoffs. Report what is **observed / reproduced / proposed /
installed / verified** explicitly.

The L-18 landscape incident implements this process in
`../shcde-landscape-themes/docs/engineering/L18_040_FAILURE_REVIEW.md` with an
offline collector, production-source regression runner and an executable
acceptance gate. These are tools for evidence, not a substitute for the author's
in-game verdict. A single-agent second pass must not be described as independent
review; obtain an independent review when authorized and available.
