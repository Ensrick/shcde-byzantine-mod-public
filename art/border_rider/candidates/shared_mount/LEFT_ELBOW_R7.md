# Border Rider R7: left elbow clearance

**Author verdict:** wrist rejected ("His wrist is now bent the opposite way").
The zero calibration scalar below did not establish a visibly straight wrist.
See [R8](WRIST_R8.md) for the bounded correction. Historical measurements and
the immutable R7 recipe remain here; they are not current approval.

Author: "Grand! Now I can also clearly see his left elbow is clipping inside his
body too." The R6 right-arm correction and matte brown body armor are accepted
for this continuation; that approval does not certify unrelated actions or kit.

Preservation baseline: R6 (`7eb8c12`), assembled from the original Warrior maps,
the shorter R5 right-hip quiver and the shared Kenchoo horse. This remains a
procedural mounted idle, not a native human-authored riding clip. Original
human-authored rig/mesh and grip shape remain the source; the R6 checkpoint is a
preservation baseline, not a general anatomical quality benchmark.

## Scope

Allowed: left shoulder/forearm chain rotations needed to bring the elbow clear
of the chest, a 100 mm outward hand target correction, and the hand/bow turning
together for a straight wrist and clear equipment. Protected: palm-to-bow grip transform,
all 20 original left-hand descendant local matrices, every bone outside the left
upper-arm subtree, R6 right-arm correction, geometry, UVs, all materials, quiver,
horse, saddle, spear and timing. The left hand stays on the original bow grip.

The first outward-only pole corrections retained forearm/chest contact. A fixed
hand/bow trial with a forward elbow bias cleared the neutral forearm, but the
upper sleeve still disappeared into the torso in the side view and later samples
retained contact. **Rejected locally**, not sent as a finished correction. Its
manifest and side images are retained under `_work/left_elbow_fixed_hand_rejected`.

The next candidate uses a character-relative elbow guide `(0.12, -0.03, -0.26)`
(outward, forward, down) before projection and the two-bone solve. These are guide
inputs, not elbow displacement. This takes the elbow outside the chest, but the
old palm orientation would bend the wrist approximately 80 degrees. The hand is
therefore turned to the existing calibrated straight-wrist frame and the bow is
transformed by exactly the same hand delta. The palm-to-bow grip stays fixed and
the original curled fingers are untouched. The initial fixed-wrist variant had
bow/horse and bow/outfit contact despite the improved elbow. Its manifest and
turnaround are retained under `_work/left_elbow_fixed_wrist_bow_collision`.

The revised candidate shifts the left-hand target outward 100 mm and adds -40
degrees of forearm pronation around the forearm's own longitudinal axis. This
turns the hand and bow together while preserving finger-local matrices and bone
scale. It permits a smaller hand displacement than the tested 180 mm no-roll
alternative. The bow holding angle changes; the complete hold needs visual
review, not just a clearance test. The wrist target is fixed to the new position
within each sample, rather than falsely claiming the old world position stayed.
The pose change is applied independently over each of the 32 original
idle samples; it does not compound a previous candidate edit.

## Checks and evidence

`left_elbow_r7.py` supplies `probe`, `review` and `loop` modes. Checks require
nonempty left-arm/forearm/body selections and compare all protected bone matrices
and material graphs. The left forearm is the original bracer surface with >55%
left-arm influence; body triangles have <10% total arm influence. The broader arm
selection also reports sleeve/shoulder garment contacts without labeling them
as a whole-body clearance pass. Fingers retain their local matrices; the chosen
wrist target error and hand turn are recorded per phase. The bow grip matrix is
asserted unchanged relative to the palm on every corrected sample.

**Validator correction:** posed quads can use a different triangulation diagonal
than the bind mesh. The R7 diagnostic derives triangle labels from the current
draped mesh, verifies they match evaluated geometry, and only then applies the
verified source vertex weights. A cached bind triangulation is not valid here.
Original vertex indexing is checked against the actual draped geometry, with no
topology-changing modifiers on that diagnostic outfit. This does not change the
model. It prevents a triangle selection from silently testing the wrong faces.

Four matched static views expose front, true left side, front-left and back-left;
the separate whole-rider still checks the complete figure. The shield is hidden
for these arm diagnostics as in R3–R6. Cycles uses the existing sprite lighting,
red team material and original helmet shader. The loop uses two diagnostic
cameras and the existing 71-entry carrier table at 150 ms per entry (10.65 s).
This is carrier-table playback, not a new live-game trace or eight-facing export.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/left_elbow_r7.py -ScriptArgs review -Tag border_left_elbow_r7_review
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/left_elbow_r7.py -ScriptArgs loop -Tag border_left_elbow_r7_loop
python art/border_rider/candidates/shared_mount/compose_left_elbow_r7.py
```

Output: `art/border_rider/review/left_elbow_r7/`. Per-phase raw counts, wrist
diagnostics, recipe/source hashes and preservation checks are in the review and
loop manifests. Triangle crossings cannot prove continuous clearance or detect
all containment. The wrist scalar is a limited diagnostic, not an anatomical
certificate. Shield fitting, shooting, retrieval and other actions are separate
unfinished work. Author review pending; no sprites exported or installed.

Earlier 32-phase results for the outward elbow with fixed wrist and turned bow:
selected left forearm/body pairs peak at 57 before and **0** after. The broader
arm/body selection still has up to 123 sleeve/shoulder/trim pairs, retained as
raw diagnostic results rather than a full clearance pass. The calibrated wrist
swing diagnostic is zero after the correction; this checks that calibration,
not all anatomical degrees of freedom. All 20 finger-local matrices, every
non-left-arm bone and every material graph match the R6 baseline. Front, true
left, front-left, back-left and whole-figure stills were visually inspected. That
variant was rejected for bow contact; current results are in the new manifests.

## Current candidate result

The 100 mm outward target with -40-degree forearm pronation passed all 32 sampled
left-forearm/body, bow/horse, bow/outfit, bowstring/horse, bowstring/outfit and
bow/slung-spear triangle checks with **zero pairs**. The larger arm/body selection
retains up to 149 sleeve/shoulder/trim pairs; it is not a whole-body clearance
pass. Finger-local matrices, non-left-arm bones and all materials are unchanged,
and corrected arm bone scales match the source. Wrist target error is below
0.001 mm. The scalar wrist diagnostic is zero relative to the existing grip
calibration, not proof of full anatomical validity.

Matched static images now show the entire left upper sleeve and the elbow
outside the torso. The bow sits diagonally upright at the left side, with the
unchanged original mitten hand wrapped around the same grip. The final GIF
renders all 32 samples from two cameras at the original carrier timing.
`package_check.json` verifies total GIF duration, original texture hashes against
R6, current source hashes and all final frame file hashes. The author has not yet
reviewed this R7 appearance; it is not installed.

Process lesson: a clear forearm is not a clear elbow. A fixed grip **relationship**
does not require preserving an invalid world-space holding angle. Inspect the
upper sleeve and complete equipment, preserve the original fingers, solve the
chain with an explicit elbow guide, and move hand and weapon together where a
natural wrist requires it. Test the actual bowstring too. Independent equipment
checks caught both contacts that the initial arm-only check missed.
