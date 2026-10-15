# Smaller clean greeting validation jobs, R46

R46 changes the partition of the remaining validation work. The immutable G83 scene `03bb307c…7b2dad`, R40 model source `dd831b45…3005d06`, paired grip, actions, 0..282/60 Hz clock and every original physical, joint, temporal, canonical-signature and resource gate remain unchanged. There are no model/key/save writes.

The latest full R45 retry03 was stopped below the 2 GiB live RAM reserve near finalization. It wrote 101 observation/critical rows but no complete `CAPTURE` or `CHUNK`. [Preserved failure](D:/CodexArtWork/Lord_Greeting_R41/r45_retry03_r3_reserve_failure_v1/PRESERVED.json), SHA `a99dfef3bc5df73f40533894f7e57f384834ce869851b14b597bd6878a86cdf5`, retains those failed bytes and all 650 unchanged inputs. None of its rows is reused. Smaller jobs reduce the number of owned phases lost before clean signoff; they do not guarantee memory availability or faster source checks. The user directed: keep everything running and wait for memory; do not stop foreign jobs.

## Fixed mixed plan

`kind` is explicit on each plan row. The first three are the actual existing clean R45 producers from exact `PLAN_RETRY_R4`, SHA `a4681f1e51403f9fe4140b6e9a32749c75b2a39fab2e093353425fa6c6ce7d77`; index1 is **chunk_01_retry_r2**, not the failed original01. Their maps, freezes, CHUNK receipts and clean resource hashes are pinned and validated by the unchanged original R45 contracts. New R46 native callers refuse indices0..2.

| Index | Kind | Owned global indices | Preceding actual context |
| --- | --- | --- | --- |
| 0 | existing_r45 | 0..99 | none |
| 1 | existing_r45 | 100..199 | 99 |
| 2 | existing_r45 | 200..299 | 199 |
| 3 | new_r46 | 300..324 | 299 |
| 4 | new_r46 | 325..349 | 324 |
| 5 | new_r46 | 350..374 | 349 |
| 6 | new_r46 | 375..399 | 374 |
| 7 | new_r46 | 400..424 | 399 |
| 8 | new_r46 | 425..449 | 424 |
| 9 | new_r46 | 450..474 | 449 |
| 10 | new_r46 | 475..499 | 474 |
| 11 | new_r46 | 500..524 | 499 |
| 12 | new_r46 | 525..549 | 524 |
| 13 | new_r46 | 550..564 | 549 |

Global frame is index/2. Completion requires **14 clean jobs, 565 unique phases, 578 actual evaluations and 13 duplicate contexts**. Each new job begins with the actual preceding phase through the original full callback, priming the quaternion state before the next temporal step. Initialization and classifier calibration remain at original frame0. The last job has 15 owned phases plus one context.

The resource caller retains the original 5 GiB/15-second/300-second startup gate, 2 GiB live reserve, CPU2, BelowNormal, 1,200-second job bound and original retained process handle. Exact-contact fallback budgets remain 10,000 attempts/30 cumulative seconds/0.5 seconds per attempt per job. The aggregate honestly discloses 14 constructor calibrations and all 578 observations, including 13 contexts, with summed statistics and per-job resets. No aggregate-wide 30-second budget or single native565 process is claimed.

## Prepare only after peer review; run one new member at a time

`prepare_chunks.py` strictly validates the three original results, preserves the original 650-input closure and adds new code plus explicit old plan/receipt references. Use a fresh root; do not edit frozen R45 files or failed outputs.

```powershell
& $Py -B "$Art/prepare_chunks.py" --existing-plan "$Work/actor_chunks_r45_r1/PLAN_RETRY_R4.json" --existing-plan-sha256 'a4681f1e51403f9fe4140b6e9a32749c75b2a39fab2e093353425fa6c6ce7d77' --root "$Work/actor_chunks_r46_r1"
```

Here `$Art` is this R46 directory and `$Work` is `D:/CodexArtWork/Lord_Greeting_R41`. `contracts.validate_plan(plan)` read-only validates the fixed table and original clean producers. `contracts.validate_member(row)` checks a fresh new member's inputs only; it explicitly makes no native-success claim. After a job closes, `validate_member(row, completed=True)` requires its actual CHUNK and clean original-handle resource receipt.

Run indices3..13 manually/sequentially, only after root grants capacity and the preceding job actually closes successfully. Never use the old six-job/570 operator on this plan. The exact caller interface for the first new member is:

```powershell
& $Py -B "$Art/run_chunk.py" --freeze "$Work/actor_chunks_r46_r1/chunk_03/FREEZE.json" --freeze-sha256 $ApprovedMemberFreezeSha --work "$Work/actor_chunks_r46_r1/chunk_03/resource" --resource-grant $RootExclusiveGrant
```

Stop on refusal, preserve that attempt and prepare a fresh case only after explicit root direction; no automatic retry. The runner still verifies actual native completion, full output evidence and unchanged inputs. It produces one CHUNK, never a completed actor by itself.

After all 14 clean producers exist, run the separately hash-pinned `aggregate.py` with `--plan`, `--plan-sha256`, `--recipe-sha256` and a fresh `--out` under the existing `D:/CodexArtWork/Lord_Greeting_R41` root. It revalidates original R45 provenance and all new jobs, compares all 13 exact geometry/topology/four-rig/basis/mace/contact boundaries, and reopens every assembled565 interval. Final `lord_r41_greeting_actor/1`, source clock and required proof inventory remain unchanged for the greeting cloth/media consumers. Fresh cloth, complete three-angle media and author acceptance are still separate pending work.

## Offline coverage

`offline_checks.py --out <fresh-dir>` adapts the existing production-source fixtures to all 14 domains/13 joins. It tests global/local offsets, complete565 packing/readback, changed topology/count/rig/surface boundaries, old-producer relabelling and new-caller refusal of old indices. Native geometry/BVH APIs are explicit stand-ins; these checks establish neither real contacts nor native resource success. Peer review and actual original/new resource receipts remain required before completion.
