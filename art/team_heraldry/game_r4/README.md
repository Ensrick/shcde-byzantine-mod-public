# Provisional in-game color test R4

Author, 2026-10-11: "Get those in-game before I approve, and we'll use this from
now on if it looks good in-game". This explicitly authorizes a test export and
installation before the usual source-verdict gate. The R3 look and shared
standard remain provisional until the author's in-game verdict.

Scope: current Hoplite, Sentinel, Vanguard kite/triangular and Icon Bearer
shield/standard artwork and the R3 brightness corrections. Preserve actual
installed animation banks, timings, scale, ladder, gameplay and sound policy.
Use the R3 semantic source adapters; no finished-atlas hue guessing or grading.
All normal/white companions must be complete for each promoted unit, including
private Icon Bearer attacks/Cheer and appearance variants.

`prepare.py --game GAME --out OUT` freezes actual installed hashes, provider
assemblies and frame tables without changing the game. `render_hoplite.py`
wraps the R50 production action recipe, using R52 warm-gold source materials,
R3 field gain and the semantic white-artwork bank. Old sources and review
outputs stay read-only. Heavy renders live outside the checkout on D:.

Current stage: export preparation. No game bytes installed by R4 yet. Full
paired export, runtime integration, committed installation, fresh dependency
checks, lock/rollback, whole-install ABI/readback and author live verdict are
separate remaining stages. Do not mark the standard or four work items accepted.
