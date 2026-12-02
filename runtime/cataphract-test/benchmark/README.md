# Same-DLL PNG/DDS comparison recipe — prepared, not executed

This finite recipe measures the two supported Cataphract loader routes. It does
not change the loader, source animations, team masks, original PNGs, DLL,
`info.json`, configuration or another plugin. The installed/native-QA status and
author visual acceptance remain pending. No results are claimed by this recipe.

Frozen identities:

- Runtime0.1.1: source`23010213592674f1af108d102e726c2bbe78bfef`,
  DLL`e50623df2acd67edba180638e640d99d3e97785581bd0323919d66f1f4f0e4b0`.
- All233 DDS bank targets retain their actual asset source`f9c92101...`,
  SHA/version/null-before tuples. Do not normalize these asset sources to the
  loader's different source revision. Original `art/` has232 protected files.
- Selftest0.1.9/source`159501574fb7a81ff6cd33510ce802ffae179ee9`,
  DLL`7eb7fc50...`, from the retained qualified plugin archive. SE2.14.3 is`5cb1c33b...`.
- The real235-target install receipt and sealed bundle remain immutable.
  `bank_20261103.json` contains an explicitly **derived**, planned233-target
  withdrawal projection and restoration manifest; neither is a new historical
  installation receipt.

## Archived startup measurements

Use the offline reader with two closed G0 collector runs. It writes a JSON
report to stdout.

    python -B runtime/cataphract-test/benchmark/read_startup_pair.py startup-pair.json

The manifest contains first and second run objects. Each has a summary
(MEASUREMENT.json), identity (process-identity.json), state (run-state.json),
and csv (memory.csv) pin. Each pin contains path, bytes, and sha256.
Paths may be absolute or relative to the manifest. An optional closure pin
verifies the retained independent receipt.

The report gives exact 100 ns launch-intent and process-creation polling bounds,
sampled pre-menu memory, and separate whole-run peaks. Polling bounds describe
when the menu row appeared in the log. An ordered pair with differing cache
or action coverage cannot establish a format speedup. The
[November 3 observations](../NATIVE_TEST_REPORT.md) describe the original pair.

## Preparation and later dispatch

The coordinator's default writes only small metadata to a fresh owned `_work`
directory. It does not execute installers, ABI builds, collectors or games.
Use Python3.12+ and an explicit existing PowerShell7 executable. From the repo:

```powershell
$recipe = 'runtime/cataphract-test/benchmark/compare_banks.py'
& $python -I -B $recipe --game $game --pwsh $pwsh `
  --out _work/cat-paired-metadata-1 --claim 'CLAIM <active Root claim>'
```

Before actual execution, Root must review the committed source, acquire its
exclusive resource window and create an active WORK_LOG launch/install claim.
Use a **different fresh** output root, and bind the exact commit:

```powershell
& $python -I -B $recipe --game $game --pwsh $pwsh `
  --out _work/cat-paired-actual-1 --claim 'CLAIM <active Root claim>' `
  --ref $recipeCommit --execute
