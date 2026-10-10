# Weighty separate idle correction: shield support investigation

Author rejects both separate R2 adjustment motions and requests a close-up of
the inner left arm and shield. Both R2 scenes/clips/reports/logs are frozen in
FAILED_BASELINE.json. No approved source is rewritten; no installation involved.

Current completed stage is **baseline inspection**, not a corrected attachment
or completed new animation. The shield only has its board and paint child.
Older leather band and rivets belong to a different hidden shield. The original
equipped front close-up shows the bracer against the board without a hand grip
or forearm strap connecting it. Original fingertips/wrist have not been changed.

`audit.py` inventories actual parts/visibility and posed limb frames.
`closeup.py` renders the unchanged source at rest and rejected peak; equipped
views retain all clothing. Its cutaway omits the sleeve/bracer as well as torso,
so that first cutaway is explicitly limited to glove/board inspection.
`inner_arm_proof.py` instead derives diagnostic meshes from actual evaluated
left-arm weighted triangles, with source UV/material assignments, retaining
sleeve/bracer/glove. Other body/cloak surfaces are hidden for those two images.
None of these helpers saves or mutates the source candidate.

Follow-up motion requirements remain OPEN: two distinct actions, load taken
through coordinated shoulder/elbow/trunk support, a deliberate lift and softer
weighted lowering rather than repeated snap/tap pulses. Resolve actual shield
support/contact before authoring its motion. Preserve original fingers/wrists,
accepted weapon-only longitudinal orientation and approved separate actions.
Current human reference provenance is in the frozen R2 source receipt; it does
not certify the rejected authored R2 gestures or any new motion.

Distances to a PCA board plane are diagnostic only, not exact back-surface or
strap contact measurements. Selected surfaces have cut edges and are not a full
outfit. Numeric preservation/rigid attachment is not physical fitting or human
naturalness. Kinematic cloak, complete motion, author review, physical fitting,
export/install/game remain OPEN. No sprite/runtime/game/desktop changes.
