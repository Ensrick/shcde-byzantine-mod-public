# R37 separated air-only control

After the failed combined internal-damping control, the root stopped only its
owned PID 60716. `dispatch_damped_v1/CONTROLLED_STOP.json` records the controlled
stop at 2026-10-13 05:06:53 UTC, the actual 390-frame checkpoint, evidence and
preservation of the separate air-only job. This diagnosis task did not stop or
launch either native job. The failed source/checkpoint/profile remains retained.

The root's new air-only profile uses **air damping 1→1.5**, otherwise retaining
baseline damping 3/0.1, mass, stiffness, headwind 2, original rest/grid/pins and
collision controls. This is slightly stronger than the diagnosis's proposed
1.25 probe, and remains an uncalibrated native-control experiment. It is not
the failed combined-damping profile.

Exact external native root:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r37/air_drag_v1`.
Builder SHA256:
`97333a59c140fc32439113a0941a1bdfde7aacf4fabceac0cb1a9b72aa528a93`.
The separately created `measure_air_checkpoint.py` checks this signature,
the actual reported 1.5/3/0.1 controls, exact source/input/pin binding, actual
fixed triangles and a before/in-memory/after stable checkpoint read. Frozen
final consumer `944262a3...` and `measure_bounce.py` remain unchanged.

## First complete actual 0–120 cycle, checkpoint 210

| Hem descriptor | R36 | Air-only 1.5 |
| --- | ---: | ---: |
| Median vertical peak-to-peak | 67.2 mm | 84.4 mm |
| Median fore/aft peak-to-peak | 96.6 mm | 91.4 mm |
| Analysis-only detrended vertical | 60.8 mm | 63.9 mm |
| Analysis-only detrended fore/aft | 87.7 mm | 82.5 mm |
| Vertical p95 speed | 0.2546 m/s | 0.2370 m/s |
| Fore/aft p95 speed | 0.2875 m/s | 0.2614 m/s |
| Separate maximum wrap gap | 199.445 mm | 129.076 mm |
| Separate RMS wrap gap | 58.360 mm | 71.304 mm |

This includes initial settling. Slower interior speed and reduced fore/aft
travel are promising measured signs, but vertical excursion still increases,
and a smaller maximum boundary gap accompanies a worse RMS gap. Neither the
weight correction nor loop quality is established. Compare later full cycles
before deciding on complete saved/contact/visual review. No raw samples are
filtered or edited; the detrend is a diagnosis-only descriptor.

External receipt:
`D:/CodexArtWork/Lord_Cloak_Weight_R37/diagnosis_v1/provisional_air/PROVISIONAL_FRAME_0210.json`,
SHA256 `17ae999064e57aea27c7802578bb4b02df4399415d864a5c312b3ca403116380`.

The running-control reader never writes raw data or a Blender file, runs a
Blender job, or claims saved, settled, geometry-contact or author acceptance.

## Second complete actual 120–240 cycle, checkpoint 270

Hem vertical travel is 84.3 mm versus baseline69.3 (+21.8%); fore/aft travel
100.6 versus96.9 (+3.8%). Lower vertical p95 speed/acceleration decline12.0%/
10.7%; hem vertical speed/acceleration decline10.7%/16.5%. Hem fore/aft
acceleration falls15.9% but speed rises3.0%. Shoulder acceleration increases
about1.6–1.9×. The result is mixed: less abrupt lower movement, but travel is
not yet smaller and the upper region requires visual inspection.

Separate wrap115.449/43.097 mm is worse than baseline59.962/23.767 mm at the
same cycle. This is not a loop pass or final weight/drape acceptance.

External receipt `provisional_air/PROVISIONAL_FRAME_0270.json`, SHA256
`aac7cf4dab1c9db8a03b11e1d45578dc6e9827efdc52d8632ab8f11e68bd8291`.

## Fourth complete actual 360–480 cycle, checkpoint 540

The early lower-speed signs do not persist. In actual world space, lower median
vertical excursion becomes187.1 mm versus103.8 baseline (1.80×), and hem189.9
versus116.9 (1.62×). Hem centroid excursion is189.9 versus95.9 mm (1.98×).
World material-point p95 vertical speed increases13%, and acceleration1.86×.
Torso-relative hem excursion is222.7 versus82.1 mm (2.71×); analysis-only
detrended vertical travel remains113.6 versus70.5 mm (1.61×).

Separate wrap becomes356.527/133.594 mm, versusbaseline122.313/35.625 at the
matched cycle. These observations support rejecting the air1.5 control for the
current requirement rather than promoting it. Both world and relative views
are worse; this is not solely a relative inertial-lag artifact. The root owns
the running native job and any subsequent stop or dispatch.

Stable evidence at actual540:

- `provisional_air_world/WORLD_FRAME_0540.json`: SHA256 `b21357f3b501d697410dd86cb82117cf34fb864ac00a5cd02c8623745d84684e`.
- `provisional_air/PROVISIONAL_FRAME_0540.json`: SHA256 `3e22305e5a3791fa8505e5d141d75a3449952e2e02f40327f55a95d10f2a4cc3`.

The fresh world supplement and body's forcing are documented in
[WORLD_AND_RELATIVE.md](WORLD_AND_RELATIVE.md). Historical refinement/count
effects require [DENSE18_REFERENCE.md](DENSE18_REFERENCE.md), rather than
assuming these native scalar controls are mesh-independent.
