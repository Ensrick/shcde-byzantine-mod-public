# Provisional in-game color test R4

Author, 2026-10-11: "Get those in-game before I approve, and we'll use this from
now on if it looks good in-game". This explicitly authorizes a test export and
installation before the usual source-verdict gate. The R3 look and shared
standard remain provisional until the author's in-game verdict.

Scope: current Hoplite, Sentinel, Vanguard kite/triangular and Icon Bearer
shield/standard artwork and the R3 brightness corrections. Preserve actual
installed animation banks, timings, scale, ladder, gameplay and sound policy.
Use the R3 semantic source adapters; no finished-atlas hue guessing or grading.
Full rollout requires complete normal/white companions for every action,
including private Icon Bearer attacks/Cheer and appearance variants. The author
subsequently selected **"Standing/idle color test first"**. The bounded first
test covers all current idle appearances, using eight-facing paired snapshots;
other actions keep their installed art until the full bake is reviewed.

`prepare.py --game GAME --out OUT` freezes actual installed hashes, provider
assemblies and frame tables without changing the game. `render_hoplite.py`
wraps the R50 production action recipe, using R52 warm-gold source materials,
R3 field gain and the semantic white-artwork bank. Old sources and review
outputs stay read-only. Heavy renders live outside the checkout on D:.

Current stage: **standing/idle test INSTALLED2026-10-12** from `b2764241ce0b`.
[Installation receipt](standing_test/install_receipt.json):345 files read back,
751 original asset files unchanged,4605 other plugin/config files preserved,
whole native ABI PASS29 assemblies/8 existing warnings and rollback dry-run PASS.
Preview0.1.10, Units0.1.69, IconController0.1.8, heraldry helper0.1.0. No game
launch or live acceptance. Full paired action bake and author color verdict
remain pending. Do not mark the standard or four work items accepted.

## Standing-first test

`run_standing.py` / `render_standing.py` retain approved first idle poses,
production source adapters, lights, camera, mask and geometry guards. The
resumable queue renders one Vanguard pattern per process: the initial multi-
pattern job hit its existing memory gate; that failed output was preserved.
No resource guard was weakened and no other owner's process was stopped.

`pack_standing.py` uses the unchanged native finisher and ground pivot. It
requires111 gold and65 white groups, eight facings each, exact paired masks,
bounded alpha-edge agreement, and native-pixel atlas round trips. Original
installed tables/PNGs remain unchanged. The helper binds exact original PNG
hash + actual atlas-load folder + carrier sprite name + idle slot interval,
clones the current material
with the corresponding native mask, preserves cutoff/fade/PPU, and selects
white artwork only from the renderer's displayed yellow RGB. The temporary
test holds idle poses at their first source frame. No game state/clock changes.

All four units and both Vanguard shapes are covered, including current shield
patterns and Hoplite beard/clean appearances. Separate assembled-stack,
committed-source, install lock/rollback/readback and author verdict gates still
apply. The separate Sentinel arrow-death report remains open; the bounded
final-assignment observer supplies evidence without changing death art/motion.
