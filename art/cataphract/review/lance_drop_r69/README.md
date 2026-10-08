# R69 — Cataphract death: spear drop correction

PROPOSED; complete revised three-angle native preview, author spear verdict pending.
Author rejected R68's spear: “The spear lands on the butt, and then
defies physics and spins around on the back end”. Author then confirmed:
“Other than that, the animation seems fine”. Preserve the complete R68 action,
cloth, equipment, fists and materials; change only the released spear's world
trajectory. R68 native scene and review media remain intact as failure evidence.

Source: `D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68/Cataphract_Ordinary_Death_R68_Preview.blend`,
SHA256 `0940aaf8fdefb047819e7fb81f5e742272af387a62ac6bc18eb82d3bd52cd1b2`.
The ordinary fall and garments are accepted in principle; this correction needs
its own author review. No export, installation, game or desktop use.

## Diagnosis and correction

The actual pole mesh runs from z0 at the butt to z3.3m at the tip. R68 passed
that butt-origin object directly to Bullet. R69 uses a private identical hull
translated about its shaft midpoint1.65m, then maps the solved transforms back
to the **original untouched visible mesh**. This approximates a uniform shaft's
mass center; it is not a measurement of this spear's real wood/steel distribution.
Mounted poses1..14 and the release after14 are preserved.

`simulate.py -- --control` repeats the same400-frame solve with the origin at
the butt instead. Shape/world poses, mass, colliders, solver and contact values
are otherwise identical. `origin_only_regression.json` reproduces the defect:
butt moves4.1mm while tip travels2.78m in130..193. The centered version travels
under0.05mm over that interval and lies flat by100. Its raw tip drift153..400
is0.042mm. This is a causal local regression; no global physics guarantee.

Only the released `Cataphract_Lance` world action changes in the saved R69.
No new arm, horse, cloth, plume, shield, finger, material or mesh edits. Actual
physics runs to400 so convergence is inspected independently of the display
hold. The already settled native pose153 is retained153..193 for the corpse.

## Review and regression coverage

`check.py` reopens both exact native files at193 integer and192 half phases.
It compares every visible non-pole evaluated mesh and world transform, all local
rig poses, base mesh/UV/weights, rest rigs and original material node contents.
The source must fail the same shaft-flatness/settling tests the candidate passes.
Floor, tip/butt movement and whole-action interpolation are checked separately.
R68's other385-phase preservation checks remain relevant because that geometry
is preserved exactly. These checks do not certify continuous contact or every
loadout, exported timing or game behavior.

The initial proposed test required under5mm motion from100 onward; it failed
because a flat pole still legitimately slid about2cm before rest. Its code and
stderr are preserved (`initial_check_rejected.py`, private scratch stderr).
The corrected test distinguishes lying flat at100 from settling in130..153;
it keeps the same5mm tolerance for that settling interval and also requires
raw native convergence through400. This changes the observation window rather
than freezing away a spinning pole; both rejected source and candidate are
tested with identical windows. Full rendered motion remains essential.

## Reproduce headlessly

From the repository root, run each script with
`art/varangian/gear/run_blender.ps1 -Script <path> -Tag <unique-log-name>`:

1. `simulate.py` (centered physical solve).
2. `simulate.py` with wrapper `-ScriptArgs '--control'` (butt-origin control).
3. `build.py` (only released pole action in the exact protected scene).
4. `check.py` (saved-source/revised regression and preservation).
5. `render.py` (complete97-frame4.85-second review, three fixed views).

Use `py -3 .../control_report.py` and `py -3 .../compose.py` for reports/media.
Original R68 native scene must remain available at its recorded SHA. Private
physics/native/render output lives under the Cataphract scratch `lance_drop_r69`
directory. Render uses production sprite lights/materials,432px and6 Cycles
samples; the ground is review-only, not saved in the candidate. No raster editing
creates motion. Final held images duplicate the checked static pose153.

## Process lesson

A collision object's origin is a physics dependency, not just an attachment
handle. Long weapons often have their render origin at the grip or butt. Build
a centered collision proxy with a fixed inverse offset instead of moving the
render origin or changing its mount. Measure both endpoints and shaft angle:
near-zero butt/“center” translation does not prove a long prop has settled.
Keep raw dynamics beyond the display hold and test the failed setup with the
same observation window. These are implemented and exercised for this case;
they are not a universal checked long-prop framework.
