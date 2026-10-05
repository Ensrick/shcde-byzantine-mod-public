# Claude handoff — Varangian animation review, 2026-10-05

> **Historical (2026-10-05).** Claude resumed and finished steps 2 to 5 below the same day: full motion render, prop check (v2 bounds), packaging, inspection, seal and workbench check. The live record is review/REVIEW_GATE.md and APPROVALS.md. Personal paths in this note were made repo-relative on commit.

## Stop point and current request

The author explicitly ended this session: **“Prepare a handoff claude doc, we're done now.”** Animation work is stopped. Do not resume automatically just because this document contains next steps.

Although the chat originally concerned the Hoplite, the active unit is now the **Varangian, Danish two-handed greataxe loadout, with the round shield strapped on his back**. The current outfit and deeper red cloak were accepted. Latest animation corrections were:

- “Use radgoll phsyics to have him fall”
- “The cloak doesn't seem to have cloth physics either”

We produced an actual Bullet ragdoll and fresh native Cloth bake. The current native scene and checks are saved, but **the complete current preview has not been delivered or approved**. The author stopped us during final motion rendering. No sprites were exported, no runtime was installed, and no game was launched.

## Start with these authorities

Repository: `shcde-byzantine-mod` (the repo root).

Read root `AGENTS.md`, `art/AGENTS.md`, `art/reference_workflow/RUNBOOK.md`, `art/ART_PROCESS.md`, relevant sections of `art/AI_ANIMATION_WORKFLOW.md` and `art/AI_MODELING_WORKFLOW.md`, and `art/varangian/review/REVIEW_GATE.md`. The last file has a new stopped-work entry pointing here; its older “current death R1” entry is historical.

Workbench doctor/routes/sources were run for this work. Original Quaternius UAL1 `Death01` was inspected as a qualitative human-authored fall reference, not copied physics or an exact equipment match. Original GLB SHA-256: `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`. Its original 25-frame five-view sheets remain under `art/varangian/review/danish_death_r1/human_decoded_00.jpg`, `_10.jpg`, `_20.jpg`.

Do not substitute historical trial scenes for the current approved appearance or infer approval from a numerical pass. Preserve the original native guards, rest transforms, rotation modes, finger poses, outfit, masks, materials and previously accepted actions.

## Exact current scene and storage

Review directory, a C-drive junction:

`art/varangian/review/danish_death_physics_r2` (repo-relative)

Actual storage:

`D:/CodexArtifacts/shcde-byzantine-mod/varangian/danish_death_physics_r2`

Current native file:

`Varangian_Danish_Ragdoll_Cloth_R2.blend`

**SHA-256: `646afdc4c508955e7286128e67c0b98ad3ad3129389707e1e98aa0bd18ca4715`**

Treat `build_checks.json` as the current candidate pointer. This scene contains body and axe actions plus two fresh frozen cloth garments. It is a review candidate, not production approval.

Clean immutable appearance donor:

`art/varangian/review/danish_cloak_deep_red_r1/Varangian_Deep_Red_Cloak_R1.blend`

SHA-256: `f4a0a2b789a52bb5a3f0d81d1bd846fe3d15f26f39cb0b4e0a7b9a597b337631`.

The previous keyed death is retained, **not approved**, and superseded by the physics request:

`art/varangian/review/danish_death_r1/Varangian_Danish_Backward_Death_R1.blend`

SHA-256: `8973c1409175e59e8353756ce660a7d409900da8e6f287e3b8b3cf6ec3551c10`.

## What the current R2 actually implements

