# Fire Siphoner prototype release gates

Read the latest F-04/F-05/F-06/F-07 and U-FIR records, installation receipt and
linked incident before a runtime change. The October8 failed-startup review is
`FIRE_REGRESSION_REVIEW_2026-10-08.md`.
The current0.1.57 post-ABI-repair failure is reproduced in
`../../docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md`.
Read `../../AUDIT_2026-10-08.md` and follow the shared-install lock, journal and
assembled-stack compatibility rules. An ABI PASS with the existing196280 shared
site warning is not a Fire Siphoner activation pass.
Read `../../DEPENDENCY_MAINTENANCE.md`; fresh official dependency currency and
exact build/deployment hashes are prerequisites, alongside startup/coexistence.

The prototype may change mechanics. Freeze its current intended behavior and
protected features per release. Do not silently treat a disabled stream backend
as a valid Fire Thrower variant. A documented deliberate redesign is different
from an unintended regression.

## Before installing a correction

- Require a named production-initialization test with the installed Script
  Extender's expected patched entries. Pristine disk pinning alone is insufficient.
- Inventory exclusive patch sites and dependency-owned callable routes; verify
  ABI, forwarding and cleanup. Preserve rejection of unknown incompatible hooks.
- Require registered-route projectile interception and failure-injection tests.
  Verify both projectile types, stock carriers, dead/recycled identities,
  multiplayer, missing assets, resource limits and partial initialization cleanup.
- Run native suites from the committed export, naming simulated boundaries.
  Review the entire delta independently where native/lifecycle risks remain.
- Verify candidate/dependency hashes and named required scenario receipts.
  A total assertion count or unrelated-method preservation result cannot replace
  startup/behavior checks. Until the missing composition gates are implemented,
  record the correction as PROPOSED, not ready for another author test.

The F-07 planner correction implements these pipeline gates in the scoped
candidate build and guarded installer; see
[FIRE_PLANNER_REPAIR_2026-10-08.md](FIRE_PLANNER_REPAIR_2026-10-08.md) for the actual
production fixture and its synthetic boundaries. Require a fresh exact-candidate
receipt, independent review and current dependency inputs on every promotion.
The historical .55/.57 guard reproducers remain failure evidence. Passing offline
checks does not establish corrected gameplay or close U-FIR-02/F-07.

## After installation and the author's launch

The author launches/tests; agents read existing evidence without input or focus.

1. Verify the captured plugin's hash and log session version match the candidate.
2. Run `checks/fire_session_gate.py --require startup` on that session. It must
   exit0 before describing combat as active. Missing sample means unknown/fail.
   Any terminal combat failure or per-shot native fallback blocks promotion.
3. Require `--require release` and `--require contact` when those scenarios are
   exercised. A native Post-release capture is only visual evidence. A positive
   direct-contact `hp_removed` trace is different from ground-fire damage.
4. Require `--require approach` for the explicit ordered-pursuit scenario. It
   establishes a positive native path request with the attack order preserved;
   the author must still verify actual movement and firing.
5. Record the author's distinct verdicts: weapon smoke test, distant approach,
   between-facing coverage, cancellation, stock carrier, relevant save/load and
   failure/capacity conditions. Close only verified in-scope requirements.

Gate receipts are capability observations, not author acceptance. Do not rerun
the same failed build for feedback or fabricate a ready trace. Preserve failed
inputs/logs and return to the incident review. Keep historical install receipts
immutable; current work items carry the latest FAILED/QA state.

## Read-only commands

```powershell
python runtime/units/checks/collect_fire_incident.py $gameDir $newCaptureFolder
python runtime/units/checks/test_fire_session_gate.py
python runtime/units/checks/fire_session_gate.py --log $capturedLog --plugin $capturedDll --expected-version $releaseVersion --expected-dll-sha256 $releaseHash --require startup --out $gateReceipt
```

No command above launches the game or accesses its UI. Raw logs remain local;
commit sanitized hashes, reasons and declared coverage limits.
