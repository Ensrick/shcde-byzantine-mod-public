# Queued protected paid-command pair affinity (Codex, 2026-12-03)

A protected paid placement request now captures its owner/context/identity-pair expectation when it is
queued, before any affordability read, and the SDK pre-call admission re-checks that exact pair. A
request that went stale while queued (the pair was replaced during a reentrant policy check) cannot
reserve the replacement pair. No quota or native capability is reserved by the expectation.

- `SOURCE.diff`: Codex's prior -> candidate diff of ProtectedIdentitySaveCoordinator.cs and
  NativeGarrisonPlacement.cs (the prior files exist only in Codex's private tree).
- `candidate/`: the candidate files, exact bytes (hashes in MANIFEST.json).
- `ProtectedIdentityLifecycleTests.PaidAffinity.cs`: the five new managed cases.

Codex's managed run (2026-12-03 09:44Z): baseline 44 passed and failed exactly
PaidAffinityTickAffordabilityReplacementRefusesBeforePrefab and
PaidAffinitySdkPreflightReplacementRefusesBeforeAdmission; candidate 46/46. Not re-run by Claude.
The combined source on the next commit contains every added line of SOURCE.diff (NativeGarrisonPlacement
byte-identical; the coordinator is a later successor that keeps all 31 added lines).
