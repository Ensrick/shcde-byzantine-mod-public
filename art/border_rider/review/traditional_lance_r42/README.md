# Border Rider — traditional palm-down thrust, R42

**R42 rejected for height:** the author asked to lower the whole weapon arm
and draw back from the hip. See [R43](../hip_thrust_r43/README.md). R42
remains unchanged as the raised-grip comparison.

Author correction: "we need palm down". R41's palm-up interpretation was
rejected. R42 retains the low thrust trajectory, torso/shoulder motion, timing
and recovery, while correcting the complete right-arm chain and grip.

The original forward shaft socket is restored. Fingers stay in their original
cupped shape; they wrap over the haft with the palm facing down. The elbow stays
below and outside the shoulder. No rider/horse/equipment mesh or material changes.
The shield stays on the left forearm and R40's reins stay draped at the saddle.

Review files:

- [Close three-quarter loop](border_rider_traditional_close_r42.gif)
- [Whole horse, weapon side](border_rider_traditional_side_r42.gif)
- [Game camera](border_rider_traditional_game_r42.gif)
- [Front loop](border_rider_traditional_front_r42.gif)
- [Close arm and grip proofs](grip_and_arm_r42.jpg)
- [Front and shield-hidden diagnostic proofs](front_and_unobstructed_arm_r42.jpg)
- [Rejected palm-up versus corrected palm-down](palm_up_down_r42.jpg)
- [All weapon-side phases](all_phases_side_r42.jpg)

This is a 1.8-second single-strike 3D review candidate, 36 Cycles frames at
50 ms per frame. It has not been exported or installed. Author review rejected
the grip height. Native carrier hit timing, carry transitions, all eight facings,
stowed-bow clearance and continuous collisions remain deferred as in R41.

## Scoped checks

73 pose samples at 25 ms, including the repeated endpoint. Every bone outside
the right clavicle subtree must match R41's body recipe within 3 μm. Both
upper-arm/forearm lengths remain within 4 μm of source lengths, original digit
local poses remain unchanged, and original mesh/material fingerprints must
remain unchanged within the build.

The palm/socket coincidence must be within 3 μm. Actual sampled lance contacts
with horse, source body outside the 12 cm grip region, and visible outfit must
all be zero. R40's actual rein/horse checks remain active. Seat and shield
contacts are recorded; forearm/shield support contacts are not automatically
certified as acceptable. The calibrated wrist swing is bounded below 15°,
finger-curl normal/up dot below -0.65, and elbow at least 10 cm below the palm
and 5 cm outside the shoulder. These are scoped diagnostics, not universal
anatomical limits; the complete action still requires visual review.

Process correction: the word "underhand" was interpreted too narrowly as a
palm-up grip. The author's explicit palm-down direction now has a pose gate and
close-up visual proof. Confirm the requested palm facing independently of the
attack height; lowering a thrust does not specify a supinated hand.

Final full-figure run: 73 sampled poses, maximum calibrated wrist swing 10.005°,
downward finger-curl normal/up dot at most -0.768, elbow at least 6.99 cm outside
the shoulder and 16.79 cm below the palm. All sampled lance/horse/body/outfit
contacts are zero. Original meshes/materials/finger poses and all bones outside
the right clavicle subtree passed their scoped preservation checks.

## Reproduce

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/traditional_lance_r42.py -ScriptArgs --arm-proof -Tag br_traditional_r42_arm
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/traditional_lance_r42.py -Tag br_traditional_r42_full
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/detail_traditional_r42.py -Tag br_traditional_r42_detail
python art/border_rider/candidates/shared_mount/compose_traditional_r42.py
```

Packaging uses the project's external Python/Pillow runtime, not Blender Python.
`--solve-only` provides pose diagnostics; `--probe` gives six whole-figure keys.
Source/provenance remain those of R41, with no new assets or human motion clips.
This is a bounded correction of the existing candidate, not a new motion-capture
or historically certified attack. See `manifest.json` and `detail_manifest.json`
for recorded inputs and sampled results.
