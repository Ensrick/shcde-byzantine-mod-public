# Sentinel diamond size trim R15

Author feedback on R14: "Slirhglty too big" (slightly too big).
Apply a modest 10% reduction to both diamond diagonals, retaining twelve,
center radius .680, gold #e2cf74 and phase +Y. New half lengths .162 radial
and .1035 tangential replace .180/.115; aspect ratio and placement unchanged.
The amount is a local visual trial, pending review; no other design is changed.

Protected: shield/rim/grip/cap/mount/body/gear geometry, original UVs,
pose/fingers, rig/actions, team face flags and the six accepted shield patterns.
Scope remains the 178 outward paint faces/122 front vertices verified earlier.
Base geometry: accepted R10 SHA256
78a6e4b95642d48ae519bd94e1667a0b503f2214ea8491e45a622698ab0d4044.
Exact R14 scene/vector artwork hashes are recorded in layout.json.

Reproduce with Python prepare.py; run.ps1 build.py -Extra diamond_ring, then
review.py and native.py -Extra @('diamond_ring','red') and blue; audit.py.
Each headless Blender process uses 2 threads, BelowNormal and Cycles atlas
lighting. compose.py builds matched before/after and red/blue sheets, freezes
inputs and updates the seven-option review registry. Static material-only checks;
no motion, sprite, runtime or randomizer changes. Appearance pending review.

Local lesson: when placement/shape are unchanged by the latest request, trim
both diagonals together rather than reopening ring radius or motif count.

Later author acceptance, 2026-10-02: "Yes, that's good! Let's use that".
approval.json records the exact R15 diamond hash. APPROVED_PATTERNS.json is the
author-approved seven-option inventory; the original manifest remains a frozen
pre-approval review record. record_approval.py reproduces that scoped tracking.
ADDITIONAL_PATTERN_IDEAS.md records research proposals only, with sources.
