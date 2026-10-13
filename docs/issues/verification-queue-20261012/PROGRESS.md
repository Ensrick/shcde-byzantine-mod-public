# Verification progress (one at a time)

Owner: Claude. Queue: [QUEUE.md](QUEUE.md). States per CONVENTIONS.md section 3; "machine-verified" means a log or
installed-bytes check passed, never ACCEPTED.

| When | Item | Result | Evidence | Next |
|---|---|---|---|---|
| 2026-10-12 20:50 | Critical issues filed | PERF-02 #61, V-15 #62, P-12 #63 | docs/issues/*-20261012 | fix work after harness |
| 2026-10-12 20:58 | Harness H0 (offline build) | in progress | WORK_LOG claim de1178ac | R0 boot census when the author's game is closed |
| 2026-10-12 21:00 | Offline checks 15-26 + V-15 coverage | in progress | read-only workflow | ledger updates per result |
| 2026-10-12 22:15 | V-15-coverage | FAIL - installed coverage RED: 16,704 un-waived reachable slots still draw legacy look-2 art | checks/V-15-coverage/ | Wire audit_coverage_v15.py as the installed-bytes coverage gate (target 16,704 -> 0, ladder fall waiver recorded in COVERAGE.json), then export climb, throw and deaths in the current look for the base bank and all 18 shield banks |
| 2026-10-12 22:15 | U-FIR-06 | FAIL - installed atlas predates the R3-approved firing art and has no bloodless disease death | checks/U-FIR-06/ | Get the author's join list, check that R3's unchanged ready->aim joins keep the right-foot-first order, then build the R3 frozen export adapter with siphon_attachments and runtime AtlasHash rebuilt in one install |
