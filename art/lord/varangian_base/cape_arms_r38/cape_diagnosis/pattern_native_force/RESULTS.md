# Completed mass-only comparison: mixed outcome

Both genuine native records contain601 samples at the same clock. Static
warmup0..120, early carry120..240 and final480..600 are compared separately.
The mass4 profile changes only vertex mass relative to the baseline profile;
source actor record, flat-pattern input, eight targets, prescribed/actual
oriented connectivity, clock, wind, rest and other captured material controls
match. Native files and protected sources remain unchanged after reading.

The mass4 raw SHA is37f6a074280a7e5defbe6e4663853af9e46f230e1b878f9b1875e79ca2c71b88.
The baseline raw SHA is48b03c3a6d20a8e0f4c1fd156aa05fbc37fbdc4486b2429dcd151dd1d2797969.
This is raw/profile/captured-actor-record proof, not an independent saved
whole-actor/material/collision audit or visual weight verdict.

## Measured effects

The mass trial increases settling in the actual static warmup. Front-flap
centroid vertical change is−43.779mm versus−28.823mm baseline; the shoulder-band
change is−67.492mm versus−50.998mm. These are cloth displacement descriptors,
not proof that the resulting folds look correct or clear the armor.

| Actual final480..600 descriptor |Baseline|Mass4|
| --- | ---: | ---: |
| Front-flap spine-relative median vertical excursion |38.889mm|10.283mm|
| Shoulder-band spine-relative median vertical excursion |27.442mm|7.954mm|
| Lower-panel spine-relative median vertical excursion |31.231mm|24.452mm|
| Hem spine-relative median vertical excursion |42.129mm|41.701mm|
| Hem spine-relative median fore/aft excursion |98.642mm|136.593mm|
| Hem fore/aft centroid net drift |−7.743mm|+13.690mm|
| Hem world median vertical excursion |94.804mm|101.771mm|
| Hem world p95 vertical acceleration |5.756m/s²|7.433m/s²|
| Median interior-hinge temporal angle range |7.502°|9.515°|
| p95 interior-hinge temporal angle range |48.157°|44.215°|
| Absolute edge-strain p99 |0.2773%|0.3578%|
| Absolute edge-strain maximum |4.6158%|7.0986%|
| Actual endpoint maximum / RMS |49.698/7.709mm|45.138/10.153mm|

The upper cloth follows the actor more steadily and median fold evolution
increases. However hem fore/aft travel increases38.5%, with a changed drift,
world vertical travel increases7.3%, and acceleration increases29.1%. Boundary
maximum decreases while RMS worsens. Thus neither reduced overall bounce nor
improved overall convergence follows from these numbers. The12/4mm loop limits
remain unmet. No raw motion was filtered or seam closed.

## Force interpretation and explicit correction

See `MECHANICS.md` for the verified Blender4.4 source path. Vertex Mass is
directly assigned per vertex; it is not total garment mass. Default/Cotton0.3,
Silk0.15 and Leather0.4 are actual implementation references, not a reason to
replace this entire profile. Our aggregate2.6825 or10.73 values are tuning
bookkeeping, not measured garment kilos.

Scene gravity is intentionally scaled0.001. The preliminary direct comparison
with unconverted wind was incomplete: cloth's effector-point path divides
wind by sceneFPS60 before applying0.02 area pressure. The unused legacy250
effector-wind-scale field does not multiply this force. Actual saved ArmV2 and
R34 have gravity enabled,−9.81,60fps/base1 and frame-map100/100; the settings-only
headless read advanced no frames or simulation and saved nothing.

An analysis-only evaluation of the primary wind-pressure formula on actual
final geometry estimates maximum net wind/gravity ratio1.882% for baseline and
0.467% for mass4. Maximum upward pressure is only0.0000836 versus0.026315 nominal
summed gravity baseline. This assumes the builder's constant plane field with
falloff1/flow0. No actual solver-substep field/force/velocity was recorded, so
this remains a force-path estimate. It does not support the earlier suggestion
that wind was stronger than gravity or by itself held the shelf up.

The useful mass hypothesis is instead stronger loading relative to fixed air
viscosity and elastic crease forces. Its predicted isolated force-balance speed
increases fourfold; observed static settling increases as well. Actual whole
garment motion shows why that scalar argument alone cannot establish natural
weight or softness. Friction scaling, self contact, body-supported cloth and
notches still require separate contact/pixel examination.

## Immutable receipts

External bank:
`D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis/pattern_native_force`.

- `PRIMARY_FORCE_UNITS.json` SHA
  `7a15b41ff2878e4e7cbaec38980ed2826df935ac01eb7a48c16e4a76c58e69dd`.
- `BASELINE_RAW_METRICS.json` SHA
  `7852e9a4ad8ca3489c02df0b98725a61e86c11290503b0295f84c12f4c30c0b4`.
- `MASS4_COMPARISON.json` SHA
  `2268ea2d8113572aeaac0969d7d1314813825e953bc2114cbee5a17afe0cafb8`.
- `SCENE_GRAVITY_FLAGS.json` records the actual source flags and unchanged bytes.

The root owns visual/contact review and promotion. This diagnosis performed
one approved headless settings read, no native solves, no source/scene/raw
writes, no game/desktop work and no frozen-old-report changes. The hypothesis
and numerical results do not close the cloak issue.
