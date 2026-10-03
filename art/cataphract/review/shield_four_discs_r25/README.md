# Smaller four-disc design, R25

2026-10-03: author says discs and cross on the four-disc design are too big;
the B design is fine and must not change. R23 B-cross assets remain untouched.

Bounded paint-only correction on both R24 four-disc scenes: disc diameter is
reduced 40% (117.6 to 70.56 mm), retaining original 28-sided circular outlines;
cross width reduces from 84 to 50 mm. Square centre offsets remain +/-118 mm,
and the raised cross intersection stays fixed. Cross arms still reach the face
borders. Preserve original gold paint, grain, team field, boss removal, shield
shape/mount, rider/horse and animation. No existing artwork is manually masked.

Reproduce headlessly through `art/varangian/gear/run_blender.ps1`: run R25
`build.py`, `render.py` and `finalize.py`. Run `compose.py` with bundled Python.
Sources are immutable R24 scenes and original Hoplite SVG, identified by hashes.

Checks cover complete-disc projection, original scene preservation, saved gear
hashes, square centres, materials/team flags and all fourteen isolated gear
libraries. Only the two disc assets update; the other twelve library files remain
identical, including both B designs. B acceptance is recorded as catalog metadata
only, then all unselected entries are checked against that baseline.
These are static gear checks, not animation
or game acceptance. Review `discs_before_after_r25.jpg` and
`discs_smaller_red_blue_r25.jpg`. Author accepted the shown disc size and
cross width with “Perfect” on 2026-10-03. Approval covers these shield designs;
it does not certify the full unit's animations or in-game appearance.
Nothing exported as sprites or installed in-game.
