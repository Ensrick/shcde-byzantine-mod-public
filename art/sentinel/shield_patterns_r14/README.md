# Sentinel larger inward diamond ring R14

R13 author verdict: "The diamonds are too small, too close to the rim, and too
fshort". R13 layout is superseded, not approved. Keep 12 equally spaced gold
rhombuses with the same radial orientation; enlarge them and move the ring inward.

Local trial: center radius .680 (was .865); radial half length .180 (was .100);
tangential half width .115 (was .085). Each diamond is 80% longer and 35% wider,
2.44x area. Outer tips move from .965 to .860 of the paint radius; inner tips
reach .500. These are implementation choices, pending the author's visual verdict.
Protect count, phase +Y, gold #e2cf74, other six approved designs and all existing
shield/rim/grip/mount/cap/body/gear geometry, original UVs, pose/fingers, rig/actions
and face team assignments. Edit scope remains 178 outward paint faces and their
dedicated pattern UV/shader. Baseline geometry remains accepted R10 SHA256
78a6e4b95642d48ae519bd94e1667a0b503f2214ea8491e45a622698ab0d4044;
exact R13 before scene/art hashes are recorded in layout.json.

Rebuild with Python prepare.py, then run.ps1 build.py -Extra diamond_ring.
Run review.py and native.py with -Extra @('diamond_ring','red') and blue;
run.ps1 audit.py compares saved geometry/material/rig/pose with R10. Python
compose.py builds matched before/after, team color sheets, current inventory and
review tracking. Each render uses a fresh headless Blender process, 2 threads,
BelowNormal, Cycles atlas lighting. Static material review only; no sprite export,
runtime/randomizer edits or motion validation. New appearance remains pending.

Implemented lesson: compare the outermost tips and the full rhombus length,
not just center radius or area increase. The R13 preservation checks passed,
but the author still found the placement crowded against the rim and the marks
too short. R14 separates ring radius, radial length and width as controls.
