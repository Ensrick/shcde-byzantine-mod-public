# Hoplite melee recovery revision R3

The author rejected the installed single attacks as stiff and slow, especially
the return after a strike and the overhand elbow lift. Latest direction: retain
low/high/overhand variety and smooth motion; try two clearer, longer pokes with
a quick overhead. This candidate changes melee choreography only.

The installed R2 scene is the preservation baseline. Nine new actions retain its
look, finger poses, skeleton, scales, equipment mounts and all existing actions.
The double pokes use angular-distance pacing through the approved pose paths,
with a full withdrawal between contacts and no resting guard hold. The overhead
uses a compact raise and a direct return without retracing the raised preparation, with the hand kept
in the calibrated forearm frame. The feet remain planted through that return.

Proposed timing at 40 updates/second:

| Motion | Updates | Visible contacts |
|---|---:|---|
| Low double poke | 45 | 9, 30 |
| Quick overhead | 21 | 9 |
| High double poke | 45 | 9, 30 |
| Quick overhead | 21 | 9 |

The full proposed cycle retains the native 132-update / 3.3-second length.
Playback would span paired native 21+45 passes instead of treating each pass as
one slow single stab. Native damage/state/counter/delay logic stays protected.
That route and the additional overhead impact sound are **not implemented**.
State 107 building attacks remain separate and retain installed behavior.

Run `build.py` headlessly in Blender 4.4, then reopen with `audit.py` (explicit action slots and an authored-pose comparison). Render the
complaint-specific overhead stills first (`render.py -- --still --variant
overhand` and `--still --before --variant overhand`), inspect them, then render
the clips for each pitch. `compose.py` decodes the GIFs and checks their complete
3.3-second timing and nonempty, unclipped render bounds.

Saved-file preservation and sampled anatomical/contact numbers are in
`audit.json`. They do not certify natural acting or swept collisions. Author
review governs approval. No sprite atlas export or live installation occurs in
this revision.

A strictly descending elbow constraint was rejected in visual review: it spread
the arm outward and swept the weapon. The final return retains a small initial
follow-through lift, then descends without the old second lift. The audit records
that rise rather than presenting a zero-motion constraint as natural acting.
