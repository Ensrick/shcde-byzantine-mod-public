# Border Rider native-cadence review

The carrier's two layers do **not** use the `x` sprite the same way. `GameMap`
requests the horse/lower `x` alternate during riding, while GM 194's upper
rider stays on the normal pose for that phase. `review_private_atlas.py` now
uses that real pairing. The generated, tracked
`review/private_sequence_ride.png` was regenerated from the unchanged source
PNGs. This is an offline reconstruction, not an in-game observation.

`py -3 art/border_rider/review_carrier_timing.py --block all` generates ignored
1:1 sheets and metrics in `_work/cadence/` without Blender or a game launch:

- Four ride sheets cover all eight facings and all 32 horse primary/alternate
  updates, always paired with the same-phase normal upper rider. The saddle
  join and bow/strap silhouette remain coherent in those sheets; actual
  movement speed and interpolation still require a live test.
- Sixteen asynchronous shot sheets sample seven draw/aim/release/recovery
  upper-body phases against eight standing-horse poses or eight moving gait
  poses, including horse `x` alternates. They deliberately do not line the
  phases up. Extreme independent horse/target facings are assessed separately
  in `TURN_AUDIT.md` and remain a live-QA issue.
- `idle_transition_metrics.json` follows the native 71-entry idle table,
  including the last requested phase 12 returning to phase 1. The loop is
  nearly seamless (mean native-pixel RGB change below 0.04 in all facings),
  but the head-lowering movement is concentrated in phases 13–16. The
  14→15 jump averages 5.42 against under 1.0 for phases 17–24.
- `standing_horse_transition_metrics.json` follows all 32 phases of the
  globally driven standing-shot horse, including 32→1. Its head rise is
  concentrated in phases 29–31 (30→31 average 8.72), while 32→1 is exactly
  still. This block is independent of the shot upper body, so both the
  lowering and rising pops can show while the Border Rider fires.

The gallop source and packed atlas are untouched. A horse-only timing repair
for idle and standing-shot is isolated under `candidates/idle_timing/`; it
must pass a native-size rerender and the full atlas checks before replacing
any staged frames. The action, melee-entry and death candidates have separate
owners and outputs so one improvement cannot silently overwrite another.
