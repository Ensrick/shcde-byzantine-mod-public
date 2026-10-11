# R93 lower-neck triangle audit

This is a read-only static audit of the collar trial, not approval of the unit or
its animation bank. The actual native source was evaluated before fitting; the
after-fit world coordinates were reconstructed from the emitted fitting receipt.
The receipt's before coordinates match the evaluated source exactly. No model
was saved or changed by this audit.

Run `run_quality.ps1 -Tag native_triangle_quality_v1` to reproduce the checks.
The script opens the frozen R92 source, restores the authored source head/neck,
appends the source lower-neck strip and applies the candidate native pose. It
then uses the hash-pinned collar receipt, rather than performing another fit.
See [machine receipt](triangle_quality_receipt.json) for exact source hashes.

| Check | Result |
|---|---:|
| Evaluated triangles | 3,036 |
| Selected fitting vertices | 376 |
| Triangles touching selected vertices | 666 |
| Before-position reconstruction error | 0 m |
| Newly numerically degenerate triangles | 0 |
| Area collapses below 0.001 of source area | 0 |
| Negative before/after normal-direction dots | 0 |
| Strict nonadjacent self-intersections before / after | 0 / 0 |
| After / before area range | 0.03296–1.61993 |
| Lowest after-fit triangle shape quality | 0.09573 |

These checks do not find collapsed or inverted triangles in this static sample.
The strongest compression leaves a triangle at about 3.3% of its source area:
this is substantial local reshaping, even though no tested crossing was found.
Area or normal preservation alone would not certify a natural neckline.

Intersection tests exclude pairs sharing an original welded-position vertex;
this avoids treating UV-seam and adjacent contact as self-intersection. Therefore
the result is limited to nonadjacent strict crossings and positive-area coplanar
overlaps. It does not certify all neighboring fold behavior, armor clearance,
renderer visibility, motion or the intended anatomical silhouette. Negative
old/new normal direction would indicate rotation, not automatically inversion.

Four naked fitted-collar PNGs and three dressed trial PNGs were independently
opened. The skin bib, side tongue and rear scalp hole are absent in these trials.
The naked images still show a nape shading band; the dressed images hide that
area with mail and crop the helmet peak. Final acceptance therefore still needs
saved-native naked and dressed proofs with the entire helmet in view, after the
normal repair, plus subsequent motion review.

Follow-up: independently opened `normals_v2/right.png` and `back.png`; their
hashes match the emitted normal receipt. The hard nape band is absent in these
two actual images, with a natural transition between skull and neck shading.
See [scoped normal review](normals_v2_independent_review.json). This clears that
observed trial shading defect; saved-native and motion checks remain pending.

Final follow-up: [saved-native review](SAVED_NATIVE_REVIEW.json) independently
opened all 12 canonical images after normal repair and complete helmet framing.
They clear the reported static head/neck defects. The geometric audit remains
limited to its reconstructed fit-trial sample; the visual verdict does not
replace motion, author or game acceptance.
