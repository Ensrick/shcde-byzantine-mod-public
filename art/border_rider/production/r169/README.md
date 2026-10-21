# R169: preserve the stale standing pilot before finishing the full bank

State: **exact pilot preservation applied by Root at2026-10-21T22:03:22Z;
post-preservation readback PASS**. All321 original pilot files retain their
hashes in the preserved directory. The old production finish path is absent;
the complete512-frame raw receipt and recorded image hashes remain unchanged.
Frozen controls, original failed evidence and the content-verified preserved
copies match; recorded workers are absent and the producer lock is free.
No art was deleted, rerendered or exported. No game, runtime build, install,
existing frozen recipe or approval was changed.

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
receipt at the old path. The producer can generate a fresh full finish, pack
and semantic bank using its existing guards, but a full R165 loop is outside the
current finite proposal below. The RAM-only `capacity_resume.py` is unsuitable
for this integrity incident. No frames are marked accepted. Full29-action and
319-appearance exports, assembled art/residency review, committed DDS/runtime
convergence, guarded deployment, silent installed launch and author QA remain
open before FWP-D2-05 can be promoted or its Preview pin refreshed.

## Finite downstream source proposal; not executed

`finish_recovered_action.py` proposes only the existing `finish.py` and `pack.py`
for standing_aim_3. It reuses the unchanged R165 guarded child launcher, original
receipt validators and shared producer lock. Operation status/logs and child
TEMP/TMP use a new owned R169 directory; the stopped R165/R166 evidence and
frozen plan are never overwritten. No whole-bank loop, mode/force switch or new
resource/process harness is introduced. Its exact reviewed plan and committed
source are required before an explicit `run`; `plan` creates no art output.

The finite peak estimate is4GiB, conservatively above both the measured forward
action's approximately69MiB finished-plus-atlas output and a roughly3GiB poor
compression bound for2560 full384-square RGBA frames plus24 atlas textures.
It includes4KiB C: allocation rounding and metadata/temp headroom. The existing storage
launcher runs FreeSpace against the actual C: output directory before each
stage, requiring200GiB reserve plus this peak; its unchanged3GiB CPU launch
floor,2GiB live RAM reserve, native-free child environment, stage deadlines and
owned-child cleanup remain. The source proposal has not run those stages.

`semantic_probe.py` **renders new red/blue diagnostic pixels in Blender**.
It cannot complete its existing geometric-isolation proof from the saved raw
beauty/ID images without changing that proof contract. Under the current
no-new-render instruction, it is not dispatched. A successful finite operation
must therefore say `finishpack-complete-semantic-pending`, with full action
completion false. Native semantic proof requires separate explicit authority.
It remains part of the full29-action/319-layer release gates.

The six dispatcher regressions use fake child work plus the original production
receipt validators. They verify finite nonrender dispatch, unchanged failed
state/pilot preservation, result/plan/lock refusal and failure cleanup. They do
not run real finishing/packing or establish pixels, capacity or performance.
Root review and explicit execution authorization remain pending.

```
python -B art/border_rider/production/r169/finish_recovered_action.py plan --plan <new-finishpack-plan.json>
python -B art/border_rider/production/r169/finish_recovered_action.py run --plan <that-plan.json> --plan-sha256 <printed-canonical-plan-hash>
```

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
