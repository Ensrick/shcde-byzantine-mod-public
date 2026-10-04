# Vanguard accelerating javelin throw, R83

Request: “Good, we need the throw to accelerate as he throws.” R82's joint-roll
correction is accepted for preservation. This is one timing change, not a new pose,
grip, body, shield or appearance. No sprites or game writes.

## Timing correction

R82's actual palm speed peaks mid-throw, then falls before release. Applying a
simple faster time scale would retain that slowdown. R83 measures the existing
world-space palm path from frame 38 to release 58 at 0.025-frame intervals. It
traverses that same path with distance fraction `0.35*u + 0.65*u*u`, where
`u=(target_frame-38)/20`. This gives increasing speed into release. Invert the
measured arc-length table to get the source time, and use it for **every** channel
of the complete review rig, including the forward step, pelvis, torso and shield.

All other phases, endpoints, original fingers and frame-58 release retain their
source poses/times. The held javelin is rebaked onto the existing palm socket at
the same dense sample grid, rather than leaving its separate action out of sync.
Its original short preview flight and frame-62 hide event are retained. The hide
track uses constant interpolation. This remains an offline preview projectile.

The first prop bake incorrectly wrote a world-space socket transform into local
object channels, causing a 0.537mm grip offset. The unchanged 0.1mm attachment
threshold rejected it. The corrected bake assigns the socket's world matrix,
then reads Blender's parent-local channels. Do not decompose a world matrix
directly into local F-curves. Current saved-file receipts concern only that
corrected candidate; they do not reuse the rejected trial's checks.

R82 and the original CC0 Quaternius UAL2 OverhandThrow remain separate sources,
with hashes/provenance in the manifest. Its human-authored reference was inspected
in R82; this correction preserves that reviewed complete path, not raw retarget
matrices or newly authored isolated joint rotations. Hidden donor and alternate
death/melee actions are inventoried, retained and not retimed.

## Reproduce and verify

Use headless Blender 4.4 via `../victory_dig_r70/run.ps1`. Run `build.py` on the
R82 scene recorded in the manifest. Outputs stay in
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r83`.

Reopen the saved candidate for `verify_retiming.py`, `audit.py`,
`arm_contact_check.py` and `check_render.py` (its default is the contact check).
The independent retiming verifier reopens source/candidate and compares all
review-bone world matrices at 1/16-frame samples against the mapped source. It
checks unchanged original fingers, rotation modes, loop, palm attachment,
release/hide timing and cumulative shoulder roll. It measures actual hand speeds
through four quarters of the throw; every quarter must be faster than the last.
The appearance audit verifies original mesh/material/native-bind/guard state.
Actual visible right hand and forearm contact coverage is nonempty, evaluated
through the entire action at half frames. Named gear/body and held-shaft contacts
also cover the complete action. Surface checks do not certify containment or
continuous collision. Rotation bounds are local regressions, not medical limits.

Run `render_batch.py` with `@('quarter')` and `@('throw_side')` on that saved scene.
These render complete loops, with every frame from 38-66 around the accelerating
throw and release, and close-ups at 53,57,59,65. Run `compose.py gif quarter
throw_side` with Python. GIFs alternate 20/30ms ticks through the 40fps throw and
use 50ms ticks elsewhere, preserving the complete 2.4-second timing. Decoded
pixels, durations, scene hashes and camera bounds are checked. Inspect all
contact sheets and close-ups before `finalize.py` seals the review package.

Author review of this new timing is pending. Native control migration and sprite
export remain separate later work after approval; neither happened in this case.
