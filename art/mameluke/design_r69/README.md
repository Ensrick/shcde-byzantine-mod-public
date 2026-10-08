# R69 saber timing review

Latest author request supersedes R65/R68 timing acceptance for this correction.
Original geometry, saber roll/grip, fists, shield controls, appearance and native
bounds remain protected. Original scenes/media and7bfbd68e are not overwritten.
See FAILURE_REVIEW.md for exact feedback and the shared low-setup diagnosis.

The candidate uses monotone cubic full-action clocks, not independent sword
keys or new joint poses. Every body, horse, saber and live coverage pose comes
from the old action at the same mapped phase. Downward source0–28 is unchanged
in time. Its low section becomes300ms and recovery350ms, total1.50s from1.80s.
Upward preparation becomes400ms, shared low setup200ms, remaining cut/return
400ms; total1.00s from1.30s. No pose range is skipped and joins have continuous
nonzero time rates. This shortens the perceived hesitation without claiming
the old locally authored gesture is human mocap or universally correct.

Run `pipeline.py` through the existing headless Blender wrapper with
`action=uppercut,mode=check,stroke=downward` then `stroke=upward`.
Keep entry/dependency files immutable while running. Each job checks candidate
half phases and quarter phases around clock joins, captures/bakes half phases,
reopens and compares native matrices/actual equipped geometry, protects source
hashes, then renders complete side/front-quarter loops from the saved scene.
`compose.py downward` / `compose.py upward` make timestamp sheets and GIFs.
Inspect every rendered frame before recording visual review or packaging.

Source case hashes bind actual earlier scenes/recipes. Retimed source-equivalent
probes cover actual native rider/hand/saber/coverage transforms, while full
native checks retain the original fist/grip/left-arm/selected-contact gates.
Sampling is not continuous contact certification. No model/material changes,
independent fingers, limb translation/scale edits, expanded bounds or imagegen.

This is a3D timing candidate, pending author's verdict; not sprites, runtime
or in-game timing/DPS integration. Other loadouts/palettes and complete-unit
acceptance remain open. Rendering uses the existing private native bow artwork
substitution, which is not embedded in the saved scene. No game/desktop use.
