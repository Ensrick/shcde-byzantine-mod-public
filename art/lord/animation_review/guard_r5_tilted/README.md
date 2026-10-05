# Tilted two-handed mace stance — R5

2026-10-02. **Static arm/weapon layout; author review pending.**

Author: "the way he's holding it right now is contorting his left arm through
his body ... hold ... with both hands further apart with the mace tilted.
Left hand on the lower end, right hand closer up towards the head of the mace".
The existing weapon is the mace; no axe mesh replacement was inferred.

Source: approved muted-gold R4 scene, SHA256
`e182578a16c20df94800b81318a846700d9bd268f816aaa4ee330da8f854b22f`.
Candidate: `Lord_Guard_R5_Tilted_Two_Handed.blend`, SHA256
`5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2`.
Action `Lord_Guard_R5_Tilted_Two_Handed_Pose`, frame96: a held pose, not a loop.

Allowed: both complete shoulder/elbow/hand chains and rigid mace placement.
Protected: original hand/finger shape, geometry/UVs/weights, approved materials,
body/feet/head pose, earlier actions and corrected R3 gear bindings. R4/R43
remain immutable. No game files, sprites or runtime integration in this pass.

The mace rises toward his right side, about 59 degrees from vertical, with
600mm between palm layout points (previously 200mm). Its left grip is local
haft z0.70m and right grip z1.30m. These dimensions are fitting choices awaiting
author review, not specifications the author supplied.

## Checks and limits

`verify_guard_r5.py` reopens the saved candidate independently of construction.
It verifies 83 raw mesh/UV/weight fingerprints, 83 material graphs, ten prior
Lord actions and every non-arm local joint including the original fingers.
Left bracer/body surface crossings fall from328 in R4 to0 in R5; both bracers
and gloves have0 body surface crossing pairs. These triangle tests do not
certify containment, contact pressure or all costume/equipment clearance.

In rig space, actual glove-axis/forearm deflection is2.78 degrees right and7.09 left;
source-frame hand pronation is+24.85/-28.21 degrees. Both lower-arm matrices
match their native hinge solutions with0 measured off-hinge rotation. Elbows
are133/83mm outside their shoulders in rig space. Palm targets match within
0.00062mm. These are local static diagnostics, not anatomy or motion approval.

The first provisional solver used hand-bone +Y as its neutral wrist axis and
a20-degree axial bound. A read-only source probe found the source gloves'
primary axes align with the forearms, while bone +Y differs by6.67/7.25 degrees.
R5 instead keeps an8-degree bound on the actual glove/forearm direction, and
records pronation separately under a45-degree local art bound. This replaces
the preliminary metric; it is not a claim that the abandoned20-degree gate
passed. Full lower-arm axial rotation remains0; hand rotation uses the original
skin weights. This is not a new distal-twist rig or anatomical limit system.

The original donor gloves remain open and are not weighted to separate finger
bones. The new pose therefore establishes palm/shaft placement **without a
certified closed grasp**. Do not call the unit equipped/game-ready yet. Closing
and calibrating these actual glove grips is a separate bounded rigging review.
The cape and skirt remain static; no moving cloth/animation is certified.

## Review and reproduction

Cycles16 samples, Standard/None, fixed hoplite-b sprite lights and red tint on
3D team materials. `frames/`: front, both sides, back, three-quarter and
separately labeled cloak/shoulder-armor-hidden diagnostics. Rendering does not
save the hidden diagnostic parts into the candidate. Sheets compose these
actual renders without repainting. `manifest.json`, `pose_checks.json` and
`review_render.json` retain provenance, failed placement probes and exact coverage.

From repository root, use `../run_review.ps1` (headless, hidden, two threads):
build `../tilted_guard_r5.py` from the R4 source; run `../verify_guard_r5.py`
in `audit` mode on R5; `../tilted_guard_r5.py` in `probe` mode renders front/left;
`../review_guard_r5.py` renders remaining views. Each invocation supplies
`-Scene`, `-Script`, `-Mode`, `-Tag`. No desktop or game launch.

Next: author stance verdict, then proper closed-glove/socket calibration and
any remaining sleeve/equipment fitting before a moving idle or native export.
