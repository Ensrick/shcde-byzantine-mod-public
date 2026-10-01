# Hoplite three-limb climb R2 — 2026-10-01

Author requests a lowered, tucked left elbow; proposes carrying the spear in the
right hand and climbing with the remaining three limbs. Latest instruction allows
the ladder in the preview for situational awareness. It remains an unsaved guide;
the game supplies its own ladder. R1 is a continuation checkpoint, conditionally
liked with an elbow correction, rather than an approved final climb.

Frozen current model is the approved buckle-metal scene, SHA
f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132.
Frozen R1 action SHA is
6b8cb6d45052de51d6356a44c3e707f4f9c8ed8aaed5ff71f94df74e03da0894.
The procedural shared climb is not a human motion quality benchmark. This is a
bounded adaptation of the current clip; a suitable human climb donor is absent.
The approved run carry was a local direction checkpoint; its forward shaft angle
crossed the ladder and was rejected here. Final spear is upright, 3.4 degrees back.

Only left/right upperarm, lowerarm and hand rotations and the right thigh/calf/
foot/ball rotations change. All saved locations and other rotation rows are exact.
Left grip-centre path is retained while the hand turns around the rung to let its
elbow drop naturally. Left elbow is lowered 136–299mm at keyed phases. Right hand
holds the spear beside the body and follows the preserved pelvis ascent. Right
foot advances after the left hand lands, rather than together with that hand.
Both boots remain planted during the left-hand reach. Other action files and all
accepted model geometry/materials/rig/UVs/weights/fingers remain untouched.
The original-size back shield is mounted 40mm farther back to clear the lowered
right sleeve; its orientation and spine_03 parent are retained.

Fresh saved-action audit covers 48 key/quarter/seam samples: zero unintended
shield/body/guide and spear/body/shield/guide triangle intersections. Intended
right hand/finger grip triangles are explicitly selected and separately counted.
Overlap counts do not certify containment, penetration depth, continuous clearance
or human posture. Original left palm socket targets drift <0.001mm at keys.
Boot-ball drift during the left-hand reach is <0.003mm at checked keys. Actual
hand/boot contact and sleeve shape are checked visually. Forearm-to-MCP directions:
left 11.66–17.50deg, right 15.04–20.51deg; these are direction diagnostics, not
full calibrated anatomical wrist tests. Source fingers exact; deform lengths
within 1e-6m of rest; fresh scene reopen/protected fingerprints exact.

The actual source left-arm weighted surfaces are highlighted in a separate
four-angle selection proof. Matched phase1 before/after was inspected before
full motion renders. Final review uses atlas-path Cycles/material/team recipes:
front, left side, rear and quarter plus all twelve close/left-side/game frames.
Saved GIFs are inspected through their decoded phase sheets. Guide moves past the
ascent-following camera, with the next cycle one 0.30m rung higher.

Twelve 200ms phases = 2.4s preview/rung, inherited Skirmisher/Archer timing reference.
Hoplite's current carrier has no working ladder route; runtime timing/selection is
unimplemented/unproven. Descent/top arrival/fall remain separate. No atlas,
installation or game changes. R2 is pending author review, preserving all earlier
model/animation approvals.

Reproduce: Blender build.py/audit.py with frozen model; render.ps1 -Mode
probe/before/selection/close/side/game; package.py with Python/Pillow. Blender4.4
is headless, two threads, Hidden/BelowNormal. Receipt records source, recipe,
render inputs and actual output hashes.

Repeatable lesson: removing one climbing hand requires rechecking contact events.
The former diagonal hand/foot release left only one planted foot. Splitting the
left-hand reach and right-foot step keeps two support points. Carry-angle and grip
checks also need shaft/ladder and arm/back-shield checks; a fitted weapon can
otherwise cross a guide or a stowed shield.
