# R28 C static endpoint pixel review

Final R28 C visibly corrects the upward folded right-elbow contour identified by the author in rejected R27. This is a proposed single end pose for the human verdict, not author acceptance or animation approval. These findings are from the fresh C renders, rather than transferred from the earlier R28 candidate.

Viewed all six fresh actual PNGs under `art/hoplite/actions/dig_end_pose_r28/out`: `start_review_c/{right,front,front34}/f00001.png` and `end_review_c/{right,front,front34}/f00001.png`, at their native 480 px size. Also inspected enlarged in-memory crops of the actual rejected R27 and final C right-view images; no image or scene files were changed.

Recomputed exact C file hashes:

- `out/hoplite_end_pose_r28_c.blend`: `8ea336d58857e63a61745cdf48639f1c35fcb56db484890693358bf5abc7ffdf`
- `out/end_review_c/render_manifest.json`: `2c97f3dd66cda09f936c5380d5cc41b8f2ca4e2355b64c94fb526d2c74028928`
- `out/start_review_c/render_manifest.json`: `376fb751405df7d4baa255febb6684d66edb3cf5718600c1e62b2d8d3b3a5d7e`

| Feature | Actual pixel finding |
| --- | --- |
| Side-view right elbow contour | R27 had a rounded upward/forward elbow crook and a forearm folding back toward the torso. My earlier R27 review missed that distinction. Final C replaces it with a long, nearly straight sleeve chain running down/front from the shoulder cap to the top grasp. The elbow has a shallow bend; the earlier upward high fold is no longer visible. This judgment comes from the sleeve outline, not the reported joint angle. |
| Front and front34 right arm | Both views support the near-straight reading. The lowered arm points into the forward workspace, with the top hand below and clear of the visor. It does not read as a raised lateral wing or doubled-back forearm. |
| Right wrist and grasp | The cuff meets the hand continuously and the fingers retain a recognizable shaft wrap. No obvious palm inversion, crushed hand shape or exposed wrist gap is visible. The nearby lower arm partly overlaps the chain in the side projection, so the other views remain useful. |
| Left arm and support grasp | The support arm also reads extended. Its sleeve and wrist remain joined, and the hand wraps the narrower support position without an obvious finger distortion. Exact contact orientation and the authored axial slide remain native-inspector evidence, not pixel certification. |
| Tool placement | Right and front34 show a low diagonal shaft reaching the ground. Front projection appears steeper, so the single-pose decision should use all three views. The blade shows surface contact, with no deep burial demonstrated. |
| Body and production outfit | The wide planted stance remains recognizable. The body is lower and farther forward than p14, but does not appear collapsed in these views. Cuirass, coif, red sleeve caps, boots and the equipped back shield remain readable, without an obvious exterior sleeve/cap separation. |

No remaining upward-fold elbow defect or other actionable exterior defect was found in this final C static comparison. No material deterioration in the visible arm or grip fit is apparent compared with the earlier R28 renders. This makes C suitable to show for the author's end-pose decision; it does not establish that the author will accept its exact extension or silhouette.

Limits: one pose cannot prove the route into it, a shove, timing, elbow continuity, recovery or animation quality. The blade currently demonstrates surface contact only. Sleeve coverage, coif and armor conceal interior shoulder interfaces; exact matrices, rest lengths, anatomical bounds and hidden mesh clearance belong to the separate reopened inspector. Numerical checks and hashes are not visual approval. The previous R27 presentability statement is superseded by the author's rejection and the contour comparison above.

No scene, code, authority or game files were edited, and no render job was started for this review.
