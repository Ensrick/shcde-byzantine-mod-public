# Left fist surface restoration R1

Author: “Just as I suspected, the arm and fist are deformed and the shield isn't
properly resting on the forearm.” Then: “Mainly the fist.” Priority is the actual
left fist, before shield refitting or rejected separate idle revisions.

Frozen source is the rejected shield adjustment R2 candidate. This is a
preservation checkpoint and diagnostic, not an approved idle or fist.
FAILED_BASELINE.json pins source and the exact displayed inner-arm images.

`audit.py` reproduces the visible fist loss: Male_Peasant_Arms has 1,103 native
hand-weighted vertices on each side. The current clothing visibility mask
removes 194 on the left, leaving 909, while only 36 are masked on the right.
Disabling the mask restores the actual complete original skin with unchanged
posed bounds. Earlier pose/skin preservation did not establish mask completeness
or correctness of the left hand silhouette.

`build_check.py` restores those 194 left-hand entries in the existing clothing
visibility group. It retains the original human glove topology, vertices,
skinning, UVs and materials; no hand shape generation or finger/wrist rotation.
All unrelated mask entries, right hand/weapon and equipment transforms remain
exact. Saved readback checks the original whole pose/object transforms and actual
skin at five diagnostic phases. It does not certify a complete new animation.

`render.py` produces matched original/candidate front-oblique, back-oblique and
side closeups with production materials. Shield/cloak/torso are hidden only for
these diagnostic renders; source and saved candidate keep their equipment. The
existing bracer is retained. Render receipt pins exact source/media hashes.

The first mask-only result is a partial checkpoint, preserved unchanged in
MASK_ONLY_CHECKPOINT.json. All six close views were inspected: surface holes
closed, but the fist still folded back into the bracer. Its wrist-to-knuckle
direction made about117degrees with the elbow-to-wrist direction. The actual
complete hand/bracer screening found149 sampled surface intersections.

`wrist_check_b.py` produces a separate **candidate_b.blend**: original glove and
finger curl retained, whole left hand reoriented with a native quaternion through
a copied action. Wrist position/length/scale, original finger-local matrices,
all other bone poses/equipment mounts and all geometry/weights/UVs/material
slots are preserved. Five saved-file phases measure about15degrees geometric
palm/forearm alignment,1,018 pure hand vertices preserving their hand-local skin,
and0 actual selected hand/bracer intersections. This does not establish clinical
ROM, continuous collision safety or a complete new motion.

`render_b.py` renders matched original/B views with a wider fixed camera to keep
both old and new fist fully in frame. `package_b.py` binds those exact PNGs to
labelled comparisons; no stale A frames are reused as B output. Visual review
and author verdict remain required. Shield support, full cloth/motion/fitting
and rejected R2 idles remain OPEN; no shield refit or new idle claimed.

Production-path finding: gear/armour.py::shown_mask starts with owned hand
vertices but subsequently removes those classified as protruding through armor.
The present saved mask is the direct reproduced failure. Historical builder
inputs were not rerun to prove the exact194 generator removals. A later wear
rebuild can replace this group; freeze/read back the selected corrected hand
mask or apply this semantic restoration after rebuilding, rather than treating
an unchanged finger pose as a complete-hand preservation check. The shared gear
recipe has not been modified. No export/install/runtime/game changes.

Final static review: all three B matched native comparison images inspected, with visible complete glove and aligned wrist. VISUAL_REVIEW.json records actual coverage; REVIEW_RECEIPT.json freezes source/check/media evidence and limits. Candidate B is pending author review. Shield fitting and new weighted idles remain next/open.
