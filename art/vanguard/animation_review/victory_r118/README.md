# Vanguard victory R118, proposed 3D review

Author asks to try the actual Hoplite celebration on the current Vanguard.
R33/R70/R71 remain unapproved or rejected; their arm fits are not reused.
Motion source is the locally authored, preserved Hoplite B3 celebration,
`art/hoplite/actions/b3/celebrate.json`, hash
`be09ab938b149ecda8f163d60ebc72bd935a6ba58bda1d9bd1545f6b2145b32c`.
This is an explicit reuse request, not a claim that B3 is a human library clip.
The body/skeleton origin is Quaternius CC0; prior local work is independently
checked as a preservation/reference input, not proof of universal quality.

`capture.py` obtains actual body transforms through the Hoplite sprite renderer
and its B3 hooks on the original 65-bone model. `build.py` checks bone rests and
copies all 25 body channels to the 66-bone display rig used by approved R90/R106
gaits. Both original fists and current sword/shield mounts remain unchanged.
The original guarded 70-bone rig remains untouched. No hand-first Euler fit.

R90 appearance source hash:
`2cac4251c9b721ff5b3c0b2d2e6630defc28c939473f43550f6fe5eead5c600d`.
Each of the original 28 runtime entries lasts125ms. The candidate interpolates
between full-body poses at24fps and returns to source phase1 over its final
125ms; total3.5seconds. This smoothing is proposed, not a claim that installed
Hoplite sprites were interpolated. Transition to Vanguard relaxed idle and
native70 migration/export/cadence remain pending.

Checks reopen both saved scenes: authored geometry, materials, images and
original native rest rig; exact donor matrices at29 sequence keys; original
40 finger poses and rigid mounts;169 half-frame equipped surface checks. Grasp
is intentional, and triangle intersections do not certify containment,
continuous collision or clinical joint anatomy. Full material front/side review
is required after checks. Every42 preview phases per view is inspected.

Use headless Blender4.4 `--factory-startup --python-exit-code 1`, first capture,
then build, then check. Open the saved scene for render with `-- front_quarter`
or `-- sword_side`; use bundled Python for compose. Saved outputs are immutable.
The setup incident preserves failed scripts and read-only diagnoses. No game
launch, sprites or installation; author review remains pending.
