# Provider readiness recheck (Codex garrison-provider-readiness-source-1, 2026-12-03)

`GarrisonRecruitmentProviderApi.IsReady` called the registered provider's Ready callback outside the
registry lock and returned its answer even when that same callback had unregistered or replaced the
provider. The candidate returns true only if the same provider entry is still registered after the
callback; false/throw behaviour, per-key independence, carrier/equipment checks and idempotent
registration are unchanged. It closes only revocation during Ready; it is not a lease across the later
Medium, query or native steps.

- `../../src/GarrisonRecruitmentProviderApi.cs` on this branch: the candidate (exact bytes; baseline =
  main's file e78395c2..., which the combined tree also uses).
- `GarrisonProviderReadinessChecks.cs`: Codex's five new consumer cases. They ran inside a private
  70-case fixture assembled from several untracked folders, which is not reproduced here.
- `CANDIDATE.diff`: Codex's diff with folder prefixes replaced by placeholders.

Evidence: Codex's static ABI runs of the corrected Garrison passed on SE 2.14.6 and on official SE
2.15.0 (cpu-runs garrison-provider-readiness-2146-abi-1 and -se2150-abi-1, RESULT passed=true). The
75/75 managed result is recorded only in Codex's own notes; the D: folder's README says no run had
happened when it was prepared. Not re-run by Claude. IsReady is on the default CanRecruit path too, so
this stays off main until it is qualified with the paid path.
