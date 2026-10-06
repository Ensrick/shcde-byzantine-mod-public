# R49 Mameluke with the Border Rider's bow animations, 2026-10-05

Author: "The border rider bow animations are finished. Can we use those?" then
"Ok, well let's see the bow animations."

Both units use the `Shared_Humanoid_CC0_Rig` (65 common bones; rest matrices
match to 7.6e-7) and the Kenchoo `AnimalArmature` at the same seat
(pelvis (0, -0.25, 1.5167)), and the Mameluke already carries the Border
Rider's cavalry bow. `render_bow.py` therefore runs the Border Rider's own
pipeline unchanged (shcde-byzantine-mod
`art/border_rider/candidates/shared_mount/riding_shot_r80.py`: upper, lower,
combine, apply; R88's synchronized native idle 16 for the standing horse) and
swaps the visible body and gear for the R42 gold-trim Mameluke:

- his rider and horse-gear objects are appended from R42 and re-pointed to the
  scene's rig, horse and turntables;
- his deforming arm helpers fold into Border Rider bones
  (`MAM_R19_ARM_L_Twist` -> `lowerarm_l`, `CAT_R1_ARM_R_Twist` -> `lowerarm_r`);
- kept from the Border Rider: bow, drawn string, arrows and quiver;
- hidden: the Border Rider's outfit, tack, spear and shield; the Mameluke's
  lance (carry while shooting is the author's call), his grip-held shield (it
  is in the bow hand and blocks the draw; a test frame showed it in front of
  the bow) and his reins (dropped while shooting, as R80's are). His bow case
  shows empty.

Approved forward shot only, stationary and riding, every second native frame
(60 of 120 at 30 fps), game camera and side view. Not checked: string/arrow
and elbow contact against his lamellar, other seven aims, sprite export.

    pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script <worktree>/art/mameluke/design_r49/render_bow.py -Tag claude_mameluke_r49_bow -ScriptArgs "modes=stationary+riding,step=2"   (from shcde-byzantine-mod)
    py -3 art/mameluke/design_r49/compose.py

Clips on D: `design_r49/mameluke_bow_{stationary,riding}.gif`. Nothing saved
or installed; the R42 scene hash is checked before and after.