- Blender 4.4 Bullet, **20 connected body segments**, 3 kg axe, 5 kg shield fixed to the upper torso, passive ground, gravity −9.81, 30 substeps and 100 iterations.
- Approved standing carry entry; a short six-degree backward imbalance. Bodies become dynamic at frame 13. The axe releases and falls separately. Simulation runs to 132; the body then holds through 162, while cloth continues settling. Timeline is 0–162 at 30 fps.
- Equipped convex body hulls sampled from the actual current clothing/body. Body mass centers are anatomical bone midpoints; equipment origins are recentered to convex-volume centroids without moving the collision geometry. These are art assumptions, not measured human mass distributions.
- Native-compatible elbow/knee bending approximately 3–130 degrees. **Bullet Generic hinge angle has the opposite sign from this rig's native flex.** This was checked against a small native flex perturbation and signed relative rotations. Unsigned knee bend alone concealed the earlier hyperextension.
- Initial overlapping convex surrogate pairs are excluded from collision, including sewn seams, fitted grip and straps. Other self/equipment contacts and the ground remain enabled. These exclusions are permanent for those pairs, not a full continuous self-contact certificate.
- All four limbs are fitted into the **unchanged original native FK bounds**. Original closed fingers/toes are retained. Small explicit floor fitting is applied; maximum current vertical correction is **4.121 mm**. Do not call the final native body an exact unadapted physics trajectory.
- Two fresh native Cloth copies: shoulder wrap **1,491 vertices / 379 pins / 1,112 free**, back mantle **779 / 17 / 762**. Thirty stationary startup frames, then gravity, sewn pins, body/gear/ground collisions and self collision. No wind, noise or smoothing substitutes.
- Cloth quality 20, mass setting 0.2 per vertex, tension/compression 30, shear 20, bending 0.45, collision distance 3 mm and self distance 1.5 mm. These solver settings are local art assumptions, not calibrated wool density. Raw 163-frame vertices are frozen into linear one-hot shape keys, with 3 mm Solidify restored afterward.
- Original cloak meshes and keys are preserved hidden; original idle-only additive clearance keys are inactive in this fall. New frozen garments are parented to the turn object for facing previews. Original deep-red material and team attributes remain.

Important implementation files in the R2 folder:

| File | Purpose |
|---|---|
| `physics.py` | Bullet authoring, constraints, release and raw trajectory |
| `fit.py` | Bounded native whole-limb fitting |
| `build.py` | Native body/axe actions and explicit floor fitting |
| `cloth.py` | Fresh native Cloth solve and unfiltered vertex bake |
| `verify.py` | Saved anatomy, floor, pins, cloth/gear contact and corpse hold |
| `contacts.py` | Actual selected arm/chest triangle crossings |
| `preserve.py` | Full original semantic assets/action comparison |
| `render.py`, `package.py` | Production previews, camera banks, encoded-frame sheets |
| `prop_follow.py` | Prepared saved prop/facing trajectory check; **not run** |
| `finish.py` | Prepared evidence sealing/docs; **not run** |

Raw `physics_trajectory.json`, `fitted.json`, `cloth_trajectory.json`, `baked_motion.json`, `R2_Bullet_Authoring.blend`, `R2_Native_Body.blend` and `R2_Cloth_Authoring.blend` are retained.

## Completed checks on current 646afdc4 candidate

`saved_checks.json`, `arm_contacts.json`, `preservation.json` and `cloth_checks.json` bind to the exact current hash.

- **343 saved poses**: quarter frames through 0–60, then integer frames 61–162. Original native bounds, lengths/scales and 44 original finger/toe poses pass.
- Maximum normalized quarter-frame bone turn: **7.004°**, Head at 25.25 during impact. Body corpse-hold matrix error **7.75e−7**.
- Actual surface sampling finds minimum ground penetration **0.569 mm**, shield at 27, within the scoped tolerance.
- Limb target adaptation: maximum endpoints **13.82 mm right arm, 10.57 mm left arm, 1.82 mm right leg, 2.06 mm left leg**. Final legs are approximately 0.48/1.03 mm from raw targets. Arm residuals and all per-frame errors are retained.
- **55 actual full garment/equipment contact samples** and **55 selected arm/chest samples**. Maximum sewn pin deviation approximately **1.643 mm**. Nonrigid cloth deviation from rigid spine transport reaches approximately **0.405 m shoulder wrap / 0.721 m back mantle**; this is movement evidence, not contact clearance.
- Original **180 action curves, 54 meshes, 53 materials, 83 protected rest bones/modes**, UVs, weights, masks, packed-image references and finger poses preserved. Additional unused imported Bullet handoff actions remain; original actions were not deleted.

Material fitting debt remains. Triangle-pair counts depend on tessellation and are not penetration depths:

