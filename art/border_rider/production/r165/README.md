# R165 full base export

The author accepted the shown R164 paired-sprite pilot: "Looks pretty good,
next?" Exact shown media and its limited verdict are in `pilot_approval.json`.
Approved 3D scenes and R164 runtime/export recipes stay unchanged.

This step exports every facing of the frozen 29-action base bank: 13,736
phase/facing pairs, separate horse/rider beauty and 3D material-ID masks, and
the established projected shadow. The verified complete moving-forward raw,
finish, atlas and semantic receipts are reused. The one-facing standing pilot
is not substituted for a complete eight-facing action.

`run_bank.py` uses one hidden Blender 4.4 process, two CPU threads and BelowNormal
priority. Native launch floor is 8 GiB available physical memory (raised after
the observed capacity stop); CPU finishing uses 3 GiB, live reserve stays 2 GiB;
the worker stops only its own process handle if capacity drops. A missing floor
for 15 minutes stops the queue for review. An unfinished/unreceipted action is
preserved and refused rather than silently reused. No other process is killed.
Every source/recipe hash is checked, and every complete block has its own
receipts. `plan.json` records the measured disk budget and frozen inputs.

The actual first native attempt hit the live reserve after 142 seconds while
other work consumed memory. `capacity_resume.py` preserves that raw attempt and
log intact, then waits for 8 GiB to stay available for 30 seconds before resuming.
Only a proven memory-guard stop from an ended owned worker may take this path;
code, image, hash or other failures still stop for review. Two capacity retries
and a six-hour overall capacity wait are bounded. Completed receipts are reused;
unreceipted partial pixels are archived and rerendered, never adopted silently.
`_work/resume_status.json` is the current outer-queue state; the inner
`progress.json` can be an older stopped attempt while the queue waits.

Actual current worker/action/stage/child PID and completed counts are written
atomically to `_work/progress.json`. `_work/worker_stdout.txt` and individual
stage logs retain progress/failures. No "running" claim is valid without an
actual live worker/child and advancing log/receipt. On completion, a full native
semantic pixel audit must find zero upper pixels in every lower image; only
then are `EXPORT_RECEIPT.json` and the R164 `layer-audit.json` produced.

Run with the bundled Python:

```
python art/border_rider/production/r165/run_bank.py --blender <Blender4.4.exe>
```

This is the Bay/Chi-Rho base appearance. Six-coat and accepted round-pattern
exports/pools, remaining state/cloth joins, disease variant, package/staging,
guarded installation and author in-game acceptance remain separate open work.
The worker never changes game files, runtime DLLs, original scenes or shared
recipes, and never launches the game or uses the desktop. A completed export is
not an installed or accepted unit.

R167 recovery (author's2026-10-15 session): a second live RAM stop revealed that
the controller's Windows PID check mistook an exited process with a retained
handle for a running worker. The actual-child regression is now covered, and
the native launch/resume floor is12GiB stable30s. The live2GiB reserve and CPU
3GiB floor are unchanged. Prior scripts/plans/states/logs/partials are preserved;
see `../r167/README.md` and `RECOVERY.json`. No native scene, pixel recipe,
runtime or game change is included.

`STARTUP_INCIDENT.json` preserves the first launch's parameter-name collision,
which stopped before Blender. The corrected actual startup/status/failure-cleanup
path and a hidden nonzero Python-child refusal pass three `test_queue.py` checks;
they do not certify Blender capacity or completion of this bank.
