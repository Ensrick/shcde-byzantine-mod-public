# Cataphract lance deaths — 2026-10-19

C-03 remains open because matching sprites need fitting and export. This audit
found no selector change that could supply a ready, complete lance-death bank.

All nine inspected installed Cataphract catalogs contain 2,080 rows each. Their
normal slots end at 1,823 and include the two shared death blocks, 1,440–1,631
and 1,632–1,823, with 192 frames each. Neither has a separate lance bank. The
[weapon selector](../../../runtime/units/src/CataphractWeaponSlots.cs) deliberately
leaves these shared slots unchanged and checks frame availability for its other
remaps. The existing `CheckCataphractWeaponSlots` also preserves shared deaths.

The motion already exists: [R94's recorded approval](../../../art/cataphract/review/scale_actions_r94/author_approval.json)
covers the shown ordinary and arrow lance falls, along with the other two shown
actions, for the steel/gilded scale assembly on the Black horse with the floral
round shield. This approval must remain credited. Both preserved native death
scenes exist at their recorded sizes; this audit did not recompute their large
scene hashes or expand that approval to other appearances.

The [R115 fitting preflight](../../../art/cataphract/production/r115/fit_transfer_preflight.json)
records different torso weights and rest binding for both death sources, so
directly copying the current fitted torso coordinates is incompatible. The
[current production record](../../../art/cataphract/production/r115/CURRENT_STAGE.json)
records a completed 576-sprite rest export; the remaining action production and
installation are pending.

The next steps are to fit both existing death motions to a declared matching
appearance, validate the complete actions, and export all eight native facings
with their timing, final hold, pivots, team masks and shadows. A complete bank
contract can then support bounded weapon-aware selection and meaningful checks,
followed by native and author testing. Later shield/iconography work remains
separate. No selector, stats, art, audio or installation changed here.

The finite audit rehashed 18 installed catalog files and inspected the named
source and R94/R114/R115 records. The observed installed Units DLL was
`ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7`.
Catalog metadata establishes slot coverage and recorded provenance; this was
not a pixel inspection, scene evaluation, render, conversion or test execution.
No broader search of historical scratch assets was performed.

The original local audit is identified by SHA-256
`53399509345ee07acf62ae8b751841a61f16e0ac4188a244eccbc28613f93aaf`.
It retains exact catalog/source pins and distinguishes prior scene receipts from
fresh metadata checks.
