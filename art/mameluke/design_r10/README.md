# R10 — quarter-turn scimitar correction

The author identified the R9 sword as still about 90 degrees off. R10 adds a
90-degree roll about the actual handle's longitudinal +X axis through its fixed
grip. Source R9 is hash frozen; no fingers, wrist, arm or other equipment change.
Choose the quarter-turn sign so the blade's convex cutting side (source -Z)
faces toward the horse/character forward (-Y), rather than laterally across him.
The measured forward dot is 0.82276. This directional test is separate from
source-mesh and grip preservation, and does not establish a natural hand pose.

Build headlessly with `build_review.py` via `art/varangian/gear/run_blender.ps1`.
`compose.py` verifies actual multi-angle Cycles media; `backup.py` verifies the
candidate and source hashes and ZIP CRC. Saved-scene grip drift is below 0.001 mm,
long axis unchanged, previous blade side perpendicular to the new one. All
original world matrices, mesh/UV fingerprints and both rig poses are checked
before and after reopening. Original sabre geometry/materials are shared.

Static front before/after and weapon-side/quarter previews require author review.
No hand repair, actions, sprites or game deployment. Scene:
`_work/Mameluke_Sabre_Roll_R10.blend`. R9 remains the preserved comparison.
