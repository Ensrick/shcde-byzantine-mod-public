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
| 2026-10-12 22:15 | D-01_S-RELEASE-01_D-ABI-01 | FAIL for S-RELEASE-01 and D-01: 4 installed files have no receipt and 10 plugins disagree on their own version; D-ABI-01 link check PASS (29/29 on SE 2.14.1, 0 errors) | checks/D-01_S-RELEASE-01_D-ABI-01/ | Port runtime/units/src to SE 2.14.1 and make AbiMigrate V1 and the startup-hash transform set every version field, then rerun ident.ps1 + table.py as a release gate |
| 2026-10-12 22:15 | S-RELEASE-03 | FAIL: 5 pipeline breaks stop the build before the gates; with shims the gate reports 15 unreviewed or changed files, and only the 39 matching entries got a licence check | checks/S-RELEASE-03/ | Fix the 5 build_release.ps1 breaks and the :473-474 licence skip, register and credit Fantasy scaled armor and helmet test 10, then rerun the gate unshimmed at HEAD with the game closed |
| 2026-10-12 22:15 | FWP-U-36_FWP-D2-01_FWP-D1-02 | PASS on log and installed-byte clauses in both author sessions (19:06 21519866, 20:43 0ADBC14B); author-only clauses (U-BOR-05 matrix, Armorer panel, Medium market, Fish Market, DEC-04 go) not exercised | checks/FWP-U-36_FWP-D2-01_FWP-D1-02/ | Author plays one skirmish with a Border Rider under attack orders and opens the Armorer panel, Medium market and Fish entry; Claude first writes a short test card naming the expected [HYBRID] and panel log lines |
| 2026-10-12 22:15 | FWP-ABI-01 | machine-verified: native-sites 35/35, live AbiCheck 79 sites PASS 29/8 warnings, hash drift reproduced from unchanged c5f98e91 source | checks/FWP-ABI-01/ | Author verdict on the tool row; Claude makes tools/abi builds HEAD-independent and records tool binary hashes in install receipts |
