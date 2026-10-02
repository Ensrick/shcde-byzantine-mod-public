# Hoplite author feedback, 2026-10-01

Author reports walk absent during slow formation movement, run feet cycling too
fast, overhead attack held at the end, jab too fast, and monotonous spear sounds.
This is a read-only diagnosis and recommendation; no runtime change or install.
Keep the approved body and previous animation approvals recorded. This feedback
concerns live playback/routing and sound, and does not reset those model approvals.

## Verified source causes

- `HoplitePlacement.TryReadRunFacing` gates on a live exact Hoplite, unfinished
  path and nonzero current speed, but does not distinguish fast solo travel from
  slow formation movement. `SpriteSwap` paints the private run for that gate.
- `HopliteRunSequence.CycleTicks=36` means a fixed 0.9-second cycle at 40 Hz.
  Phase comes from the global simulation tick, independent of ground displacement.
  Slowing this fixed number alone cannot fix a mismatch across movement speeds.
- Native Pikeman short jab variants play 2,3,4,4,3,2,1 at three ticks per entry:
  nominally 0.525 seconds. The overhead sequence repeats phase 8 six times:
  nominally 0.45 seconds in that pose. See `../../CARRIER_PIKEMAN.md`.
- Spear selection uses `(globalId + animationCounter) % samples.Length`.
  For a Pikeman/Hoplite the contact counter is always 3, so the same soldier
  chooses the same clip each time. This is deterministic, not per-contact variety.
- Pack builder uses four 0.4-second crops from four of six supplied spear WAVs.
  The installed DAT SHA matches the staged pack exactly:
  `e691a71563a79d782e7edb95d24f3141b6d499551f7f68ceb93439886b790ffd`.
  The reader hard-codes four clips; a larger bank needs a bounded variable-count
  reader and matching builder/check changes.

## Waveform evidence and limits

`audio_probe.py` reads all six three-second files and the installed four crops,
producing `audio_probe.json` and local `waveforms.png`. The six files are distinct
by SHA. Four source recordings show several separated bursts, while the other
two have a main early burst plus a tail. The existing crops contain a main burst
and in some cases secondary activity; waveform peaks alone cannot certify whether
that is another strike, ringing or scrape. Clip 3's onset is about 70 ms into the
crop and clip 4's about 80 ms, adding latency after the runtime contact event.
The old pack checker bounds levels/edges/onset, but does not test one audible hit.
No listening verdict or live formation trace was obtained during this diagnosis.

## Recommended next correction

1. Route walk/run from actual travel pace, advance feet with ground displacement,
   and switch on a compatible footfall. Slow formations should use the approved
   walk; fast travel uses a calibrated run. Do not change movement speed to fit art.
2. Resample jab anticipation for a less abrupt stroke and give the overhead
   repeated hold a recovery motion, while keeping native combat/hit timing.
   Use private visual frames when native repeated slots cannot express recovery.
3. Extract distinct complete hits from all six sources at envelope valleys,
   retain natural decay, use short edge fades and trim leading silence. Do not
   split each waveform oscillation. Review each candidate by listening before
   certifying it as one impact.
4. Pick one clip per contact with an independent shuffled bank or random selector
   that avoids immediate repeats per attacker. Keep existing event deduplication
   and native target pain/death sounds. Test variation, hit sync and crowd mix.

Runtime cadence and formation thresholds need live displacement evidence for
calibration. The diagnosis explains the reported behavior but does not certify a
fix. No game launch, gameplay timing mutation or deployment occurred.
