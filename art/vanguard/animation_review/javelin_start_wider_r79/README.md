# Vanguard opening elbow width, R79

Author: "That's better, you can bring the right elbow out a little wider from his body for the start."

Frozen source: R78 scene and SHA in manifest.json. This is a scoped offline correction
of the opening backswing; the accepted later loaded pose is preserved.
Only right upper-arm, forearm and hand rotations may change. Original fingers,
79 meshes, 85 materials, 70 native bind bones, all body animation, shield and
javelin socket remain protected. There is no sprite export or game installation.

The elbow target adds 20 mm toward the body's right side at loaded frame 18,
then eases to zero at frame 40. Frames 1–17 blend into that wider opening;
frames 40–97 preserve R78. The first/last pose remains unchanged. The exact
loaded shaft point and direction are retained. This uses the existing analytic
hinge-arm solve and cylindrical grip roll, not finger deformation.

Local art controls: additional shoulder axial turn <=12 degrees, total upper-arm
change <=18 degrees, wrist <=25 degrees, elbow bend 8–135 degrees and elbow
below wrist by >=25 mm during the corrected loaded segment. Shoulder turn bounds
and shaft roll (at most 4 degrees) taper with the width correction to preserve
the later pose without a turn jump. The solve includes the exact source elbow
swivel rather than relying on a fixed sample grid to recover that pose. These are local
constraints, not general anatomical certification.

Reproduce using ../victory_dig_r70/run.ps1: build.py on the R78 blend, then
verify_elbow.py, audit.py and check_render.py check on saved R79. Render quarter,
throw_side, and grip/grip_front at frames 18, 30, 40; compose.py gif quarter
throw_side creates complete two-view 2.4-second loops for visual inspection.
The scene and every receipt are hash-linked. verify_elbow.py compares actual
elbow displacement, loaded shaft, shoulder turn and all 648 protected curves.
Contacts sample 193 integer/half-frame weapon poses and 97 gear/body poses;
intentional hand/shaft grip excluded. These checks do not replace visual review.

Human motion provenance remains CC0 Quaternius UAL2 OverhandThrow, already
inspected in vanguard-javelin-r74-donor. It establishes source coordination,
not correctness of our adjusted pose. Forward throw drive/release timing remain
unfinished from R78; this revision addresses opening elbow spacing only.

Process: apply a body-relative positional guide only during the requested
phase, ease it back to the preserved later action, and independently verify
both the saved displacement and later unchanged frames. Keep protected animation
curves verbatim rather than resampling them. Author review pending.

Additional safeguard: the all-bone late-action check caught quaternion normalization
drift in the first candidate. Exact original right-arm curve values are now copied
for frame 1 and every frame from 40 onward. Rejected renders/scene are retained
under diagnostics_initial and are not review output.

The next transition check found an unnecessary grip roll near frame 40 despite
small elbow displacement. The revised solver favors source-relative arm motion,
includes zero shaft roll and the original elbow branch, and tapers its rotation
bounds together with the width target. diagnostics_transition is rejected output.
