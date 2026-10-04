# Vanguard javelin grip correction, R76

**Author rejected the shoulder motion:** only frame 57 looked close; earlier
poses twist the entire arm at the shoulder. The separate R77 candidate changes
the solving approach. R76's numeric checks did not establish natural motion.

R75 was rejected by the author: its throwing grip was underhand and needed a
180-degree turn. R76 is a separate complete-action candidate for visual review.
It is not exported or installed in the game.

## Scope and provenance

The frozen input is `../javelin_backswing_r75/vanguard_backstep_javelin_r75.blend`
(SHA256 `2887d5ffc9fad2e8cb8f72190d70425b4c9115caaede3a403d08bece3e1d89eb`).
The approved R69 outfit, all original fingers, shield arm, backward step,
hip/torso movement and action duration are preserved. Original motion reference:
CC0 Quaternius UAL2 `OverhandThrow`, inspected in the complete donor case at
`art/reference_workflow/cases/vanguard-javelin-r74-donor`. The generic clip does
not independently establish correct shield-and-javelin technique.

The original hand-local grip socket is turned 180 degrees about its Y axis,
which approximately follows the forearm in withdrawal. This reverses the
directed knuckle-row shaft channel while retaining the same shaft line through
the original fist. The entire upper arm, forearm and hand are solved together;
the fingers and mesh are not edited. The actual javelin points forward with the
same trajectory as R75. The release target retracts smoothly by up to 0.18 m,
with smaller feasible target projections recorded per frame. Recovery returns
the entire right arm to its initial pose.

The local arm solver retains a 25-degree calibrated wrist bound and an
8–135-degree elbow bend bound. The forearm axial-turn search bound is 90 degrees.
These are local recipe controls, not a clinical certification of natural motion.
`manifest.json` records the derived socket and actual shaft/polarity measurements.

## Checks and reproduction

Use headless Blender through `../victory_dig_r70/run.ps1`, two CPU threads:

1. Run `build.py` on the frozen R75 input.
2. Run `audit.py` and `check_render.py check` on the saved R76 blend.
3. Run `check_render.py quarter` and `check_render.py throw_side` for the complete
   action; `check_render.py grip 40 57` for throwing-hand close-ups.
4. Run bundled Python/Pillow with `compose.py gif quarter throw_side`.
   Each GIF covers the complete 2.4-second action in 48 frames at 50 ms.
5. Inspect every phase sheet and the hand close-ups before author review.

Fresh-file checks preserve 79 mesh signatures, 85 material signatures and 70
native bind bones. All 40 original finger poses remain fixed. There are 193
integer/midpoint held-weapon contact samples and 97 separate equipment/body
samples. Named surface checks found no intersections; they do not establish
continuous collision freedom or replace visual review. The loop closes exactly.
The separate reference rig still requires native-control migration on acceptance.

## Process correction

A shaft line and wrist-angle check can pass while the grip is upside down.
Record a directed grip frame, not only an origin and undirected pole axis. In
this case the candidate's hand-local channel X and Z axes are opposite those
of the rejected grip, while the weapon's world shaft axis stays unchanged.
This comparison is implemented in `build.py`; numerical polarity is not author
approval. Always show the original and corrected hand from matching cameras.
Do not enforce a 180-degree local wrist bend or alter fingers to satisfy a grip.

`probe.py`, `probe_polarity.py` and their diagnostic JSON files are exploratory
records from earlier attempts, not production entry points. Some load a prefix
of the evolving builder; their original output is historical evidence and is
not promised to be reproducible against the final builder. Use `build.py` for
the reproducible candidate.

Next: author reviews grip and complete throw. No other animation, game timing,
ammo logic, sprite atlas or installed files are changed by this candidate.
