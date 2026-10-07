# Hoplite deep digging drive R23

**PROPOSED** focused motion study, 2.7 seconds at 60 fps. The author accepted
R22's general motion and requested a stronger shoulder/elbow push that sticks
the shovel deeper into the soil. R23 covers preparation, approach/contact,
deep drive, empty lift and recovery. Loaded scooping and a soil throw remain
outside this study. Installed digging/filling remains B4; R23 has no approved
shared-human animation bank.

The starting and ending pose is the approved R20 primed p14 checkpoint:
`../dig_r20/out/key/p14.blend`. `cycle.json` reads its frozen matrices from
`../../review/dig_motion_r21/protected_baseline_key.json`. Both complete
hand-to-shovel matrices, wide grip spacing, finger bases, shaft dimensions,
repaired sleeve geometry, rest bones and shield mount are preserved. Ordinary
clavicle and arm poses provide the stronger drive; the source-derived wrist
and elbow bounds remain fixed. The source and historical R22 files are retained.

The source tool/body stays still during preparation while the left clavicle
creates elbow room. Contact is at 0.82 seconds; deep drive is at 1.15 seconds.
The deep target uses tip `(0.20, -0.80, -0.12)`, shaft pitch 60 degrees, yaw
25 degrees and zero axial roll, with supporting body drop and left shoulder
movement. Recovery returns exactly to p14 at 2.7 seconds.

Reopened saved-scene measurements show the right elbow extends from 110.12 to
95.95 degrees during the final 14.50 cm descent. R22's final 6 cm descent
refolded it by 3.95 degrees. R23's source-to-deep right extension is 41.96
degrees, with a 19.01 cm wrist residual after subtracting torso carriage.
The evaluated iron blade reaches 12.584 cm below world ground height zero;
its tip center reaches 12 cm. These are geometric measurements, not an author
quality verdict.

`out/reopened_first.json` passes all 325 integer/half-frame samples. The checks
cover complete contacts, fingers, protected source mesh/rest fingerprints,
joint lengths/scales, planted feet, shield fixture and exact loop endpoints.
The independent 163-frame audit records maximum full-key contact error below
0.0007 mm and 0.00005 degrees, with finger-basis element error below 9e-8.

The same native-frame mesh selection finds zero right-arm/cuirass, right-arm/
shield and left-arm/shield crossings throughout. Left-arm/cuirass crossings
are absent on frames 36–117, covering contact and deep drive. Preparation and
recovery retain the source sleeve/skin seam: skin triangles 8, 202 and 203,
plus directly adjacent triangles 24 and 25. Most crossing pairs involve the
left sleeve. This scoped surface test and the kinematic passes do not certify
unobserved nesting, visual concealment or general anatomical quality. The
rendered views remain the appearance evidence.

Review media and receipts belong in `../../review/dig_deep_drive_r23/`.
Production frames use `out/review_final`; unobstructed arm diagnostics use
`out/diagnostic_final`; the matched R22 render uses
`out/comparison_final_r22`. The optional soil marker exists only in the
render process, with top at z=0 and bottom at z=-0.22; it is not saved into the
candidate asset. Diagnostic shield hiding also affects only that render.

Reproduce from the repository root using Blender 4.4. Python assembly requires
Pillow. Use a fresh output directory when changing a render recipe or candidate.

```powershell
blender --background --factory-startup art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 --python art/hoplite/actions/dig_deep_drive_r23/build_cycle.py -- --build
blender --background --factory-startup art/hoplite/actions/dig_deep_drive_r23/out/hoplite_deep_drive_r23.blend -t 2 --python-exit-code 1 --python art/hoplite/actions/dig_deep_drive_r23/validate_cycle.py -- --out out/reopened_first.json
blender --background --factory-startup art/hoplite/actions/dig_deep_drive_r23/out/hoplite_deep_drive_r23.blend -t 2 --python-exit-code 1 --python art/hoplite/actions/dig_deep_drive_r23/render_review.py -- --recipe-json art/hoplite/actions/dig_deep_drive_r23/cycle.json --out art/hoplite/actions/dig_deep_drive_r23/out/review_reproduce --step 4 --soil-preview
python art/hoplite/actions/dig_deep_drive_r23/assemble_review.py --input art/hoplite/actions/dig_deep_drive_r23/out/review_reproduce --out art/hoplite/actions/dig_deep_drive_r23/out/media_reproduce
```

The renderer uses `--recipe-json`; Blender/Cycles can misparse `--cycle` before
the Python script starts. Add `--diagnostic-hide-shield --views front34,right`
and a fresh output directory for unobstructed arm review. The assembly checks
the render/cycle hashes and decoded loop duration.

Read-only numerical receipts are `reference/r23_saved_motion_audit.json` and
`reference/r23_native_mesh_audit.json`. Their scripts can be rerun with the
approved p14 scene and saved R23 scene respectively. Author review precedes
animation promotion, shared-bank approval, sprite export and installation.