```

No live execution is part of this source-preparation commit. The coordinator
itself has not had runtime/fault-injection qualification. Source/schema checks
are not an installer or game test. Its commands are retained in per-step logs
and RESULT.json; the actual maintained tool receipts remain authoritative.

The exact asset sources point to the existing sealed bundle under `_work`;
there is no new833MB copy. The coordinator writes absolute source paths only
into its ignored, actual restoration manifest. The tracked recipe is portable.

## Finite sequence and recovery

1. Verify the frozen authority/control hashes, original232 PNGs, current two
   Cat plugin files,243 dependency pins and234 configurations. Snapshot the
   complete non-bank plugin/config inventory. Require both maintained G0 and S1
   admissions before withdrawing anything. A refusal at this point leaves DDS.
2. Call `tools/abi/rollback_abi_migration.py --receipt <derived projection>`.
   Exactly233 files move into its preserved rollback archive. Only empty bank
   directories remain. `ArtBank.Select` then selects the original PNG bank.
   Do not roll back the original235-file receipt: that would replace the DLL.
3. Run one PNG G0, then one ordinary PNG S1. Each repeats the maintained
   preflight. If S1 RAM is unavailable, stop immediately and enter restoration;
   do not leave PNG installed while waiting for resources.
4. A `finally` inspects actual targets, regardless of the withdrawal/PNG return
   code. Missing approved files are restored with the existing
   `install_abi_migration.py --bundle <restore-bundle> --expected-targets <exact
   subset> --receipt-dir <owned evidence>`. A partial interrupted withdrawal
   needs only its missing subset. Existing exact files are left in place;
   foreign bytes or unexpected files are refused and preserved.
5. Only after all233 DDS hashes and protected files match, run one DDS G0 then
   one ordinary DDS S1. Verify the DDS/protected state again in final cleanup.

**At most four game dispatches, no retries.** A failed launch or unsafe closure
stops the sequence. No code here kills a game, runner or foreign process. Only
its explicitly created read-only collector can be stopped. A timed-out helper
is recorded by PID and left untouched; its lock blocks conflicting recovery.
An active game, foreign file, failed restoration, hard process termination or
power loss can prevent cleanup. In that case report `PENDING_DO_NOT_HAND_BACK`,
retain the actual receipts and finish recovery after the blocking state clears;
never claim unconditional restoration or overwrite concurrent work.

Existing rollback/install tools keep their locks, hash checks, archives,
journals and whole-install/native ABI checks. They build ABI helpers even in
their `--dry-run` modes; do not mistake those commands for source-only probes.
The runner requires the lock free, so a single outer lock cannot span the games.
The coordinator rechecks the protected cohort between phases; the maintained
tools recheck their write domains under their own locks. This does not make the
whole comparison one atomic transaction or a literal directory rename.

## Safety, measurements and limits

All actual phases require the existing supported private-desktop runner.
No DDS body/factory opt-ins, `-MinWorkingSetGB` override or floor relaxation is
used. Defaults stay G0:8.5GiB physical admission; S1:9.5GiB; minimum12GiB job
commitment,4GiB physical kill floor and8GiB commit floor/margin. The runner's
other guards, provenance, load-order and restoration checks remain enabled.
Copied children force the two safe DOTNET flags; no persistent environment or
cache settings are changed. Existing ABI builds need the exclusive SDK window.

The conservative new peak estimate is2GiB (one833MB restoration, small temporary
page copy, four retained run/log/dump sets); the maintained storage check
requires C:200GiB plus that estimate, and runner disk admission is202GiB. Stop
if the real output estimate grows. Do not delete original assets to make room.

G0's maintained external collector starts first, waits for its source bookend,
and binds explicit SE/harness hashes. S1 has no supported S0 external collector;
use its authoritative gameWS/jobWS/job-commit peaks and actual timestamps.
Inspect raw menu polling bounds, first-menu private/WS sample and lag, graphics
callbacks, normal exit, full restoration, post-ABI, errors and native reports.
For S1 compare all placements, exact Cat action/page/variant requests, actual
read/hash/upload bytes and scoped timings. Retain every >100ms interval.

Previously assessed Animals/PERF failures and the exact five G0 BR exception
records may be observed again without changing any raw verdict. The coordinator
requires the same normalized G0 exception texts (only observed line numbers/UTC
vary); a different failure stops observations. Native-report cause and author
acceptance remain unresolved. A numeric measurement is never QA PASS.

G0 ordinarily waits before Cat art realization. S1 action timing can request
different pages, so compare actual matched work and explicitly retain unmatched
work. The comparison covers loader routes, including eager/lazy work and their
integrity checks. Host pressure, file-cache warming from checks, order and
random actions remain confounds. Do not infer compression-only speedup,
statistical significance, GPU memory, visual correctness or a frame's sole cause.
