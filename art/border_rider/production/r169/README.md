# R169: preserve the stale standing pilot before finishing the full bank

State: **source correction and controlled regression only; not applied**.
No original art was moved, deleted, rerendered or exported by this work. No game,
runtime build, install, existing frozen recipe or approval was changed.

The R165 producer completed11 actions and then successfully rendered the full
standing_aim_3 raw input:64 phases by8 facings. Its existing finished-output
directory still contains an older incomplete64-frame facing3 pilot. The strict
`r164/export_support.finished_receipt` correctly rejects its incomplete flag and
different raw receipt binding. The outer capacity controller correctly refuses
to retry this integrity failure as a RAM stop. Those checks remain unchanged.

`known-pilot.json` inventories exactly321 original pilot files (5,959,213 bytes),
the exact full raw receipt, frozen producer controls, stopped states and failure
logs. It contains hashes and relative paths only. It does not contain replacement
pixels. The approved moving-forward pilot and all11 completed action directories
stay outside the recovery scope.

`recover_stale_pilot.py` provides two explicit stages:

```
python -B art/border_rider/production/r169/recover_stale_pilot.py plan --plan <new-owned-plan.json>
python -B art/border_rider/production/r169/recover_stale_pilot.py apply --plan <that-plan.json> --plan-sha256 <printed-canonical-plan-hash>
```

Planning reads exact preimages, checks saved base/variant worker absence, and
writes only the requested new plan file. It does not hash/decode the entire raw
image bank or establish resource capacity for Blender. The printed hash is the
SHA256 of canonical JSON, with sorted keys and compact separators. The plan
binds the recovery source bytes and the canonical known-pilot inventory.

Apply requires committed source/inventory, the exact reviewed plan hash and
unchanged preimages. It acquires R165's existing exclusive `worker.lock`, repeats
worker/recipe/failure-evidence checks, verifies every recorded raw image hash
and shadow-file presence, and enforces the current200GiB C: reserve plus copied
evidence headroom. Original raw receipts do not contain shadow-geometry hashes;
the new tool does not invent that assurance or decode those files.

Before the only original-output mutation, apply writes the full pilot inventory,
reviewed plan and restoration instructions, copies/verifies the closed failure
logs/states and full raw receipt, and rechecks the original pilot/failure state.
It then atomically renames the exact known directory on the same volume to:

`r169/_work/preserved/standing_aim_3-finishedpilot-ff46b08a/finished`

The preserved images and incomplete receipt retain their original bytes. No
full raw tree, scene, project backup or ZIP is made. Unknown, changed, partial,
foreign or already-preserved outputs are refused. There is no force switch or
automatic retry. A failure leaves the original or the verified preservation in
place for inspection; a partial preservation directory blocks another apply.
The preservation includes restoration instructions before the rename. Never
overwrite a new full finished bank when restoring an old pilot.

After successful apply, the unchanged production validator returns no finished
receipt at the old path, so normal `r165/run_bank.py` can generate a fresh full
finish, pack and semantic bank using its existing guards. This tool neither
starts that producer nor marks any frames accepted. Use normal R165 resume,
not the RAM-only `capacity_resume.py`, for this incident. Full29-action and
319-appearance exports, assembled art/residency review, committed DDS/runtime
convergence, guarded deployment, silent installed launch and author QA remain
open before FWP-D2-05 can be promoted or its Preview pin refreshed.

Tests use the unchanged real production receipt function for the old RED and
post-preservation request for a fresh finish. Only small synthetic temporary
art/log files are renamed by tests. Native process absence and raw image/shadow
contents are named controlled boundaries, not Blender/pixel-quality evidence:

```
python -B art/border_rider/production/r169/test_recovery.py --baseline-red
python -B art/border_rider/production/r169/test_recovery.py
```

The first command must fail with `Wrong finished input receipt`; the second
must pass. Tests cover original preservation and stock/completed-action
isolation, exact-plan/inventory/raw/hash/worker/lock/storage/path refusal,
mid-preservation evidence drift, missing shadows and retained partial evidence.
Private execution logs/readbacks are separate from the sanitized incident.
