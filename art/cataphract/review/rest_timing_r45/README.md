# Cataphract resting idle timing — R45

Author correction to R44: “It needs to be slower, except the horse. Have the horse jerk its head a bit more but keep it brief.” Appearance remains the approved R43 Black horse / mace / white-flower small-round shield assembly. This is a separate motion candidate; R44 and the protected source scenes are unchanged.

## Independent motion clocks

- Rider spine/head source and inherited cloak samples: **3.6 seconds**, twice the previous period. Compatible source rotations use quaternion interpolation between the existing twelve samples. The approved limb/control/finger local bases remain untouched. The rider's seated root still follows the horse's actual torso, so seat movement is not slowed separately from the horse.
- Horse torso, legs, tail and normal idle: **1.8 seconds**, the original native `Idle` frames 0–30 eased out/back. Actual non-neck/head bone bases are checked against that native playback before and after the accent.
- Brief stronger horse head movement: **0.70–1.30 seconds**, with a 0.20-second onset and 0.40-second recovery. It retimes the complete native `Idle` neck/head channels (frames 0–20 then 20–100) and scales their source-relative rotational displacement by **1.65**. All three neck joints and the head stay coordinated; source frame 100 is the neutral recovery. Conservative candidate-specific angle ceilings reject excessive combined local poses. Those bounds are not universal equine anatomy or proof of collision freedom.

`timing.py` exposes the separate clocks in seconds. Changing only a GIF duration would incorrectly slow the horse too. `render.py` resets from native action evaluation and protected baselines each sample, then applies measured seat/prop frames as in R44. No incremental angle accumulation, source mesh edits, finger deformation or material changes.

**Render-evaluation regression caught in this round:** the first probe's pre-render horse head matrices showed the accent, but Blender replayed the assigned native action during rendering and erased it. Those rejected observations and the peak image are retained in ignored `_work`. The corrected adapter samples the complete native horse pose, temporarily unassigns its action while rendering the equipped frame from every camera, and restores the untouched donor before the next time sample. A post-render comparison of both actual pose rigs must remain within 0.000002 matrix units after every image; this verifies that render evaluation did not silently reset the edited pose. The source action is restored at teardown. A pre-render guard alone was insufficient.

## Inputs and limitations

R43 scene/hash comes from `art/horse/kenchoo_coats/darker_black_r43/receipt.json`. The inherited rider source, exact rest mapping and original cloth cache are the same as R44. Regenerate local `_work/source_motion.json` with R44's `extract_motion.py`, then copy it into this candidate's `_work` directory. `probe_horse.py` inventories the actual installed source neck/head matrices across its complete 0–100 frame range before editing.

The cloak is a retimed **existing native Blender cloth bake**, not a new simulation against current equipment. Its inherited loop seam and any measured torso contacts remain disclosed in the reports. Horse barding remains skinned/shrinkwrapped, and plume remains rigidly head-following. Fresh physics, lance/alternate shield fitting, sprite rendering and carrier-table integration are pending independently.

## Reproduce

From the repository root, using headless Blender only:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_timing_r45/probe_horse.py -Tag cat_rest_r45_horse_probe -TimeoutSec 180
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_timing_r45/render.py -ScriptArgs '--verify-only' -Tag cat_rest_r45_verify -TimeoutSec 600
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_timing_r45/render.py -ScriptArgs '--probe' -Tag cat_rest_r45_probe -TimeoutSec 900
python art/cataphract/review/rest_timing_r45/inspect_probe.py
# Inspect complete accent onset and recovery before the full motion render.
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_timing_r45/render.py -Tag cat_rest_r45_full -TimeoutSec 2400
python art/cataphract/review/rest_timing_r45/compose.py
python art/cataphract/review/rest_timing_r45/finalize_review.py
```

Full review: **3.6 seconds**, with 150 ms spacing matching the original horse preview, and finer 50 ms spacing through the brief head movement: **33 rendered samples** covering the complete loop. Motion checks still sample all **72** times at 50 ms intervals. GIF durations preserve actual elapsed time; the horse does not become slower when the review cadence changes. Two close-angle loops, full-horse quarter-view loop, eight full-horse initial stills, and sheets covering every rendered sample. Cycles/hoplite-b production lighting, unchanged approved team colors. Local derived renders and raw matrices stay ignored under the horse-source policy. Public receipts retain hashes and actual check coverage. Numerical checks and our inspection do not replace the author's visual verdict. No desktop, game launch or installation.

## Guarded reuse under concurrent CPU load

The first full CPU job was intentionally stopped after eighteen completed phases as concurrent art jobs made rendering much slower. `make_cache.py` records only whole phases whose post-render assertions completed, and completed corrected-probe images strictly beyond the interrupted current phase. The incomplete phase is excluded. Each reusable image is decoded and hashed; the frozen old recipe and completed log are hashed too. `render.py` checks source/cloth hashes and those authority hashes, then checks each actual image hash before reuse. Newly rendered images still run the native post-render comparison. The resumed pass independently rechecks the complete motion at all 72 sample times and source preservation at teardown. A cache record is prior render evidence, not a newly measured zero error; the manifest distinguishes reuse from fresh checks.

The restart cache is an optional local optimization, explicitly selected by `--reuse` on future render invocations. A clean reproduction without that flag renders every selected review frame, even when a tracked cache receipt exists but its local authority files do not. Reuse additionally requires the original probe authority, source-motion and lighting-config hashes, exact timing/gain parameters and `R45_native_freeze_v1` pose-adapter identity. Bump that identity and re-render after any pose-algorithm change. Do not reconstruct this old-job cache from newer overwritten images or change a hash to bypass rejection. Re-render an image if its provenance or hash no longer matches. `finalize_review.py` preserves the matching original probe authority after public report compaction and drops any cache entry whose actual image hash changed; a fresh unrelated render does not rewrite historical proof hashes.

## Completed inspection, pending author verdict

The complete 3.6-second GIFs and all 33 rendered phases were inspected in front-quarter, side and full-mount sheets; eight initial full-horse views were also inspected. All 72 motion samples passed the native arm guard, with **zero protected rider-basis drift and zero native horse-body-basis drift**. The resumed pass recorded **86 fresh image checks, all with zero post-render pose drift**, plus 27 reused images supported by the prior completed-job guard. Geometry/UVs/weights/rest frames and materials restored exactly, and source SHA remained unchanged at teardown. The clock endpoint and each GIF's exact durations are checked in composition.

Inherited cloak contact checks reach **16 cape/torso surface-triangle pairs**, with zero sampled cape/horse-body, cape/hind-barding and cape/shield pairs. This still needs the previously deferred new cloth work; those numbers do not certify collision freedom. Fresh physics was outside this timing correction. `review_receipt.json` records actual coverage and pending work. Motion remains PROPOSED for the author's review.
