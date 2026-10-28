# Full Cataphract appearance state

2026-10-28: **offline candidate; not integrated or installed.** The author said
“it worked, we need all the variants.” This accepts the installed first test
and authorizes the next stage. It does not accept a not-yet-installed full pool.

`AppearanceState.cs` is a plugin-owned extension, deliberately outside the dirty
shared Units sources. Its exact unit-global identity, six-coat, weapon, style,
finish and shield choices have a separate versioned/checksummed payload. It
must use its own `ByzantineCataphractTest.Appearance.v1` SE mod-data handler;
do not replace or reinterpret `ByzantineUnits.CataphractHorseCoats`.

New recruits use six coats, both weapons, both matching rider/horse armor styles
and the frozen 23 shield entries. Owner color is read separately at draw time.
Within each aligned84-recruit cycle, each horse/weapon pair occurs seven times:
six regular steel and one fire-gilded. Thus12 are gilded,42 use each weapon and
each coat occurs14 times. Every fresh six-coat bag exhausts; every weapon pair
contains both; every fresh seven-entry finish bag has one gold. Randomized
matching chooses different gold positions, replacing the previous repeated
modulo-seven phase. Each armor-style pair and each flat23-design shield bag
shuffles separately. No claim of equal complete1104-product counts is made.

Existing units from the accepted first test retain Black/steel/scale/round
white-flower and their existing saved weapon. This is the appearance they
actually displayed; the old hidden four-coat state was not drawn by that test.
Import does not consume new recruitment bags. Exact duplicates and ownership
changes do not redraw; actual deletion removes the identity without rewinding
a bag. Save/load preserves all assigned units and all pending bag contents.
Future refills use the current process RNG; the RNG itself is not serialized.
Malformed input is refused atomically and the integration must fail closed.

Run `check.py --attempt N` with the existing Python interpreter. It sets safe
.NET flags only on the child, treats warnings as errors, preserves failed logs
and verifies persistent PATH/default values and types did not change. Checks
compile the actual candidate source; no native/save-handler/graphics behavior
is simulated or certified. Native enrollment must observe exact successful
recruit/editor identities, including offscreen units, and must distinguish old
save migration from new recruitment. Render-order assignment is forbidden.

Art authority and all source hashes are in
`art/cataphract/production/full_variants_20261028/inputs.json`.
Full export, bounded cache, integration, committed upgrade, native launch and
author acceptance remain open. The accepted installed first test is untouched.
