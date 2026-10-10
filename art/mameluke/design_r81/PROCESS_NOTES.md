# R81 process notes

The gait name was resolved from the actual owned horse library, not generic
human-foot walking clips returned by the shared humanoid registry. The original
horse Walk is the quality/source reference. Earlier Mameluke idles/gallop are
preservation and coordinate references, not proof of a general animation method.

Walking requires its own carrier clock: use Horse_Walk 0..32, not carrier-phase
Horse_Walk_Phases or a slowed Horse_Gallop. Verify donor rest matrices/hierarchy
before assigning an action. Keep original human arm/leg/finger local poses, and
transport the entire mounted rig by the actual Torso2 saddle reference. Apply
bounded trunk absorption after transport, then let dependent props follow their
original palm/hip matrices. No wrist-only floating mount or bone translations.

A carry validator needs an actual source pose witness. The approved relaxed
lance was upward and inclined rather than strictly vertical. An invented .95
absolute world-up condition rejected that original source itself. Its preserved
failure and separate carry-profile reproduction clarify what is tested: align
with original carry direction within .95, preserve the upward component within
.03, plus unchanged real grip/floor/joint/surface checks. This does not warrant
loosening any actual collision, preservation or original anatomical bounds.

This walking appearance uses the approved original R74 skinned barding. It does
not substitute R51 gallop cached clothing or the Cataphract R59 walking meshes,
which would overwrite the Mameluke's equipment/armor identity. The additive
R56 rear underlap follows the actual current horse. A new native cloth solve is
not claimed. Natural haunch motion was expressly retained by the author.

Reopen the saved candidate and compare complete whole/half-phase poses, grip,
geometry/material fingerprints and original key/handle data. Source actions are
kept as separate protected datablocks. Key quaternion/Euler continuity by both
owning rig/object identity and bone name; two armatures can share Head names.
Rendering can reevaluate animated visibility, so assert full rider/horse pose
matrices after every real render, and inspect the decoded output as well as
source PNGs. Full gait/source approval still does not certify split shooting
layers, all colors/appearances, runtime clocks or game installation.
