# Exact disjoint-candidate correction, R47

R47 continues the same saved paired-carry greeting. It changes no model, keys, poses, grip, clock, material, rig or source motion. The source remains R40 `dd831b45…3005d06`, and the saved G83 actor remains `03bb307c…7b2dad`, frames0..282 at60Hz.

The R46 job07 failed at global phase421/frame210.5: Blender BVH reported two candidate hand/mace pairs, but their actual binary64 triangle sections are strictly separated by approximately0.310555µm and0.149282µm. The original point extractor correctly returned no intersection points. Blender4.4's `PyBVHTree` stores coordinates as `float (*coords)[3]`; this explains why its lower-precision candidate report needs confirmation against the original coordinates. [Blender4.4 source](https://github.com/blender/blender/blob/v4.4.0/source/blender/python/mathutils/mathutils_bvhtree.cc#L76-L82). The failed job remains preserved and none of its rows is reused.

## Narrow correction and unchanged gates

`build_chunk.py` uses the unchanged R43 critical-class factory and original V3 positive-point rescue. Only an unresolved result with **fewer than two points** may call `contact_separation.prove_disjoint`. That helper uses exact rational arithmetic on the original ordered binary64 triangles. It returns a proof only for two nondegenerate, noncoplanar plane-cut segments with a strictly positive interval gap. A proved-disjoint pair is recorded as `strict_disjoint_not_holding`; it receives no holding exemption. An unresolved crossing, tangent, endpoint touch, degenerate or coplanar relation retains the original holding/refusal path. Results already containing two or more points bypass the new helper entirely.

The original genuine-hand, exact shaft classification, grip cylinder/axial band and weapon/body/head gates remain unchanged. The complete original `evaluate` AST is retained after removing only the new negative-proof insertion. Proofs include both input triangles and their hash; they contain no timing values.

The original positive rescue and new negative proof share the **same diagnostic dictionary and budget**: combined attempts≤10,000, cumulative exact time<30seconds, maximum attempt<0.5seconds per clean job. The wrapper checks the shared budget before every original point query, so no10,001st exact attempt can run. No budget or physical tolerance is increased.

`proved_disjoint_bvh_candidates` is emitted only when a proof actually exists. With no correction, the entire old critical dictionary is unchanged, including the boundary between retained phase399 and new context399. The aggregate still compares every key and all surfaces, topology, four-rig matrices, bases, actions, mace transform, joints and contact streams at all13 joins; it does not discard new fields to force equality.

## Fixed mixed provenance

The exact prior plan is R46 `PLAN_RETRY_R2.json`, SHA `7d74950b070123b516b41b3558a8c68f8f6ffe41ae7bd0da04888296db507008`.

| Indices | Kind | Owned global phases | Validation authority |
| --- | --- | --- | --- |
| 0..2 | existing_r45 | 0..299,100 per job | Unchanged original R45 validator, exact freezes/CHUNK/resources |
| 3..6 | existing_r46 | 300..399,25 per job | Unchanged original R46 validator, exact freezes/CHUNK/resources |
| 7..12 | new_r47 | 400..549,25 per job | Fresh R47 native job for each domain |
| 13 | new_r47 | 550..564,15 phases | Fresh R47 native job |

Each noninitial job also evaluates the actual preceding phase. Thus completion still requires **14 clean jobs,565 unique phases,578 actual evaluations and13 duplicate contexts**. The existing jobs are not relabelled as R47-produced evidence. The first650 original dependencies and R46's665-input maps remain intact; new code, exact old receipts and the reviewed helper are additionally bound. The retained index1 is the successful R45 retry, and retained index3 is the successful R46 retry—not their failed originals.

All original model/signature/fist/wrist/source/temporal gates remain. Resources remain5GiB/15seconds/startup300seconds, live2GiB reserve, CPU2, BelowNormal,1,200seconds per job and the original retained process handle. Aggregate statistics disclose14 calibrations,578 observations and per-job budget resets; no single full565 native process or aggregate-wide30-second budget is claimed.

## Prepare and run after review

Use `$Art` for this R47 directory, `$Work` for the existing private greeting work root, `$Py` for the bundled Python, and a fresh `$Case` under that root. Preparation must follow independent code/helper review and root approval. It verifies all seven retained results with their original validators before writing any new case.

```powershell
& $Py -B "$Art/prepare_chunks.py" --existing-plan "$Work/actor_chunks_r46_r1/PLAN_RETRY_R2.json" --existing-plan-sha256 '7d74950b070123b516b41b3558a8c68f8f6ffe41ae7bd0da04888296db507008' --helper-sha256 'a47b6efe9bcee2028dc771fa54555a3ec9a8669042964914307121a813533750' --root $Case
```

`contracts.validate_plan(plan)` read-only validates the fixed mixed table and seven retained successes. `validate_member(row)` checks fresh new inputs only; `validate_member(row,completed=True)` additionally requires the actual complete CHUNK and clean closed resource receipt. Neither inputs nor a partial prefix count as native success.

Root runs new indices7..13 one at a time, only after an exclusive grant and the preceding actual clean closure. Do not use the old six-job operator or automatically retry a refusal. The first new member's caller is:

```powershell
& $Py -B "$Art/run_chunk.py" --freeze "$Case/chunk_07/FREEZE.json" --freeze-sha256 $ApprovedFreezeSha --work "$Case/chunk_07/resource" --resource-grant $RootExclusiveGrant
```

After all14 actual successes, separately hash-pin and run `aggregate.py --plan <path> --plan-sha256 <sha> --recipe-sha256 <reviewed-sha> --out <fresh-path>`. It revalidates all old/new evidence and13 exact contexts, reopens every assembled interval, and retains the existing `lord_r41_greeting_actor/1`565-phase authority format for cloth/media. Fresh cape physics, complete three-angle movies, author acceptance and game deployment remain pending.

## Bounded offline evidence

`offline_checks.py --out <fresh-dir>` exercises all14 domains,578 evaluations,13 exact joins, global/local offsets, complete565 bank packing/readback and hostile boundary/provenance/index changes. `contact_adapter_checks.py` executes the actual adapted original method with explicit BVH/native stand-ins: len0/1 strict-negative proof, unresolved real/coplanar refusal, len≥2 original holding behavior, unchanged no-correction dictionary and retained body/hand gates. The production helper has a separate22-case regression and independent actual-phase421 review. Offline fixtures establish control flow and packing; they do not establish native model clearance, resources, visual acceptance or deployment.
