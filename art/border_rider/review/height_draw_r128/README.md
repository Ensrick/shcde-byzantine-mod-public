# Border Rider high and low thrusts, R128

The author accepted the complete medium R127 review: “That's good enough, let's
see high and low now.” Its actual deeper draw is sufficient; the earlier 30 cm
marker no longer overrides this verdict. `../shoulder_draw_r127/approval.json`
records the exact shown source and video. Existing medium scenes remain intact.

These are complete high and low variants of that accepted body motion, not
isolated endpoint pictures. All original torso, pelvis, legs, shield arm, fists,
model surfaces and material networks stay unchanged. Only the original guarded
right-arm controls are fitted to the new shaft direction and reachable hand path.
Each action retains full preparation, delivery and recovery. High aims upward
near 14 degrees; low aims down near 13 degrees. Timing and actual measured travel
are recorded by each native build and fresh saved-motion audit.

Both variants play the complete 61 native pose keys at 20 fps (3 seconds), slowing
the entire motion consistently from the first 24 fps trial. The retiming step
freshly reopens and compares every pose curve and interpolation value; it does
not invent in-between poses or change guard bounds. The accepted medium stays at
its original 2.5-second timing.

The native clip's underlying human motion remains the Quaternius UAL1
`Punch_Cross` CC0 adaptation recorded in R127; this is not cavalry mocap.
The known accepted mounted seat and source body movement are preserved, rather
than replacing them with an unrelated library clip. Original native guard bounds
remain enabled. No translated/stretching joints or edits to fingers are permitted.

## Complete review outputs

- `../height_high_r128/high_complete_thrust_r128.mp4`
- `../height_low_r128/low_complete_thrust_r128.mp4`

Each shows the whole equipped action from the weapon side, front quarter and
game camera at native timing, repeated three times. The corresponding
`*_whole_cycle.jpg` sheets expose recovery and the loop seam. The round Chi-Rho
shield, actual horse-mounted R122 Mameluke case and sheathed bow are retained.
Each changed action gets a separate fresh cape simulation with wind/noise off,
plus a raw-cache/display-loop audit. Display cloth is a fitted blend of adjacent
native cycles; residual armor intersections are explicitly reported, not hidden
behind a successful bake. Final `review_manifest.json` records actual checks,
pixel/media hashes and self-review coverage. Author verdict remains pending.

## Height checks and preserved failures

The native anatomy, grip, speed and one-degree shaft-alignment checks retain
their original thresholds. Height classification uses a symmetric6cm hand
rise/fall plus at least12degrees shaft pitch throughout the action. The earlier
low-only14cm descent fixture belonged to an abandoned22degree target and is
explicitly superseded; it was not an author requirement. Actual travel is
reported in the saved audits. `INCIDENT.md` preserves the failed fit evidence
and this test-contract correction. `low_initial_seed.json` initializes the
continuous native grasp branch; it does not approve the fit. The high build
recipe and original verifier bytes are archived for their exact historical
hashes; these are historical byte snapshots, not standalone executable entry
points. The final low builder and current verifier are the reproduction route.

## Measured native actions

| Action | Preparation | Forward stroke | Hand height change | Shaft pitch | Duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| High | 28.81 cm | 79.21 cm | +8.49 cm | 13.39 to 14.84 degrees | 3.0 s |
| Low | 26.56 cm | 65.55 cm | -10.85 cm | -13.00 to -12.71 degrees | 3.0 s |

These are measured results, not ideal solver targets. Each native action passed
121 sampled arm/grip/contact checks and 3,965 protected body-pose comparisons.
Fitted cape/armor intersections remain a separate disclosed limitation.

## Reproduction from repository root

Restore the existing private licensed sources and R127 native checkpoint first.
Never include the raw Mameluke donor in a shareable package. All `.blend` and
large diagnostics live in ignored `_work` folders. The public scripts and receipts
describe their inputs; a compact receipt alone is not a substitute for those inputs.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/height_draw_r128.py -Tag height_high -ScriptArgs high
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/retime_height_draw_r128.py -Tag height_high_timing -ScriptArgs high
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/verify_height_draw_r128.py -Tag height_high_verify -ScriptArgs high
& art/border_rider/candidates/shared_mount/run_height_review_r128.ps1 -Height high -BowCaseDonor '<licensed local R40 Mameluke scene>'
py -3 art/border_rider/candidates/shared_mount/compose_height_draw_r128.py high
```

Repeat with `low` and distinct tags. Preserve the accepted R127 input; do not
overwrite it or dynamically assume a file named CURRENT certifies every action.
After rendering, inspect whole actions, preserve the real native samples and
record exact author verdict before exporting sprites or installing.

No runtime, native target-height routing, sprite banks, installed files, game
cadence or in-game acceptance changes are part of these 3D review candidates.
