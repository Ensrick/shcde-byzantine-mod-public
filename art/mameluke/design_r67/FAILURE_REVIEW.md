# R66 leather-wrap placement review

Author observed a visible bit on the shaft and asked if it was an extension.
The R66 scene/recipe and preview remain frozen at 9892f07d. No installation.

Observed source: joined lance material slot3 forms a32-vertex leather sleeve,
center0.65m. R66 relocated the hand attachment to1.333333m while leaving the
mesh unchanged. The sleeve therefore remained683.333mm behind the current palm.
No shaft extension or seam was added. Contact/hand tests missed the cosmetic
part because they measured palm station and crossings, not grip-wrap position.

R67 permits only translation of those32 sleeve vertices along lance-local Z.
Wood, tip, ferrules, butt, materials, palm, fingers and animation remain unchanged.
`wrap_regression.json` compares exact baseline center, corrected center and
all other vertex coordinates. Each complete action gets its own native geometry
and saved/reopened checks. Historical source is not overwritten.

Author-review pending: sleeve fits under his fist in the corrected previews.
Numeric alignment is not proof of appearance or complete-unit acceptance.
Lesson implemented in the R67 recipe: every visible grip sleeve center must
match the action's semantic hand station, in addition to the prop/palm test.
