# Border Rider — hip-level lance thrust, R43

**REJECTED: unnatural elbow/shoulder/wrist orientation.** Attack work is paused.
Its collision passes did not check axial wrist twist or the correct elbow hinge.
See [R44 arm controls](../arm_controls_r44/README.md). Retain R43 as a negative
fixture; do not export/install it.

Latest direction: **"His arm is raised, lower it and bring it back for a thrust
from the hip."** The earlier palm-down direction still applies. R42 is rejected
for its raised grip; it is a preservation checkpoint, not an approved attack.

R43 changes the connected right shoulder/elbow/wrist chain and rigid haft fit.
The grip is 32 cm lower than R42, beside the belt, and draws 10 cm behind the
ready hold before moving 40 cm forward into the strike. Its height rises only
3 cm during extension. The palm remains downward; the original fist, finger
local transforms, arm lengths and palm center are preserved. The fitted shaft
axis rotates 45 degrees about hand-local X without reshaping the fist.

Torso/seat/legs, left-arm shield hold, horse, textures and R40 saddle-draped reins
are protected. No reins target the palms. The body recipe is a preservation
baseline, not a certified human motion reference. Published mounted low guards
in Fiore provide pose context; they do not certify this timing or Byzantine use.
No suitable mounted spear attack exists in the inspected Quaternius Standard
inventory. Source assets and their recorded provenance remain unchanged.

## Review

- [Close three-quarter loop](border_rider_hip_thrust_close_r43.gif)
- [Full horse, weapon-side loop](border_rider_hip_thrust_side_r43.gif)
- [Game-angle loop](border_rider_hip_thrust_game_r43.gif)
- [Front loop](border_rider_hip_thrust_front_r43.gif)
- [True side and three-quarter arm proofs](grip_and_arm_r43.jpg)
- [Front and shield-hidden diagnostic](front_and_unobstructed_arm_r43.jpg)
- [Matched R42 high-grip / R43 hip-grip comparison](high_vs_hip_r43.jpg)
- [Every rendered weapon-side phase](all_phases_side_r43.jpg)

Author review **pending**. Separate 1.8-second single-strike 3D candidate, not
exported or installed. Native two-hit timing/routing, upright-carry transitions,
all eight facings, stowed-bow clearance and continuous collision proof remain
outside this correction. Close wrist anatomy still needs the author's review;
the legacy wrist-swing diagnostic is not a universal anatomical limit.

## Implemented checks

73 pose/contact samples at 25 ms, 36 render phases at 50 ms, repeated endpoint
for exact pose closure. The right arm is solved as a connected chain; upper-arm
and forearm lengths must remain within 4 micrometres of their source lengths.
Original digit local matrices and original mesh/material fingerprints must be
unchanged. All bones outside the right-clavicle subtree match R41's preserved
body recipe within 3 micrometres.

The palm center and shaft grip must coincide within 3 micrometres. Actual sampled
lance/horse, source-body outside a 12 cm grip neighborhood, and visible outfit
triangle contacts must be zero. The shaft axis must stay at least 7.5 cm from
the wrist joint; this checks the haft line, not a full hand-surface clearance.
R40 checks the actual rein mesh against the horse and both palm centers. Seat
and shield contacts are recorded; intended shield/forearm contact is not an
automatic quality verdict.

Complaint-specific bounds: grip no more than 15 cm above the pelvis through the
action; upper arm within 45 degrees of downward in ready/wind-up, 75 degrees
in extension/recovery; elbow outside the shoulder by at least 1 cm. Calibrated
wrist swing below 40 degrees and curled-finger normal/up dot below -0.65.
These scoped pose checks supplement the actual Cycles images, not replace them.

## Reproduce

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/hip_thrust_r43.py -ScriptArgs --arm-proof -Tag br_hip_r43_arm
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/detail_hip_r43.py -Tag br_hip_r43_full
python art/border_rider/candidates/shared_mount/compose_hip_r43.py
```

One headless Blender process at a time. The detail script renders all three
full-horse cameras plus the close loop/front/shield-hidden proofs in one run.
Packaging uses external Python/Pillow. `--solve-only` supplies pose diagnostics;
`--probe` renders six keys. Fixed socket/roll/pole values reproduce the reviewed
fitting rather than resampling an optimization on every render. Frozen input
hashes and actual check rows are in `manifest.json` / `detail_manifest.json`.

Final full-loop measurements: 73 contact samples, maximum legacy wrist swing 39.041 degrees, grip 8.77–11.77 cm above pelvis, shaft-axis/wrist gap at least 8.77 cm, elbow at least 4.02 cm outward. All sampled lance/horse/body/outfit contacts are zero. Protected body/digit/mesh/material checks and exact loop closure passed.
