# Forward-thrust shoulder correction for author review

Author reported that something on the shoulder stayed static or deformed in
the D cuff preview. Actual close-ups reproduce a silver/leather collar flap.
Ray hits identify the scale torso; the gold brooch's chest attachment is intact.
Three small upper collar skin islands were bound to the hips by the old R83
transfer fallback. They lagged behind the turning chest.

Current separate candidate F: native `037d94bca52f57c8049156a63540e5a504e71261a17b1adba7f432b084ecd53a`,
`_work/Cataphract_Forward_Shoulder_Follow_F.blend`. Only27 upper collar vertices
are rebound to the upper chest with entry coordinates recovered through the
actual linear skin inverse. Original D remains unchanged. Rejected E is retained.

Fresh saved-file checks cover201 half-frame poses: the same affected edge metric
falls from42.58x to1.224x, min0.843x. All unselected evaluated torso coordinates
match the original exactly; entry and loop endpoint differ by at most0.00024mm.
Topology, UVs, material indices, original hands/cuffs/actions/rigs/attachments,
horse, native cloth and plume remain protected. These are finite checks, not
continuous collision proof or certification of other action/loadout sources.

Review the complete2.5s `shoulder_follow_front_arms.mp4`, the other angle in
`shoulder_follow_quarter.mp4`, the tighter `shoulder_follow_shoulder.mp4` and
`shoulder_before_after.jpg`. All use the same native motion/timing/materials.
Author verdict pending. No sprite export or game/runtime/dependency write.
First complete one-appearance/both-weapons test build remains the active goal;
the full cosmetic pools follow it. Original R114 approval is preserved.

Reproduce from the repository root with existing headless Blender4.4:
`pwsh -NoProfile -File art/cataphract/production/r115/run.ps1 -Script shoulder_follow/check.py -Tag <fresh-log-tag>`.
Current receipts pin the actual sources. Do not rerun build/render into existing
outputs. Consult INCIDENT.md before changing a failed candidate. See
PROCESS_LESSON.md for the implemented selection and preservation safeguards.