- Shoulder wrap/chest peak 305 pairs at 9; wrap/mail 242 at 54. Some crossings are in the sewn collar area. Wrap clears the other sampled targets, including shield and axe.
- Back mantle/chest peak 170 at 48; shield peak 16 at 87. Other sampled mantle targets clear.
- Right sleeve/chest peak 135, right hard bracer/background armor 0. Left sleeve/chest peak 213, left hard kit/chest peak 269 during impact. Final hard-kit contacts are 0; sleeve/chest counts 81 right / 15 left.
- Tested bare arm/hand skin against selected chest clears. The original masked upper-arm skin selection is absent, so **do not certify that missing region**.
- Closed fingers cause brief axe/hand crossings at release, peak 1,662 triangle pairs at 18. No finger physics was added. Axe clears the other sampled body targets.

Preservation checks exclude modifier graphs/generated image pixels; native guard checks are separate. Finite geometry sampling is not continuous collision certification. Runtime carrier timing and sprite appearance remain untested.

## Render/evidence state — do not show stale GIFs

**Full-motion GIFs currently in the R2 directory are from the rejected `d5aee214…` candidate. They are stale.** The same applies to `camera_motion.json`, `framing.json`, decoded motion sheets and the old `evidence_files.json`. File existence or PNG counts alone do not establish currency.

Current candidate's completed render banks:

- `camera_stills.json`: current 646afdc4 hash. Eight phases **0,12,24,36,51,78,132,162 × front/right/rear/left/quarter** completed. All eight current `phase_*.jpg` sheets were opened and reviewed. Current body settles horizontally, axe lies on the floor and cloak folds around the shoulders/shield.
- `camera_diagnostics.json`: current hash. Six phases **12,24,36,51,78,132 × front/right/quarter**, hiding cloth and shield, completed. The three current frame-24 diagnostic PNGs were opened; the other current diagnostic sheets have not yet been inspected completely.
- Current close motion PNGs: **55 frames, every 3 frames, 0–162**, completed.
- Current game motion PNGs: **28 frames, every 6 frames, 0–162**, completed.
- Current side motion PNGs: completed **0–48 at six-frame cadence**. Rendering was interrupted during 54 at the author's stop request. Later side PNGs in the folder are older and must not be used as current evidence.

Stopped **only** the verified own Blender render worker PID 4168. Review wrapper session 92714 ended with a deliberate motion-render failure because of that stop. No own workers remain; unrelated chats' Blender processes were left alone.

`package.py` now requires all three camera banks to match `build_checks.json` before packaging. This prevents the unfinished motion bank from being mistaken for current output. It creates fixed union-alpha crops, three full GIFs, complete decoded-frame sheets, eight phase sheets and six diagnostic sheets, **20 evidence entries** total.

**Not done:** current GIF packaging/playback review, `prop_follow.py`, `review_opened.json`, `finish.py`, final manifest/README, final workbench case check, or author review. The workbench case `art/reference_workflow/cases/varangian-danish-death-physics-r2/case.json` is still the initial scaffold, not sealed evidence. No R2 `manifest.json` exists.

## Accepted animations to protect

Consult the individual README/manifest and REVIEW_GATE for exact approval scope. Use original scenes for earlier actions; the R2 scene has a released/reparented axe and death cloth keys, so simply playing an old action there does not restore its equipment/garment state.

| Action / appearance | Accepted scene under `art/varangian/review/` | SHA prefix / scope |
|---|---|---|
| Relaxed stance/axe orientation R3 | `danish_relaxed_axe_angle_r3/Varangian_Danish_Relaxed_Idle_R3.blend` | `acd5f409`, idle and total 70° CCW axe-head adjustment |
| Two-handed alert idle R1 | `danish_alert_idle_r1/` | `d804d1a9`, displayed motion approved |
| Walk R3 | `danish_walk_upright_r3/` | `3aa4a532`, upright walk approved |
| Sprint carry R8 | `danish_sprint_carry_r8/` | `37bfc92b`, moderated raised right axe head/downward bent elbow approved |
| Horizontal chop R21 | `danish_horizontal_arm_drive_r21/Varangian_Horizontal_R21.blend` | `9186157b`, full-body step/rotation and accelerating strike approved |
| Overhead chop R9 | `danish_overhead_extension_r9/Varangian_Overhead_R9.blend` | `eb8ed8de`, accepted in principle; gear fidelity remains separate |
| Victory cheer R1 | `danish_cheer_r1/Varangian_Danish_Victory_Cheer_R1.blend` | `0f5d2d9f`, displayed cheer approved |
| Deeper red cloak R1 | `danish_cloak_deep_red_r1/Varangian_Deep_Red_Cloak_R1.blend` | `f4a0a2b7`, color approved separately |

