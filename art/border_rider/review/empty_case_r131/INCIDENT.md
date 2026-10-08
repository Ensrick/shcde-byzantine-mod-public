# R131 empty-case mounting diagnostic

Offline draft, no installed version or author rejection. Initial script aborted
before saving: selecting horse vertices fully weighted to Torso2 produced zero.
Read ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md before correction.

Actual original Kenchoo mesh has 437 Torso2-weighted vertices, maximum weight
0.9715656; the skin blends neighboring bones. A presumed rigid skin subset was
an invalid selection. The nonempty-region guard correctly stopped the candidate.
The unchanged original R94 and approved R130 scenes remain checkpoints.

Narrow replacement: fit the complete visible BR_Tack saddle/stirrups surface,
whose original br_common.py saddle socket is transported by native Torso2.
Retain the existing 50-micrometre rigid-fit refusal; do not accept a deforming
subset or widen that guard. Compare every original visible mesh through all
121 saved frames. Assert the empty-case object set contains no duplicate bow
or string; inspect native multi-angle material renders and physical overlaps.

Single-agent self-review. This is mounting evidence, not universal attachment
validation. Continuous draw/stow animation, remaining action/facing coverage,
export/runtime routing and author approval stay open. No game or desktop use.
