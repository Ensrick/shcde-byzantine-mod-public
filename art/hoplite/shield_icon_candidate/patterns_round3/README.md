# Shield-wide cross revision

Author request: extend both cross patterns end-to-end on the shield face, move
the disks and B symbols to fit, show a preview, then return to game-ready export.
The R2 scenes remain immutable. This revision changes paint material slot 0 only.

`face_probe.json` records the actual paint mesh boundary. Cross arms extend past
the four face extrema by 3 mm so their paint meets the rim without a team-colored
gap. Arm widths remain 22 reference pixels for the tetragrammatic cross and
84 mm for the four-disc cross. The fixed-point layout places each symbol halfway
between the cross edge and actual 48-vertex shield-face boundary on both axes.

B outlines are traced from the same unmodified user-supplied `images4.jpg`, using
the R2 gold threshold, one-pixel rows and uniform physical scale. The four
cropped glyphs retain their orientation and shape; only their locations change.
Source attribution/license uncertainty is inherited from the R2 contract.
The four discs retain the Icon Bearer emblem's 28-sided shape and 58.8 mm radius.
Neither source photo nor Icon Bearer assets are edited.

`audit.json` records fresh source/candidate reopen comparisons of the protected
geometry, UVs, weights, transforms/mounts, modifiers, all rig/finger channels,
other materials and source motion hashes. `layout_checks.json` records spacing
residuals. `package.py` verifies fixed gold and changing team-field pixels from
fresh rendered red/blue proofs. Detail, equipped body and all eight native
facings were inspected. The requested preview was delivered before resuming
export; a separate post-preview author approval is not claimed.

Reproduce with the bundled Python `prepare.py`, hidden headless `render.ps1`
(build, audit and render), then Python `package.py`. Preview output is under
`art/hoplite/review/shield_cross_round3_2026-10-01/`.
