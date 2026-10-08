# Hoplite R31: lower working start and buried finish

**PROPOSED STATIC PAIR — AUTHOR PENDING.** Review the pair before
any intermediates. No approved new hold, endpoint, motion, full bank, lift,
toss, recovery, export or installation. B4 is unchanged; U-HOP-02 remains open.

The author corrected R30's high support hand, excessive slide and high shovel
start that requires too much forward lean. [FAILURE_REVIEW.md](FAILURE_REVIEW.md)
records the exact feedback and retained failed baseline.

Protected reference remains [p14.blend](../dig_r20/out/key/p14.blend), SHA-256
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
It is the historical approved pose and anatomical/contact/asset calibration.
The latest instruction permits separate lower working poses; the new proposed
start does not need to reproduce p14's pose. The protected file stays unchanged.

Set LH at the actual measured shaft middle in the new start, then keep that
station constant if feasible. Preserve the source palm/radial orientation and
all fingers; RH retains its original complete contact and shaft station.
Travel is measured from the revised start, not from p14's historical LH station.

Selected start: `out/start_probe.blend`, SHA-256
`c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f`.
Selected finish: `out/probe_finish_constant.blend`, SHA-256
`7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06`.
Both use LH calibration offset 0.255 m: measured grasp station about 0.52327 m
versus wooden-shaft midpoint 0.525 m. The independently measured grasp station
is 0.523274 m; pair travel is 0.268 micrometres, native roundoff around zero.

| Local style target | Independently checked static pair |
| --- | --- |
| LH travel across the pair | 0.268 micrometres of roundoff; target prefers 0 and caps relative travel at 6 cm. |
| Shovel placement | Start tip Z = 0.18 m; finish = -0.06 m, within the 0.20 / -0.06 m targets. |
| Shaft slant | Start pitch 47.010 degrees, yaw 15, roll 0; finish pitch 48, yaw 15, roll -10. |
| Forward lean | 0 additional degrees in both poses; p14's existing lean is not zero. |
| Body support | Hip drop 12 cm at start and 22 cm at finish; fitter knees L/R are 62.43/73.63 then 82.96/93.35 degrees. |

These are declared style targets, not expanded physical anatomy bounds.
Coordinated body/shoulder/head/elbow placement and a lower rigid shovel are
allowed. Original arm/knee caps, palms/radial offsets, fingers, source assets,
rests, lengths/scales, planted feet and back-shield mount remain protected.
The lower hold trades forward lean and hand travel for preloaded knees and a
deeper finish. A shallow drop is not promised. Hip/ankle cones, balance and
full-body collision freedom are not certified by source calibration or a fit.

Independent `out/inspect_pair_independent.json` passes with no failures, SHA-256
`34347f7732c84445fc8b36fc765eb649c539cbf40bc33a11f4d4e5c301d3db5b`.
All four actual combined skin+sleeve/cuirass/shield pairs are clear in both poses.
Protected contacts/fingers/assets/rests/lengths/feet/back-shield mount pass their
scope. Actual torso angle is 28.908701 degrees in both, versus old R30/R29 finish
37.050008 degrees. Start LH supination reserve is only 0.050382 degrees below
the unchanged upper bound: future interpolation must guard it explicitly.
The finish right elbow is about 35 degrees flexed with a down-facing pole.
The first start screen (tip 0.20 m
at original XY) failed 48 bounded cases before tool repositioning produced the
selected start. The 4 cm-travel finish remains in `out/probe_finish.*`, unchosen.
All eight right/front34/left/game images were reviewed in
[static_pixel_review.md](../../review/dig_pose_r31/static_pixel_review.md).
Grips, cuffs and shield look coherent, but the start elbow is farther forward,
the crouch is deeper and the finish does not visibly demonstrate near-lockout.
Those are author pose choices; no intermediates or forceful shove are proven.
Portable evidence in that review folder is `saved_pair_checks.json`,
`contact_workspace_audit.json`, `start_fit_receipt.json`, `finish_fit_receipt.json`
and `manifest.json`. The original case target contract remains unchanged.

Reopen the pair read-only from the repository root with headless Blender 4.4.
Use a new `--out` path; the inspector refuses to overwrite an existing receipt:

```text
blender -b -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_pose_r31/reference/inspect_static_pair.py -- --case art/hoplite/actions/dig_pose_r31/case.json --start art/hoplite/actions/dig_pose_r31/out/start_probe.blend --start-params art/hoplite/actions/dig_pose_r31/out/start_probe.json --finish art/hoplite/actions/dig_pose_r31/out/probe_finish_constant.blend --finish-params art/hoplite/actions/dig_pose_r31/out/probe_finish_constant.json --out art/hoplite/actions/dig_pose_r31/out/inspect_pair_reproduction_NEW.json
```

No scene is saved by this rerun. Static checks and selected pixels do not approve
a path, complete anatomy, full digging action or installation.
