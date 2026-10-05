# Byzantine Lord — hand-off to Claude, 2026-10-05

> **Status 2026-10-05 (Claude):** continued in
> [strike_r18/R21_CLOTH_TRIAL_19.md](strike_r18/R21_CLOTH_TRIAL_19.md). Trial 19 is PROPOSED
> and awaiting author review. Checklist items 1-5 are done there; item 7 is its Lessons section.
> This note is kept as written, apart from one personal path removed in d8cf35ff.

## Start here

The author has stopped Codex's work and handed this Lord to Claude. Do not
continue the other units from this chat's historical plans. Work in
the shared main checkout of this repository. Other chats use this checkout;
it contains extensive unrelated modified, deleted and untracked files. Do not
stage, restore, clean or commit the whole checkout.

**Current result is unfinished and not author-approved. Nothing was exported
to sprites or installed in-game in this correction.** The new motion has a
complete recovery and passes its scoped native motion checks. A fresh native
Cloth solve exists, but still clips the right arm/bracer during recovery.
Finish this correction and show a multi-angle animation before export.

Read root `AGENTS.md`, `art/AGENTS.md`, `art/reference_workflow/RUNBOOK.md`,
`art/ART_PROCESS.md`, `art/AI_ANIMATION_WORKFLOW.md`,
`art/AI_MODELING_WORKFLOW.md`, the combat reference guide and
`art/lord/animation_review/motion_safety_r16/README.md`.

## Author's active direction

- Complete the overhead mace strike and recovery. Use the shoulders and upper
  body; visibly bend at the waist and crouch into the strike. Keep soft elbows,
  smooth motion and a stable grip. Do not substitute excessive elbow movement
  or locked arms for shoulder/trunk travel.
- The cloak clips through the body and appeared to lack cloth physics. Replace
  rigid transport with **actual Blender Cloth**, active deforming colliders,
  gravity, and no wind/noise. Its neckline stays attached; the free cloth drapes
  naturally. Check the entire action, including the return to raised stance.
- Preserve deep-purple pants, gold details, textured armor, the stable jacket,
  original curled fists and all established model details. No finger posing or
  mesh deformation to fake a grip; no stretching limbs or weakening limits.
- Headless Blender only. Do not control the desktop, launch the game, or deploy
  unreviewed sprites. The author reviews images/GIFs first.

## Exact saved inputs and evidence

All heavy files are on **D:** because C: had less than 1 GiB free at hand-off.
Keep media, caches and new scenes on D:. Paths below are local, not committed
portable assets; include them explicitly if moving the work to another machine.

### Latest complete motion, before cloth

`D:/CodexArtBackups/lord-attack-r21/Lord_R21_Waist_Attack_PRE_CLOTH.blend`

SHA256 recorded by reopened audit:
`990005ba520d0ff5c40776cac608ad6c9f389a8d804485d28ec64614296c8de8`

- Frames **0–160**, 30 fps, 5.333 seconds; paired native arm/weapon motion and
  time-based recovery. New actions: `Lord_R21_Waist_Led_Complete_Attack` and
  `Lord_R21_Coupled_Mace`.
- An additional 18-degree distributed trunk hinge: spine_01 14 degrees,
  spine_02 4 degrees, layered onto the retained support motion. Source native
  arm guides were smoothed; complete recovery uses time rather than inverted
  attack phase. Terminal elbow target is 36 degrees, not a relaxed guard limit.
- `authoring_report.json` in the same folder records the source and samples.
- `verification_motion.json`: **641 quarter-frame** reopened observations pass
  the existing native guard and equipped torso/grip checks. Minimum measured
  elbow flexion **27.000624 degrees**, maximum palm/socket error **2.830359 mm**.
  Body topology remains 2619 vertices / 3460 faces.
- Two between-frame fits at 29.5 and 119.5 were repaired by native coupled
  projection, without changing constraints or fists.
- This numerical pass is **not** visual author approval or whole-costume
  clearance. Full motion playback has not yet been packaged/reviewed.

### Latest actual cloth candidate — use trial 9, not the root cloth file

Folder: `D:/CodexArtBackups/lord-attack-r21/cloth_trial_9/`

| File | Role |
| --- | --- |
| `Lord_R21_Cloth_Attack_REVIEW.blend` | Complete motion with deterministic direct cloth-output bake |
| `Lord_R21_Native_Cloth_Setup.blend` | Editable native solver, collar input and active collider setup |
| `cloth_raw.npz` | Fresh raw solver positions, 220 frames × 1225 vertices, and pin IDs |
| `cloth_report.json` | Source/output hashes, solver configuration, sampled contact checks |
| `cloth_progress.json` | Sampled collider and actual displayed-surface crossings |
| `cape_arm_contacts.json` | Reopened displayed cape/arm intersection locations |
| `sample_sheet.png` | Inspected six-phase, three-angle material contact sheet |
| `fast_frames/` | Those individual quarter, side and rear images |

Recorded SHA256s:

