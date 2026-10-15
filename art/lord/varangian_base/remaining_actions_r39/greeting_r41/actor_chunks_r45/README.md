# Greeting verification: R45 signature comparison correction

R45 preserves the immutable G83 paired-carry actor `03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad` and the R44 six-job validation route. The correction is confined to comparing the complete native signature in the same JSON representation as its saved authority, and retaining evidence before refusal. See the [G88 causal review](../G88_SIGNATURE_FAILURE.md) for the preserved failed run.

The original signature emitter returns shape-key records as tuples; loading its JSON authority produces lists. R44 therefore rejected equal names and hashes. R45 uses exactly:

```python
after = json.loads(json.dumps(native_after, allow_nan=False))
```

Every category, value, hash, array order and field remains in the comparison. There is no rounding, excluded mesh, armature exemption, model edit, changed action or relaxed physical guard. `ACTUAL_STATIC_SIGNATURE.json` and `STATIC_SIGNATURE_COMPARISON.json` are written before the equality assertion. Strict chunk contracts bind both files, compare the complete actual JSON against the original authority, and verify the diagnostic references. The final assembler binds all six chunks' original diagnostics; its copied first-chunk diagnostics retain their original native paths.

## Confirmed cause and regression evidence

The read-only G89 V2 probe completed with **native exit 0 and caller exit 0**. On the unchanged actor, all three histories gave raw Python equality **false** and complete canonical equality **true**: fresh frame 0, frame 49.5 then 0, and frame 282 then 0. All three actual JSON signature files exactly match the expected SHA `4ca840134041213a1f8c735e46d5ea4c33e37f4079aab3f86afe75a2d827acbd`.

- [G89 diagnostic](D:/CodexArtWork/Lord_Greeting_R41/signature_diag_r45_v2_run_r1/output/DIAGNOSTIC.json): `8d317ba6b7ec11e2240c7c5451c967faa5db4b86d313bc97b768a9d753b39166`.
- [G89 closed resource receipt](D:/CodexArtWork/Lord_Greeting_R41/signature_diag_r45_v2_run_r1/resource/COMPLETE.json): `8488aea6b7c683c7464f36a321e272068b652853c2e7793ffec13f8ab09aec19`.
- [Focused offline regression](D:/CodexArtWork/Lord_Greeting_R41/actor_chunks_r45_signature_regression_r1/REGRESSION.json): `d0b14021432bd9293aa38307264859e8ff597292f96b1d52df51824971289044`.

The regression executes the actual emitter's shape-key expression and the generated production comparison. It reproduces the old false RED on 1,640 tuple records, passes the representation-only correction, and refuses actual action, armature, material, coordinate hash, numeric attachment and shape-key hash changes. It verifies that both evidence files exist before those failed assertions. Nonfinite JSON is also refused. Native key-block storage and existing hashes are explicit offline stand-ins; these tests do not prove real model contacts or replace G89/native action sampling.

## Unchanged full-action gates

The existing schema names intentionally remain `lord_r44_native_chunk_plan/1` and the original R44 chunk schemas. `capture_chunk.py`, `run_chunk.py` and `prepare_chunks.py` are byte-identical to R44. The plan retains six owned index intervals: `0..99`, `100..199`, `200..299`, `300..399`, `400..499`, `500..564`. Global frame is index / 2 at 60 Hz. Each later job first evaluates the preceding index through the original callback, including quaternion state, before its first new sample: **565 unique phases, 570 actual evaluations**.

All original source, fingertip/fist, joint, wrist, constraint, planted-feet, mace-mount, physical-contact and temporal gates remain. Each chunk retains complete paired-carry endpoints, full model/action equality, unchanged inputs and a clean original-handle resource receipt. No failed prefix is reused. Launch remains 5 GiB sustained for 15 seconds, startup bound 300 seconds, live reserve 2 GiB, CPU2/BelowNormal and whole-job bound 1,200 seconds.

The assembler requires all six clean jobs. It checks exact overlap surface vertices and triangle identities, four-rig world/pose/basis matrices, actions, mace and physical/pose/contact witnesses. It reopens the assembled 565-phase banks and compares every owned interval against its original chunk. Its separately reviewed `--recipe-sha256` binds the offline assembler before execution; it is not part of a running native job's frozen dependencies. A final aggregate never implies one uninterrupted native 565-phase process.

## Reproduction commands

Run from the repository root with the configured bundled Python. Output paths must be fresh. The current root-owned sequential operator is already running; these commands document reproduction and must not start a competing native job.

```powershell
$Py = 'python' # Use your configured Python 3 environment with NumPy.
$Art = Join-Path (Get-Location) 'art/lord/varangian_base/remaining_actions_r39/greeting_r41/actor_chunks_r45'
$Work = 'D:/CodexArtWork/Lord_Greeting_R41'
& $Py -B "$Art/test_signature_comparison.py" --expected-signature "$Work/paired_actor_r1/KEYED_STATIC_SIGNATURE.json" --out "$Work/actor_chunks_r45_signature_regression_next"
& $Py -B "$Art/prepare_chunks.py" --base-freeze "$Work/paired_stage2_inputs_r1/FREEZE.json" --root "$Work/actor_chunks_r45_reproduction_plan"
```

The actual active [R45 plan](D:/CodexArtWork/Lord_Greeting_R41/actor_chunks_r45_r1/PLAN.json) has SHA `50c0f6abd97a7d8587682784caedc59946c274f5e0570babbd3d20cc9deed39a`, with 650 frozen inputs. Its operator runs callers serially under `ROOT_G90_R45_CHUNK00` through `05`, stopping on refusal without automatic retries. A single caller's exact interface is:

```powershell
& $Py -B "$Art/run_chunk.py" --freeze $ChunkFreezePath --freeze-sha256 $ApprovedChunkFreezeSha --work $FreshResourceDirectory --resource-grant $RootGrantedToken
```

Only after every original-handle job closes and the six chunks pass, run the separately reviewed assembler with the approved recipe digest (current reviewed SHA `5e1741540420027583bdb4edb5470643eaefcb90d56b33bb3d9a172918b4a716`):

```powershell
& $Py -B "$Art/aggregate.py" --plan $CompletedPlanPath --plan-sha256 $ApprovedPlanSha --recipe-sha256 '5e1741540420027583bdb4edb5470643eaefcb90d56b33bb3d9a172918b4a716' --out $FreshAggregateDirectory
```

At this documentation checkpoint, G89 and the focused regression are complete; R45's full 565-phase aggregate remains pending. Fresh greeting cloth, complete multiview media, author review, native game timing and deployment are subsequent gates. The model, approved two-handed hold and `.7` Talking torso/head source motion are unchanged by this correction.
