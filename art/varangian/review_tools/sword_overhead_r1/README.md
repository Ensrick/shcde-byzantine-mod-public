# Varangian sword overhead R1

State: PROPOSED; author verdict pending. No sprite export or installation.

The author's direction is to use the Icon Bearer and Vanguard as sword-motion sources.
This round tackles sword/shield Melee 1, the overhead chop. Choreography comes from
the approved Vanguard R53 (`Vanguard_Mild_Elbow_Extension_Cut_R53`, author:
"That'll do", 2026-10-02), not the rejected Knight audition.

Appearance and original grips come from the approved Varangian brighter-helmet
rest scene recorded in the one-handed walk R2 manifest. The donor and this
65-bone Varangian source have identical rest matrices and parent relationships.
Copy the complete body action at half-frame intervals, preserve the Varangian's
original finger bases and prop mounts, and give the existing wool cloak a fresh
native Cloth solve. The source scenes remain untouched. No geometry or material
changes are authorized except new action-specific cloak copies of the original
cloth surfaces. Rest-only corrective shape-key actions are frozen at their source
frame-1 values rather than replayed as an unrelated action.

Scripts resolve the repository from their own location. Generated scene, reports
and media live under `art/varangian/review/sword_overhead_r1/` (local artifact junction).
Run serially with Blender 4.4 headlessly, two threads and BelowNormal priority:
`build.py`, then `review.py -- check`, `review.py -- proof`, and `review.py`.
Run `package.py` with the bundled Python/Pillow runtime after rendering. Inspect
the phase sheets before presenting the looping GIFs. Native action lasts 1.6 s;
frames 25-73 follow 24 frames of cloth settling.

`manifest.json` binds source/donor/candidate hashes, original finger bases,
rigid mounts and original mesh positions. `saved_checks.json` records reopened
integer/half-frame preservation, mount error, rotation continuity and sampled
sword/shield contacts. Source armor/cloth collision and joint naturalness still
need actual multi-angle inspection; triangle counts are not anatomical approval.
The source sword's existing licence issue remains a release blocker. Neither
this preview nor a passing check clears it or establishes game acceptance.

## Actual review coverage

Candidate hash and measurements are in the adjacent frozen receipts. Reopened
97 integer/half-frame poses: original vertex positions unchanged, original
finger-basis maximum error `3.58e-7`, rigid mount matrix error `4.50e-6`, largest
shortest-arc half-frame bone rotation `6.64` degrees. The first quaternion
continuity diagnostic counted the sign-equivalent long arc; it was corrected
without altering the animation and rerun against the same saved candidate.

49 integer frames have zero tested sword/shield crossings with the torso mesh,
and zero sword/shield mutual crossings. Other detected contacts are retained:
the sword intersects the grip hand (nearest bone `hand_r`, contact triangles
within 12.2 cm of its origin), the guard meets the wrist armor (within 7.6 cm),
and the shield mount meets the left forearm armor (`lowerarm_l`). These contacts
are localized, not silently counted as zero. They do not prove a fully resolved
strap fit or continuous collision-free motion.

Opened the complete approved Vanguard quarter-phase sheet, Varangian front
windup proof, side strike proof, shield/cloak-hidden strike proof, quarter
follow-through proof, and all 25 decoded/rendered phases in each of the side,
quarter and game-camera sheets. Windup, lowering stroke and guard recovery are
present; no visible blade-through-chest fault in those views. Static image
inspection plus encoded timing checks is not full-speed playback approval.
The 25-frame GIFs are 1.7 s including a 0.1 s final review hold. Author review
remains pending; this round covers only sword/shield Melee 1.