- Review scene: `b28d69af0fdff12fc582428cbcffab8bed5863415770002b28f9d1503ff4431f`
- Native setup: `a4c5a501f1bcdd620ff7fcdc521bbbdf02983e4aaa9e3add8addafa95cd73983`
- Raw simulation: `df600dec40e367435f9576e4caf21f0d5e599f66329fabca0821c403212d76ab`

The motion is shifted **+60 frames** for cloth settling. Review frames are
**60–220**, 30 fps; frame 60 corresponds to motion frame 0. The review bake
is `Lord_R21_Simulated_Cape_Bake`. The editable hidden solver is
`Lord_R21_Cloth_Solver_Cape`. The old `Lord_R43_Settled_Cape` is hidden.

Physics: 1225 sheet vertices, 37 fixed collar/clasp pins, 60 settling frames,
gravity −9.81, quality 18, collision quality 5, mass .02, air damping 3;
tension/compression 40, shear 25, bending .4; damping 10/10/4; contact distance
.008 m; self-contact .003 m. Wind and other effectors are zero. Full settings
are reproducible in `strike_r18/cloth_r21.py`.

The sheet has a **fixed world-space rest shape**. Only sewn collar targets
are animated from the chest binding; the free sheet is not armature-deformed
before simulation. Raw solver output is baked directly, with no post-solve
painting, projection or smoothing to conceal intersections.

### Protected authorities

- Native guard: `art/lord/animation_review/overhead_r13/raised/Lord_R13_Overhead_Preparation.blend`.
  SHA256 `a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
  Initialize the guard here **before opening an edited candidate**. Do not
  initialize it on the trial or regenerate its profile to accept bad motion.
- Retained appearance source (motion rejected):
  `D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend`.
  R20 is not the current motion. Keep its materials, purple pants and stable
  R19 jacket; its cape was a rigidly transported settled mesh.
- Original fitted cape source: `art/lord/model_edits/r43/`.
- Human-authored coordination reference already inspected: CC0 KayKit Knight
  two-handed chop. It is a reference, not a direct compatible rig action.

## Remaining defect, measured and visually inspected

The six-phase sheet shows the cape draping down the back and reacting during
the forward bend. It no longer behaves as a rigid cape. It is **not finished**:
the right front/shoulder flap passes into the raised arm during recovery.
No complete GIF playback has been reviewed yet.

The native solver's sampled report is explicitly false for clearance. The
new reopened diagnostic includes Solidify and therefore gives different
triangle-pair counts than the raw single-sheet checks:

| Review frame | Actual object | Display triangle crossings | Cape region |
| --- | --- | ---: | --- |
| 190 (motion 130) | `Lord_Varangian_Bracer_R` | 10 | indices 1022, 1023, 1031, 1032 |
| 220 (motion 160) | `Male_Peasant_Arms` | 33 | right flap, indices 975–1037 subset |
| 220 (motion 160) | `Lord_Varangian_Bracer_R` | 95 | right flap, indices 1002–1033 subset |

**None of these affected vertices is pinned.** Exact index subsets and world
bounds are in `cape_arm_contacts.json`. This points to a free cloth collision
problem, rather than a sewn point forcibly dragging through the arm.

Current private colliders include the arms/legs, bracers, articulated armor
skirt, helmets, a closed deforming outer torso hull and closed actual sleeve
hulls. Original displayed meshes remain unchanged. Sleeve hulls use Blender
Geometry Nodes Convex Hull after skinning, with an 8 mm normal offset. Torso
envelope follows actual evaluated torso geometry at every native frame.

**Proposed next step, NOT implemented:** close the actual bracer collision
volumes and add narrowly selected closed upper-arm skin volumes if needed.
Use named upper-arm weights to select each side independently; never convex
hull the whole two-arm mesh into one large box or use a broad ellipsoid that
distorts the mantle. Inspect the crossing locations first. Re-simulate and
measure all phases. This is a hypothesis, not a promised fix.

## Important traps already found — do not repeat

1. R43 settled snapshot vertices are already in fitted world coordinates.
   R20's inherited rigid cape object transform lowered/rotated them into the
   body. **Use raw R43 mesh coordinates for the initial sheet**, not
   `world_mesh(old)` and not an inverse bind of R20's rigid transform.
2. Inverse armature/height deformation before Cloth altered free rest lengths
   and caused cloth to bunch upward around the neck. Freeze the world rest key;
   animate only collar targets. The Lord's piecewise height mapping is still
   needed for those bindings, not the free sheet.
3. Broad shoulder ellipsoids made the initial garment fit infeasible, with
   0.12–0.33 m displacements. Rejected; do not simply raise the fitting bound.
4. Full fine sheet plus overlapping undercoat/armor collision layers was too
   slow and unstable. Current coarse topology retains the fitted sheet/UVs.
5. A copied bake mesh can retain animated input shape keys. Clear those in the
   **independent derived display object** before building solver-output keys.
   Trial 9 does this; earlier trial 4 did not and is not a final candidate.
6. Historical hidden Cloth modifiers must be disabled; only the intended
   solver and explicitly enabled collision collection should run. Preserve
   native setup and raw capture separately from the frozen review scene.
7. Original native constraints, 83-bone rest rig and 40 finger poses are sealed.
   Do not bypass them to satisfy an impossible weapon target. Interpolate
   native controller channels directly; matrix decomposition introduced tiny
   illegal wrist/scale changes in an earlier test.
8. Stable R19 jacket removed a live Boolean which intermittently deleted the
   torso covering. Do not restore that per-frame Boolean. Check evaluated
   topology throughout the action, not just the first pose.

## Scripts and exact continuation procedure

All scripts below are under `art/lord/animation_review/strike_r18/`:

- `waist_strike_r21.py`: complete motion authoring.
- `repair_between_r21.py`: native fits at two fractional frames.
- `audit_r21.py`: reopened native guard, equipped contact, feet and topology.
  **Needs correction before cloth audit:** currently accepts only mode `cloth`
  and reads the root `cloth_report.json`, which belongs to an older failed
  experiment. Select the exact new trial folder/report and shift +60. The
  existing `verification_motion.json` is for pre-cloth R21, not trial 9.
- `cloth_r21.py`: fresh solver and direct bake; latest implemented mode `trial9`.
  Make a separate next trial directory. Do not overwrite trial 9 evidence.
- `cloth_contact_probe_r21.py`: completed new diagnostic; opens the review
  scene, tests actual Solidify cape against arms/bracers at selected frames.
- `render_r21.py`: frame sampling and full multi-angle material review.
  `sample:quarter,side,rear` is the inspected sheet input;
  `fast:quarter,side,rear` renders the **entire action every two frames** using
  Eevee, 300×400. Plain `quarter,side,rear` uses Cycles. Trial scene renders go
  into that scene's own folder. Do not reuse old images after changing scene.
- `preserve_r21.py`: compare original R20 meshes/UVs/weights, packed images,
  shader materials, rest rig/hierarchy and all source actions.
  **Not rerun after its last fix.** The existing root preservation report is
  false solely for the deliberately hidden old cape's static-transform
  comparison category. Script now explicitly scopes that difference, but a
  new pass must actually be run. Trial 9 has no preservation report yet.
- `inspect_cloth_r21.py`: older raw checkpoint renderer. Before using it with
  new collar-goal scenes, clear shape keys in that disposable inspector so it
  does not add input goals to already simulated coordinates. Do not clear keys
  in the saved native setup itself.
- `shoulder_arc_r21.py`: rejected diagnostics; not a complete approved action.

Headless hidden runner, from repo root:

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
./art/lord/animation_review/run_review.ps1 `
  -Scene 'D:/CodexArtBackups/lord-attack-r21/cloth_trial_9/Lord_R21_Cloth_Attack_REVIEW.blend' `
  -Script art/lord/animation_review/strike_r18/render_r21.py `
  -Mode 'fast:quarter,side,rear' -Tag lord-claude-review-unique
