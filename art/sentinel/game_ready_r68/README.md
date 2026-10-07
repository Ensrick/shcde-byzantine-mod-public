# Sentinel R68 dense melee playback candidate

The author rejected R67's native melee playback on 2026-10-07: both attacks
were choppy, the primary appeared to chop repeatedly, and the horizontal cut
was difficult to see. R51/R53's source-motion approvals still apply to their
original complete clips. They do not approve this export's playback.

R67's primary put a complete action into six poses and replayed those poses
through the Archer table `[1,2,3,4,5,6,6,6,5,4,3,2]`. Its alternate used six
poses at 100 ms each, compressing the approved 2.2-second action into 0.6 seconds
and jumping from 43% of source time to the ending guard. Coverage, mask, runtime
fixture and stats tests passed but did not establish adequate temporal sampling,
correct source-time direction or visual quality. The agent inspected static
temporal sheets without rejecting the visibly sparse playback. This was an
export/review failure; no replacement source animation is required.

This candidate samples the entire unchanged R51 chop into 64 frames over 1.6
seconds and R53 horizontal cut into 88 frames over 2.2 seconds. One pose per
40 Hz simulation update includes windup, strike, follow-through and recovery.
Eight intermediate guard frames (0.2 seconds) connect each action to the other;
the source guards differ by 15 degrees at the right forearm and 13.2 degrees
at the hand. Local transforms and fitted axe/shield mounts interpolate together.
Complete original strikes/recoveries remain unchanged. The private art clock
alternates complete chop/sweep actions and these guards; native image
holds and backward playback cannot restart or reverse it. Native damage,
combat counters, RNG, speed and kill audio remain unchanged. A canceled action
returns immediately to its native owning state. Pause/repaint does not advance
the clock; global-ID reuse, state re-entry and simulation rewind reset it.

`SentinelMeleeAnimation` is wired into the exact-tagged Sentinel sprite path and
its refresh pass. Seven existing 2048-slot shield banks remain in place. Dense
melee banks start at 14336, have 2048-slot strides, and reserve 1344 slots per
pattern. Without dense banks, the existing atlas remains usable. No native
image number is changed to a private atlas slot. R67 walking, 85% world size,
stats and kill-audio hooks are preserved. Candidate source is not installed;
a replacement deployment must retain the pinned installed Medium/Garrison
sources and repeat the compiled unrelated-method preservation check.

`render_review.ps1` renders four facings, Chi-Rho/red team, through the existing
Cycles/native-camera/mask/shadow path. Original source scenes and shared render
helpers are read-only. `review.py` obtains the actual order from a trace emitted
by the compiled runtime selector, applies one common ground-anchored crop and
the approved 85% display scale, and saves full-action and paired 40 fps GIFs.
GIF delays alternate 20/30 ms because the format uses centiseconds; aggregate
attack durations are exactly 1.6/2.2 seconds; the paired cycle including guard
transitions is 4.2 seconds. All phases have decoded inspection strips.

## Enforced checks and release status

- The compiled-selector harness exercises both melee AI states, all facings,
  all seven patterns, native ping-pong input, repaint/pause, cancellation,
  identity reuse, rewind, missing banks and unrelated states.
- `tools/check_animation_playback.py` requires full forward source coverage,
  approved duration, 40 timed source samples per second, correct returned slots and
  two complete paired cycles. Its regression suite rejects the R67 sparse,
  reversed and accelerated cases, wrong sources/slots and missing recovery.
- Render verification checks actual evaluated rig poses, mask alpha, visible
  team regions and unclipped pixels. Numerical checks do not grant approval.
- R67's historical installer now blocks new deployments of rejected playback;
  dry-run/build-only remain available for historical diagnostics.
- `release_preflight.ps1` recompiles the current selector and requires all
  eight facings in all seven dense banks, plus an explicit author's playback
  approval bound to the trace and reviewed-media hashes. It exits nonzero
  until those exist. Every replacement installer must call it before game
  mutation. The four-view review package cannot satisfy release coverage.

R68 is **pending author playback review**, not a FINAL export, release or live
game acceptance. The installed R67 receipt remains historical fact, with its
melee review now rejected. No game launch or installed-file mutation occurs.
