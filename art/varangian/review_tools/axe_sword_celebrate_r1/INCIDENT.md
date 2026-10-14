# Starting-grip gate and renderer prerequisite

Internal failure, no author rejection or game installation involved. Candidate
7611d22cd42153bc15fe7d6b55efadc56b440b4745d425aa88575ba4f6dbfd1a
preserved under review/axe_sword_celebrate_r1/failures/initial_idle_mount.
Actual261 body poses matched the approved source, but the f25 full native grasp
gate rejected overlap/no_crossing. Palm, finger wrap, coverage, thumb and knuckle
criteria passed. The constructor then skipped later grasp observations; no claim
that the failure occurred only at raised frames is justified.

The first checker collected this failure and returned exit0 because it asserted
only source-body/mount equality. The orchestration also failed to inspect the
separate post-check command's nonzero status before launching render. An owned
render started despite failed grasp. Its PID18204/parent28164 and exact owned
command were verified before stopping only that child; foreign Blender workers
were untouched. Candidate/reports/helpers and all dependent frames were moved to
the verified owned failure directory; root logs/workers remain frozen. No partial
frames may be mixed into the corrected package.

Acceptance remains: exact source body/timing, original normal local hands and
fingers, existing fitted shield/hardware, complete axe grip and actual equipped
contact observations, full native multi-angle review, author pending. Do not
alter joint motion or hand geometry to satisfy an instrument.

Investigation: fit_probe.py reproduces the original gate and independently checks
actual radial shaft clearance. Compare the already author-approved horizontal
axe mount with identical body/hand poses. Distinguish a classifier failure from
physical penetration using actual metrics; never weaken thresholds or infer
quality from the gate. Original gate/report are retained before repair.

Correct the local checker to fail after preserving any grasp failure; add the
same prerequisite to the renderer. Keep all approved source scenes immutable.
This is Sol self-audit, not independent review. Physical fitting and author
verdict remain separate from machine checks. No export/install/runtime/game work.

Probe: the initial mount reports palm overlap76.7mm and wrist gap-80.3mm, while
actual radial wrist clearance is+49.47mm, with0wrist/forearm crossing edges.
The signed-nearest-face classification disagrees with actual shaft geometry;
do not call this an observed hand deformation or80mm penetration. The exact
author-approved horizontal axe mount passes all7unchanged criteria, actual
radial wrist clearance+49.55mm, and rigid-grasp checks at25/57/69/93/125/155.
This is the same known signed cap/seam limitation described in earlier grip
cases. No thresholds, geometry, hand or body motion are changed to pass.

repair.py copies only that approved hand-local axe mount. Translation and shaft
axis remain unchanged; native source body/normal local hands are reverified at
all261poses. Maximum actual weapon-vertex movement stays below the existing
120mm camera margin. Fresh gesture/axe-head measurements bind the corrected file.
check_fixed and render_fixed use the shared require_ready prerequisite; the
preserved failed production report is RED/refused. Final GREEN requires the
actual corrected saved report; no mocked geometry is used.