```

Runner uses Blender 4.4 at `C:/Program Files/Blender Foundation/Blender 4.4/blender.exe`,
CPU 2, hidden background process, 900-second bound. Logs go to
`art/varangian/_scratch/logs/<Tag>.log` and `.err`. Use unique tags; don't stop
other chats' Blender jobs. SciPy dependency for the motion fitter is isolated
at `D:/CodexArtDeps/scipy-1.15.3`. Bundled Python/Pillow are available through
`tools/animation.ps1` / the configured runtime. No desktop interaction needed.

## Checklist for Claude

1. Inspect trial 9 sheet and exact arm contact locations. Preserve checkpoints.
2. Correct the **native** cloth/arm collision setup in a separate trial and
   retain setup, raw capture, reports and deterministic display bake.
3. Reopen and verify the final baked cape matches raw output at every integer
   frame before thickness. Check all actual visible body/armor parts across
   the full action and fractional frames, including undercoat/waist/belt;
   the current sampled collider list does not establish that coverage.
4. Run the unchanged R13 native guard at quarter frames on the actual final
   shifted scene. Run semantic preservation; report the actual coverage and
   remaining contacts honestly. Covered historical outfit contacts are not
   proof of global clearance.
5. Render and inspect complete side, rear and quarter playback, including
   entry/recovery joins. Package GIFs at 15 fps with accurate duration and
   labelled contact sheets. Check production materials and purple pants.
6. Show the author a concise review of the complete action and cloak. Keep
   author review pending until they respond. No sprites/game deployment yet.
7. Record repeatable cloth/rest/collider lessons locally without calling
   numeric guard passes proof of natural motion.

At hand-off, no Lord Blender process matching these R21 recipes remained.
The last operation was a read-only collision probe and six-phase render;
no proposed closed-bracer/upper-arm change was applied. R21 scripts and local
review documents are untracked; no commit or broad staging was performed.
