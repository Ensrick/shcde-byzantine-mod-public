# Independent full captured-static arm-fit audit

This audit owns only this directory and
`D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit`. It does not change the arm
fit, earlier R37/R36 drivers, source authorities or model recipes. Headless
Blender only; no scene save, Cloth solve, source recapture, rendering or game.

The exact candidate is
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend`,
SHA256 `33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
Its actual build/recipe freeze bind the plan at
`D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/local_plan_v4/PLAN.json`,
SHA256 `1fb1fe540d4639f7529472be01e1424fa49948aeede7b5ee0d3141839e9acfc4`.
The earlier verbal `local_plan_v2_final` name was not used; paths and hashes
were resolved from the actual frozen v2 builder rather than guessed.

Exactly four original meshes have allowed raw coordinate changes:

| Original object | Vertices | Editable IDs | Protected complement | Hard displacement cap |
|---|---:|---:|---:|---:|
| Lord_R30_Proximal_Shoulder_Underlay_l | 140 | 36 | 104 | 25 mm |
| Lord_R30_Proximal_Shoulder_Underlay_r | 140 | 36 | 104 | 25 mm |
| Lord_R32_Elbow_Underlay_l | 297 | 64 | 233 | 15 mm |
| Lord_R32_Elbow_Underlay_r | 320 | 103 | 217 | 15 mm |

The actual saved float32 coordinates must equal every prescribed `to` value
exactly, with unique in-range edit IDs, finite nonempty displacements and the
hard caps enforced. Declared protected IDs must be the exact complement. The
audit reconstructs original coordinates by replacing only these edit IDs with
their frozen `from` values, then requires the SHA256 of the **entire** original
float32 buffer to equal the immutable R34 authority. This verifies original
`from` values and protected coordinates together; the plan is not allowed to
invent a new source or exempt other coordinates.

Only after those checks does the audit restore those four original coordinate
subsets in disposable memory. All topology, UVs, weights, bindings, modifiers,
rigs, actions, materials and other fields stay untouched. This whitelist
projection lets the unchanged complete original typed collectors compare the
rest of the scene to the pre-existing R34 `source_state.json` and
`source_compact_controls.json`. There are no added-ID or blanket field
exclusions. All 39 original ID inventories must match before collection.

The complete native and supplemental typed digests must equal the frozen
original source digests. No original source is reopened or recaptured for that
comparison. The saved candidate is reopened at the end and its real edited
coordinate buffers are verified again. Source/candidate/plan/build bytes are
hashed before and after; none is saved or rewritten by the audit.

The disposable restoration is **audit-only**. It is not a fitted display layer,
native-motion filter, visible candidate or source for cape physics. Root's
actual arm-v2 model and its separate 241-phase protected-motion/coverage proof
remain the correct production inputs. The full static check does not establish
surface coverage, collision freedom, natural drape, author acceptance, other
motions or every conceivable Blender property. The precise original collector
schema remains documented in R36 `attachment_review/STATIC_PREPARATION.md`.

Frozen driver and dependencies are listed in `FREEZE.json`. Run exactly one
headless job with two threads, a new external output directory and a 240-second
external cap:

```powershell
& ./art/shared_gear/run_blender.ps1 -Script art/lord/varangian_base/cape_arms_r38/full_static_audit/audit.py -Blend C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend -Tag lord-r38-arm-v2-full-static-v1 -TimeoutSec 240 -ScriptArgs @('--out','D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1')
```

The driver has a 220-second internal inter-stage budget. All expensive stages
write durable category-digest receipts; timeout or mismatch is INCOMPLETE or
REJECT, never a manufactured pass. It does not copy the large source state or
create backups, GIFs or screenshots.

## Completed actual saved check

The frozen headless job exited 0 in 150.641 seconds. Both complete captured
original typed digests matched their original authorities after only the four
verified coordinate subsets were restored in disposable memory. The real
saved edited model was reopened and reverified before exit; candidate, source,
plan, recipe and authority bytes stayed unchanged. All 39 original ID
inventories were exact. Maximum actual raw displacements were 16.646/18.597 mm
at the left/right shoulder underlays and 8.266/12.202 mm at the left/right elbow
underlays, within their 25/15 mm caps.

Actual receipt:
`D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1/STATIC_AUDIT.json`,
SHA256 `38f712d2b93c365e94b601d29d1192ff2d9cc4a12a0e80ca07521c20ca2e6dc1`.
The exact saved coordinate exceptions are separately recorded in
`ACTUAL_SAVED_COORDINATE_EXCEPTIONS.json`, SHA256
`7b5f8d29723d92acc8e7657f444cb9786e5f32d6bac33ebd220fc0fd77847520`.
`RESULTS.json` binds the completed receipts and frozen input hashes.

The verdict is **full captured original static preservation except four exact
allowed coordinate subsets**. It is not blanket model, motion, surface
coverage, collision, cape or author approval. The arm owner's separate full
241-phase protection/coverage and root's complete media review remain needed.
