# R30 — more inward lean and centered over forearm

Author: "Another 5 and center it more on the forearm." Input is frozen R29.
`probe.py` records actual evaluated upperarm/lowerarm/hand bone landmarks.
`build.py` adds five degrees top-inward on R29's horizontal tangent axis, giving
20 degrees additional inward lean relative to R28. It moves the shield 60% of
the way toward the lowerarm's elbow/wrist midpoint, projected into the shield
plane. This is a 131.7 mm shift rearward/upward along the forearm, not a guessed
world-axis slide or a changed wrist. Remaining in-plane center error is 40%
of the original; appearance of this intermediate placement is for author QA.

The first centered fit clipped the sleeve and old grip handle. Auditioned
0,2,4,8,12 mm outward clearance selects 12 mm as the first zero-crossing fit.
Original grip handle stays in the fist; it now lies nearer the front part of
the shield, rather than requiring a deformed/moved hand to follow shield center.
No new strap geometry is added. This is a static placement candidate, not a
claim that a complete forearm strap assembly or animation fit has been verified.

Only the shield transform changes; its original mesh, size, UVs, PBR maps,
all original fist/arm/rig poses and every cloth/equipment detail remain exact.
`verify.py` reopens both checkpoints, checks original fingerprints/materials,
transforms/parents/rig, the exact five-degree/centering equation and that the
center distance decreases to 40%. Static shield/body/horse/head/hand crossings
must be zero. Review front/side matched comparisons, final quarter and rear.
All renders use actual production Cycles materials, no image editing.

Run sequentially headless via `art/varangian/gear/run_blender.ps1`:
`probe.py`, `build.py`, `verify.py`, `render.py`; use bundled Python for
`compose.py` and `backup.py`. Large scene/review/archive files remain on D:,
exact paths and hashes in manifest/receipts. R29 remains available. No game
launch, new animation, sprite export or deployment in this round.
