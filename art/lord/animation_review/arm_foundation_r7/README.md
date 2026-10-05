# Lord left-arm control foundation — R7

2026-10-02. **Static review candidate; author acceptance pending.**
The previous R6 arm was rejected as deformed and bent the wrong way. It remains
a negative case. This pass rebuilds the left-arm method before further animation.

Candidate: `Lord_R7_Guarded_Overhand.blend`, SHA256
`d4260791213d7fd975484cee255cea68405096a0feea2fc127ddd98d6ba84b2e`.
Neutral: `Lord_R7_Arm_Control_Neutral.blend`, SHA256
`975a3d08ded1d8f807598d257745a0caab5f254ffa6cf548e0b45931296386e5`.
Preservation source: immutable R5, SHA256
`5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2`.
The Lord model is the approved R43 assembly; R4 muted mace gold is retained.
No source motion donor is claimed for this static correction.

## What changed and why

The old solve reconstructed its hinge from the target triangle and checked that
same frame. It could satisfy palm/hinge tests while raising the elbow close to
the shoulder and rolling the forearm into an ugly pose. R7 calibrates its native
hinge in the preserved left A-pose **before** fitting the unchanged tilted mace.

The shoulder, elbow, distal forearm rotation and wrist have separate named
controls. Elbow side axes and wrist axial rotation are locked. Native constraints
block joint translation/stretch and make the old deform bones follow the new
drivers. The setter checks exact enabled guards and rotation modes, rejects
invalid inputs, and restores the prior pose when the body-relative profile fails.
Blender's angular clamps alone do not enforce this coupled profile on raw edits;
the fresh profile audit is required too.

The local standing profile requires the elbow at least130 mm below the shoulder,
25–150 mm outside it, −30–160 mm forward, and the upper arm within55 degrees of
down. Flexion is positive5–120 degrees. Distal rotation is limited to±35 degrees;
wrist bend/deviation to±12/±10 degrees with axial roll locked, **plus** an8-degree
limit on the actual glove/forearm direction. These are conservative art limits
for this standing hold, not universal human maxima or attack limits.

Final evaluated pose: elbow148 mm below the shoulder, upper-arm elevation52.23
degrees, signed flexion67.24 degrees, distal rotation27.13 degrees, actual glove
deflection7.00 degrees. The palm stays within0.005 mm of the original shaft
target and faces down. The imported Nordwar glove shell has open fingers; this
is not a completed closed grasp. The right arm/mace placement remains the R5 layout.

**R8 correction:** the original Quaternius hands beneath those shells were
already curled and were hidden by the R12 hand mask. Earlier wording calling
the original fingers open was wrong. R7's glove PCA frame and 551-vertex rigid
glove check describe the replacement shell, not the native fist. Native-fist
restoration and source-surface grip calibration are recorded in `../fists_r8/`.

## Preservation and fresh verification

`verification.json` is from a separate Blender process reopening the saved scene.
It checks83 original raw geometry/UV fingerprints,83 material graphs,65 original
bind frames,11 earlier action key sets and unchanged non-left local joints,
including the fingers. Evaluated right glove/bracer, mace, torso, cape, legs and
boots match the preservation source. Original forearm weights merge back to the
source within0.00000003; the551 rigid palm/finger vertices match the neutral
shape transformed by the hand within0.001 mm.

The audit rejects negative/excess flex, excess forearm roll, wrist axial torsion,
nonfinite input, an angle-legal visibly bent wrist, a coupled body-profile failure,
disabled/widened guards and quaternion bypasses. Raw edits to the three old
deform bones do not alter the driven arm. Three pure-hinge fixtures at25/60/90
degrees preserve segment lengths and the fixed plane. Small distal rotation
changes actual glove/bracer vertices by7–9 mm, rather than only moving hidden
controls. R6's elbow22 mm below the shoulder and85-degree elevation fail the new
torso-relative profile. Both glove/bracer versus body checks report zero surface
crossing pairs; that does not certify full containment or all kit clearance.

Neutral skin identity is checked separately from matching the skeleton. A cached
VertexGroup became invalid after replacing Mesh data and silently failed to
reduce the old weight, doubling some weights. Reacquiring the group and checking
every vertex fixed it. All53 neutral skinned meshes now match within0.002 mm.
Failed preparation logs remain under `art/varangian/_scratch/logs/` with the
`lord_arm_r7_prepare` prefix. `initial_wrist_probe/` retains the first otherwise
passing R7 fit: its actual glove deflection9.17 degrees exceeded the existing
8-degree profile, so it was refitted rather than widening that limit.

## Review and limits

`left_arm_review.png` contains unpainted Cycles front/quarter/left views.
`arm_diagnostic.png` contains front/side close views with the cloak and bound
shoulder yoke hidden only during rendering. These diagnostic visibility edits
are never saved. Full front, both sides, back, quarter and hand views are in
`frames/`. Lighting is the fixed Hoplite preset at16 samples, red team tint on
the 3D materials, Standard view transform with no artistic look.

Only the left arm is migrated. Other joints are preserved in this correction;
they do not yet have this controller system. Historical actions remain key data
and need explicit migration before playback. Open grips, kit fitting, moving
cloth, temporal checks, eight native sprite facings and game integration remain
unfinished. Review this arm first; do not proceed to other actions or export it
as an equipped Lord merely because the audit passes.

## Reproduce headlessly

Run from the repository root with Blender4.4 installed at the path configured in
`../run_review.ps1`. It launches hidden background jobs, never the desktop/game.
Use the bundled Python with NumPy for the fitter and Pillow for composition.

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/guard_r5_tilted/Lord_Guard_R5_Tilted_Two_Handed.blend -Script art/lord/animation_review/arm_foundation_r7/prepare.py -Mode build -Tag lord-r7-prepare
python art/lord/animation_review/arm_foundation_r7/fit.py
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/arm_foundation_r7/Lord_R7_Arm_Control_Neutral.blend -Script art/lord/animation_review/arm_foundation_r7/build.py -Mode build -Tag lord-r7-build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/arm_foundation_r7/Lord_R7_Guarded_Overhand.blend -Script art/lord/animation_review/arm_foundation_r7/verify.py -Mode verify -Tag lord-r7-verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/arm_foundation_r7/Lord_R7_Guarded_Overhand.blend -Script art/lord/animation_review/arm_foundation_r7/render.py -Mode all -Tag lord-r7-render
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/arm_foundation_r7/Lord_R7_Guarded_Overhand.blend -Script art/lord/animation_review/arm_foundation_r7/render.py -Mode diagnostic -Tag lord-r7-diagnostic
python art/lord/animation_review/arm_foundation_r7/compose.py
python art/lord/animation_review/arm_foundation_r7/finish_review.py
```

Renders/verification never save scene changes. A rebuild creates new scene hashes;
retain the previous candidate before iterating, and refresh the receipts/images.
`review_receipt.json` identifies the exact scene, checks and images presented.
