# Sentinel carry stance R1

**Rejected by the author, 2026-10-01:** "His arms are still mangled, and is this
normal standing?" The shared image was walk frame 1, not a standing idle.
The clearance checks did not detect the reversed anatomical left wrist.
`../stance_r2/` diagnoses the standing pose separately and supersedes R1 with
a static standing arm-chain study. These R1 actions are not approved movement.

2026-10-01 correction: the author noticed both arms folded into the body in the
new Hoplite-body preview. This candidate corrects the **walk/run carry**, keeping
the Hoplite body and Sentinel equipment. Pending author 3D review; no sprites
or installation. The source body candidate and original animations stay intact.

## Diagnosis

`build_movement.py` solves the low bow arm in `core_common.guard_pose()`, then
copies only its upperarm/lowerarm/hand rotations onto a movement body with
different parent transforms. The other arm retains the shooting guard's rotations.
`build_run.py` also retains the right guard arm; look 2's run copies those arms
over two grounded leg strides. Those local rotations do not preserve the intended
world-space carry positions. The gear dresser seats the bow in the fist, but
does not repair the arm chain.

At the preview's walk frame 1, the left wrist is at armature Y +0.323 m (backward),
the left elbow at +0.103 m, and the right elbow at +0.222 m. The actual model faces
-Y. `probe.json` and the colored front/side/back selections identify real arm and
sleeve vertices, rather than relying on bone names. In the first-frame rejection
fixture, the forearm/hand skin has 234 torso triangle intersection pairs.
The armor transfer preserved this pre-existing bad movement pose; its previous
numeric preservation checks were not animation-quality approval.

## Correction

`carry.py` resolves hands and elbow guides in the **current torso frame for each
sample**, rather than copying arm rotations from the shooting torso. The left
fist holds the bow upright beside the hip; the right arm has a modest outward
offset to clear the fixed hip quiver. Original Quaternius CC0 `Walk_Loop` supplies
the small free-hand swing phase profile (`reference.json`). This is a bounded
carry correction; that source supplies a motion reference, not proof of the
whole equipped animation's quality.

Only six arm quaternion channels change in two added actions:
`Sentinel_Walk_Carry_R1` and `Sentinel_Run_Carry_R1`. The original actions remain.
All mesh geometry, UVs, skin weights and mounts, clavicle/finger channels,
body/leg/head motion and timing are preserved. The bow remains on its existing
calibrated B3 fist socket. No model or equipment resizing is used.

The initial lower-arm trial cleared the torso but intersected the hip quiver.
`clearance_trials.json` records that rejected configuration and alternative
bounded right-arm directions. The final choice cleared the tested loadout.

`audit.json` reopens the saved file and checks source data and allowed channels.
At 64 samples per corrected cycle (integer and half frames), selected forearm
and hand surfaces have **0 torso and 0 quiver triangle intersection pairs**.
The bow-grip discrepancy is below 0.001 mm. Upper-arm garment seams and intended
fist/bow contact are excluded. Surface intersections do not certify continuous
clearance, containment, sleeve thickness, or every other animation/loadout.
The left rest-relative wrist measure peaks at 9.2 degrees in walk and 9.9 in run;
it is a local diagnostic, not a complete anatomical wrist test.

Review: matched front/three-quarter/side/back, red/blue and native camera;
all 16 primary walk/run phases in contacts, plus pose-review GIFs. GIF playback
is 100 ms per primary sample and is not asserted as live carrier timing. Other
animations are unmodified; their reused images are not fresh correction approval.

`out/before_after.png` is the compact comparison; `out/preview.png` contains four
angles, and `out/walk.gif` / `out/run.gif` show the corrected carry through motion.
The earlier geometry-only candidate remains in `../hoplite_body_candidate/`.

Reproduce headlessly from repository root: `run.ps1 -Script probe.py`, inspect
selection views, `run.ps1` to bake/reference and save, `run.ps1 -Script audit.py`,
then `run.ps1 -Script preview.py -Extra @('still','before')`, likewise `still after`
and `motion after`. Run `compose.py` with system Python/Pillow. `finalize.py`
can reassemble from `carry_actions.blend` without rerunning IK.

Repeatable lesson: when a torso/parent frame differs, copying local arm rotations
does not preserve the hand target. Verify actual equipped geometry and body-space
joint positions in the destination pose. A zero grip-position error can coexist
with arms folded through the torso; grip, anatomy and gear clearance are separate
checks, and prior approval/preservation never substitutes for the current view.
