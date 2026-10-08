# Border Rider R134: longer lance

**PROPOSED equipment change. Not exported or installed.**

The author approved the R133 spear-and-shield riding animation: “The animation
looks good.” That exact scene and review are now bound in
`../lance_riding_r133/approval.json`. The author separately requested a slightly
longer lance in all actions. R134 changes equipment geometry only; all original
motion, hands, armor, horse, saddle, shield, bow case and cloth remain intact.

The lance changes from 2.40 to 2.76 model meters, a 15% increase. All 36cm are
added toward the tip, keeping the butt and the grip at native local Z=1m fixed.
The wooden shaft is lengthened; the existing iron spearhead is translated
without scaling its shape or thickness. Materials, UVs and topology are retained.

- [Identical-camera before/after](lance_before_after_r134.jpg)
- [Longer-lance riding loop](longer_lance_riding_r134.mp4)
- [Six-angle equipment review](lance_angles_r134.jpg)
- [Unchanged medium attack with longer lance](longer_lance_attack_r134.mp4)
- [Remaining delivery work](TODO.md)

## Source and reproduction

`inputs.json` binds current immutable source checkpoints for spear riding,
low/medium/high attacks, standing bow shooting, bow riding, relaxed/selected
idle, cheer and both deaths. Native editable attack/riding scenes accompany
the complete frozen review assemblies. Private `.blend` files stay in ignored
`_work/`; they are not bundled with this review. No original scene is overwritten.

Run from the repository root:

1. Python `prepare.py` validates source hashes and records the R133 verdict.
2. Headless Blender runs `lengthen.py`; optional action IDs after `--` select
   rows from `inputs.json`. The shaft recipe is the same for every row.
3. Headless Blender runs `render.py -- riding medium high low standing_shot
   bow_riding relaxed selected cheer death arrow_death` after the copies exist.
   Use `art/varangian/gear/run_blender.ps1` with a local Blender 4.4 path.
4. Python `compose.py` arranges original native render pixels and fully decodes
   the resulting MP4 files. Inspect the comparison, whole action and final deaths.
5. The author's length verdict precedes promotion to final sprite inputs.

The current human-authored spear asset and native source motion are reused;
this round introduces no downloaded models, textures or animation clips.

## Checks and limits

`lengthen.py` identifies the physical shaft/head/butt from actual polygon
materials: 12 shaft, 32 head and 12 butt vertices. It extends the editable native
weapon and reconstructs each captured absolute shape-key sample using a rigid
fit to those same original 56 vertices. It does not stretch the whole model or
scale world Z, and does not move the hand/socket.

Every saved candidate is reopened. Complete original action curves and other
mesh/UV/material records must match. Every original visible surface is compared
at each whole source frame; the changed pole must match the expected rigidly
transported geometry. Complete whole-frame cape/pole triangle-pair counts are
compared with the original, including disclosed inherited contacts. Any new
cape crossings stop the candidate. These tests do not establish continuous
collision absence or certify inherited anatomical/fitting issues.

The original cape cache is retained, not rebaked: rider/horse motion is unchanged,
and the new pole is checked against its actual sampled surface. Reviews use the
same native Cycles lights/materials and cameras as R133. Neither art acceptance
of R133 nor these measurements certify final native timing, all relative bow
aims, variant exports, runtime behavior or an installed game version.
