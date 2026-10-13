# R102 lamellar appearance on the corrected original wrist

The author approves the shown R101 scale cuff/wrist fit and asks to see it in
lamellar. Exact quote and native hash are recorded in R101's new approval record.
The R101 packed native, original hands and full attentive idle remain preserved.

Use the actual approved R41 `ruddy_gold` lamellar source. Some retained hidden
objects named "lamellar" in the scale scene have R85 scale material overlays;
simply unhiding them would show the wrong outfit. Append the original approved
lamellar coat, bracers/greaves/boots and mail liner unchanged. Verify their weighted
bind frames before routing their Armature modifiers to the existing R101 actor.
Keep the original object-to-rig bind relation, all raw donor geometry/UVs/weights
and original material graphs. Do not import the donor pose or rig as the actor.

The existing horse barding keeps its geometry and motion, with its original approved
matching lamellar material graphs. Helmet, shield, patterned cloth, sash, bow kit,
hands and saber keep the R101 source data. Both old scale meshes remain in the
native file, hidden only for rendering this appearance.

Run `run.ps1 -Script intake.py -Tag FRESH_TAG`, `build.py`, then `render.py` with
headless Blender4.4. Every source is hash-pinned. Each output refuses overwrite.
Preview uses the same preceding cameras and Cycles production lighting; the dark
background is presentation only. The packed saved native is a review artifact.

Coverage: nine actual source/candidate and saved/reopened pose/hand/kit comparison
phases, original scene data fingerprints, direct donor mesh/shader preservation,
and static multi-angle wrist/upper-body appearance. This is not a complete lamellar
contact/motion certification or all-variant gallery. Author lamellar verdict pending;
no appearance registry promotion, sprite export, runtime or game installation.
