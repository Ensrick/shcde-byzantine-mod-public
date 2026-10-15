# R42 continuous arm-controls proposal

Owned scope: this new `motion_smoothing` directory and the private
`D:/CodexArtWork/Lord_Greeting_R42/smoothing_r1` output only. No Blender process,
scene save, geometry/material/rig/constraint change, source-body/digit edit,
production-helper edit, game launch or deployment was performed here.

The frozen V3 fit has433 actual rows but solves each separately, with only an
`.018 * (controls - previous)` residual. The final row is overwritten with the
first controls. Its37.595-degree closing step occurs with essentially stationary
targets. Other redundant branch switches are retained in the original source.

The selected **offline numerical proposal** is `global_v2/CONTROLS.json`:

- Path: `D:/CodexArtWork/Lord_Greeting_R42/smoothing_r1/global_v2/CONTROLS.json`
- SHA256: `1e2c48194369d7566d4069173274899d27296b4a548c630c349fc21d4d26f339`
- Report: sibling `REPORT.json`, SHA256
  `cf1a2af8097ae1040a28ad87b9e7ae747810dbf46fd07fa6083dcb177c790e53`.

Consumer contract: require schema `lord_r42_offline_continuous_controls/1`,
frames exactly0..432, finite433-by12 controls in radians, and `params` exactly
equal to the original `NATIVE_ARM_MODEL.json` order. Every scalar remains within
the original native bounds with the fitter's original1e-7 interior margin.
Rows0,1,431,432 are exactly equal to original `FIT_ROWS.json` row0. Replay these
12 controls only; keep V3's actual human library body micromotion and all40
source-derived finger channels unchanged. Preserve source/model/native guards.
Hash the proposal as an explicit dependency of any new native consumer.

The method initializes all433 rows using a convex Gaussian scalar-control
window and a quintic endpoint return. A single globally coupled damped
Gauss-Newton objective then refits every recorded wrist, signed palm-normal and
elbow-guide target together with velocity/acceleration regularization. Projected
literal bounds and fixed endpoint pairs apply during each trial. There is no
frame-independent solve, angle unwrapping, extra joint or limit widening.
The selected18-iteration proposal took1.235 seconds offline; it is not a native
animation or a claimed anatomical solution.

Compared with the same original FK and targets:

| Diagnostic | Original | Proposal |
|---|---:|---:|
| Largest scalar step, degrees/frame |37.595|3.901|
| Largest scalar acceleration, degrees/frame² |37.538|0.327|
| Left maximum wrist error, rig-local mm |24.188|23.767|
| Right maximum wrist error, rig-local mm |12.182|12.256|
| Left maximum signed-palm target error, degrees |51.815|51.699|
| Right maximum signed-palm target error, degrees |41.205|40.023|

The existing targets already have substantial orientation/elbow residuals.
These numbers do not certify pose quality, surface clearance, native RNA
roundtrip preservation, continuous/half-frame motion, feet, cloth or author
approval. The actual source arm object's world scale is separate; distance
metrics here are explicitly in the recorded rig coordinate frame.

Reproduce from the repository with bundled Python:

```powershell
python art/lord/varangian_base/remaining_actions_r39/greeting_r42/motion_smoothing/smooth_trajectory.py --source D:/CodexArtWork/Lord_Greeting_R42/actor_v3 --out FRESH_OWNED_OUTPUT --sigma 6 --endpoint-frames 36 --iterations 18 --velocity 12 --acceleration 120
```

The script verifies its batched FK against the actual original
`native_arms.CoupledArms.fk`, hashes its inputs before/after, and writes full
per-frame residuals and optimization history. Old convex/stronger diagnostic
alternatives are retained in the same private bank; only `global_v2` is selected.
The native builder owner must still materialize a separate candidate, run the
unchanged source/hand/clavicle/geometry/motion/save guards, and produce the complete
multi-angle body review before a fresh action-specific cloth solve.
