# Sentinel upright relaxed idle R5

Request: relaxed animation stance, arms down at his sides, back straight,
standing normally. R4 helmet improvement accepted as "Better"; that statement
does not approve the old body stance or certify other animations.

Visible baseline: `../helmet_r4/Sentinel_Helmet_Leather_R4.blend`, SHA256
`bffa010a459b3182ff4bbd983416fef2e0840e73a669bc07c414d177aad7172f`.
Clean animation/body checkpoint: `../stance_r3/Sentinel_Head_Forward_R3.blend`,
SHA256 `6c6182e5e32b9b2b467027594e5e79c6a0e2a3e460a37db367e4f854e168b652`.
The clean checkpoint has identical body meshes/rest rig and original clips.
Use it for saving; licensed model bows are dressed only in memory for review.

Human reference: original Quaternius CC0 `UAL1_Standard.glb`, `Idle_Loop`,
SHA256 `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
Allowed: a new complete relaxed standing idle with an upright spine, planted
feet, lowered complete arm chains and anatomically calibrated wrists. Preserve
finger local poses, all stored geometry/UVs/materials/rest rig and old actions.
Keep Sentinel's own steel helmet and carried kit. Re-drape its leather in the
new upright pose as an explicit dependent fit, with unchanged panel parameters.
The fixed old quiver conflicts with arms-down standing: a bounded 35-pose
diagnostic could only clear it by abducting the free arm too far. That trial is
rejected for this request. The final dependent fit moves the mouth 8 cm outward
and 2 cm rearward in armature space (the initial rearward-only trial failed).
Permit that local quiver fitting and
regenerate its existing shoulder strap to the new case mount, preserving case
shape, lean and material. This is a proposed local fitting, not author approval.
Review stills before rendering motion. No sprites or installation.

## Final candidate and check coverage

`Sentinel_Relaxed_Idle_R5.blend` adds `Sentinel_Relaxed_Idle_R5`, frames 1–121.
This is a four-second review loop at 30 fps, not established carrier/game timing.
It uses the human idle's leg stance and 35% of its spine/neck motion around an
upright neutral posture. Full two-bone leg solves put both soles on the review
ground, then the entire lower-body pose is held. Both arms hang down with slight
elbow flexion. The actual wrist/MCP forward direction is calibrated to the
forearm; both palms face toward the thighs. Original finger transforms remain
constant. Frame 121 repeats frame 1 exactly.

The saved scene uses the clean R3 checkpoint, with all its original mesh data,
UVs, weights, materials, rest bones and actions preserved. Its original stored
procedural props remain intact. `idle_common.setup('after')` dresses the accepted
Sentinel kit in memory, refits the existing quiver strap to the local case
position, and re-drapes the same nine leather panels in upright idle frame 1.
Human steel helmet, helmet fit, bow grip mount and all shared gear scripts are
unchanged. The licensed model bow is never stored in this new checkpoint.
The source R4 and its accepted local helmet improvement remain immutable.

`audit.json` fresh-reopens the candidate and passes 14 checks. Across 81 poses,
sampled every 1.5 frames, selected forearms/hands have zero surface triangle
pairs with the torso, chest, legs or quiver. The bow clears those surfaces;
the quiver clears the chest and legs; leather clears the head, chest and both
shoulder covers. Static quiver trials also check the body, shield and bow.
Wrist forward error, finger-channel change, foot-matrix drift and loop endpoint
error are zero. Both soles stay within 0.002 mm of the -3 mm review contact plane.
The pelvis-to-neck axis stays within 0.661° of vertical. The selection is nonempty:
1397 left and 1414 right forearm/hand vertices. Surface intersections do not
establish absence of containment or a minimum clearance. Upper-arm garment
seams, hand self-contact, intended bow/hand contact pressure, moving strap seam
fit, transitions and other actions remain unverified. Author review is pending.

Review: `out/standing_comparison.png`, four full-figure angles,
`out/game_idle.gif` from the 30° camera and `out/close_idle.gif` from a lower
three-quarter camera, both four seconds. These use the atlas Cycles lighting,
helmet metal and current red team colors; no native-size sprites are exported.
Run `run.ps1` (source selection/reference), `-Script build.py`, `-Script review.py`,
`-Script audit.py`, `-Script motion.py`, then bundled Python `compose.py`.
`fit.json` is the final recipe; `search.py` and `quiver_search.py` are retained
diagnostic explorations and should not overwrite that recipe for reproduction.

Local process lesson: a relaxed full-body request permits replacing the old
shooting stance rather than protecting its torso twist. Check each sole after
retargeting, calibrate actual wrists, and treat worn kit as a fit dependency.
If preserving a kit mount requires a visibly abducted arm, refit the case in a
declared bounded trial, then check the full loop. A static zero-contact trial
does not replace the final motion check.