Do not reinterpret “we're done now” as approval of the unshown current ragdoll. R1 keyed death and R2 physics death remain unapproved.

## If the author resumes this correction

1. Validate the current native hash and authority notes. **No need to rerun the successful physics/body/cloth bake just to finish rendering.** Preserve current candidate before substantive changes.
2. Finish a coherent motion render using `render.py` with no `--stills`/`--diagnostics` argument. Its current implementation rerenders all three motion views; it has no reliable automatic resume mode. A future resume optimization must bind each reused frame to the current hash, rather than testing existence. Use one own headless worker with `-t 2`.
3. Run the prepared read-only `prop_follow.py` check, then `package.py`. Inspect all encoded-frame sheets and the six diagnostic sheets. Label/contact-fix visible defects; do not claim strict contact clearance from existing failed contact counts.
4. Create `review_opened.json` and mark `evidence_files.json` opened only after the actual current evidence is inspected. `finish.py` expects the current hash, all 20 entries and `prop_follow.json`. Reinspect its text and update actual defect/status wording before executing; it is prepared code, not an executed seal.
5. Seal the case and run `tools/animation.ps1 check --case art/reference_workflow/cases/varangian-danish-death-physics-r2/case.json`. There is no `--report` flag. Known contact defects/author-pending status must stay distinct from integrity. Show complete current preview for author review before any sprite export/install.

Useful environment:

```powershell
$taskScratch='D:/CodexArtifacts/shcde-byzantine-mod/varangian/danish_death_physics_r2/_temp'
$env:TEMP=$taskScratch
$env:TMP=$taskScratch
$env:BLENDER_USER_RESOURCES=Join-Path $taskScratch 'blender_user'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONUTF8='1'
```

Blender: `C:/Program Files/Blender Foundation/Blender 4.4/blender.exe`.
Python: the Codex bundled runtime (`%USERPROFILE%/.cache/` codex runtime python.exe), or any Python with Pillow.
Run from repository root with PowerShell `login:false`, Blender headlessly with `--background -t 2 --factory-startup --python-exit-code 1`.

C-drive space is tight; put all large native files, caches and scratch on D. Use `Path(__file__).absolute().parent`, not `.resolve()`, in these junction-backed scripts: resolving changes the ancestry used to locate repository art helpers. `save_version=0`, `compress=False` avoids large backup/version churn.

`run_body.ps1` has trial-preservation copies that would overwrite attempt5 if rerun blindly. `run_corrected.ps1` has no backups and runs physics→fit→build→cloth sequentially. `run_review.ps1` runs checks and all renders sequentially; its stop was intentional. Use narrower steps when their dependencies are already complete.

## Trial history and important corrections

Rejected trials are checkpoints, not quality benchmarks:

- Crouched handoff and very tight hips produced drawn-up legs; preserved as `Rejected_Crouched_Ragdoll.blend` and earlier trajectories.
- Radius-based overlap exclusions did not match actual equipped hulls and caused a large first-free-frame arm impulse. Actual initial hull-overlap exclusions fixed that start. Preserved as `Rejected_Handoff_Ragdoll.blend`/attempt4.
- Explicit transform restoration around rigid-body rotation-mode setup changed the trajectory **by zero**. An earlier claim that this was the cause was corrected. Keep the safeguard, but do not repeat the false diagnosis.
- Stable handoff with vertex-density mass centers and tight joints finished nearly inverted, feet high, axe upright. Preserved as `Rejected_Inverted_Ragdoll.blend`/attempt5 (native `d5aee214…`). **Its GIFs are the stale ones still present.**
- Attempt6 introduced corrected mass centers but used the wrong hinge sign, yielding approximately 249 mm left-leg adaptation error. Its raw/fitted JSON is preserved. It was not accepted or sealed.
- Current corrected sign gives the 646afdc4 candidate above, flat resting torso and approximately 1 mm leg residuals. A repeatable local mass-center/hinge-sign lesson was appended to `art/AI_ANIMATION_WORKFLOW.md`; it is not an approval or universal physics guarantee.

Keep concurrent work untouched. Do not broaden native joint limits, change finger poses or modify immutable source scenes to make a solver pass. Do not launch/control the game or desktop: the author's existing preference is offline/programmatic checks, leaving live acceptance to them.
