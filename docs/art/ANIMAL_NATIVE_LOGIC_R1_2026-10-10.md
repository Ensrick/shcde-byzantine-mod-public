# Wildlife art approval, bear stats and hunter carry — 2026-10-10

Author: “Ok, I think everything is all set, we just need proper logic in-game.”
The current74-clip offline review is accepted for integration; exact media hashes
are in the companion `docs/research/animal_native_logic_r1/AUTHOR_ART_APPROVAL.json`.
No native/export/installed-game acceptance or public asset permission is implied.

Actual installed SH1:DE metadata identifies Bear47, Wolf45, bear sprite bank94.
Read-only native init/damage table audit: bear health20,000, ordinary melee100,
arrow/bolt damage received15,000 each, movement delay1 (Archer/Spearman/Maceman
also1). These are engine integers, not UI HP, damage per swipe or DPS. All native
incoming/outgoing matchups and source hashes preserved in SH1_BEAR_STATS.json.
**Never copy numeric IDs into Crusader: its47 is Camel and45 is Lion.**

Crusader's own hunter bank retains all128 deer-carry frames (16×8), plus128
gazelle-carry frames. They are shown unchanged in
`Downloads/Byzantine Hunter Carry Review R4/index.html`; all directions/cycles,
stored pivots,2× nearest zoom, illustrative timing. Cross-game SH1 frames look
similar but are not decoded-pixel identical; no byte identity is claimed.

Boar contact/retaliation decision kernel passes19 offline cases. No unrestricted
nearest-worker aggression. Exact native predator acquisition is not yet bound;
listening to targeted orders alone can be bypassed by native wildlife AI. The
current animals_r1 plugin remains uninstalled/no sprites/no stats behavior.
Native bear/boar carriers, guarded target-acquisition/simulation tick, actual
collision overlap, hunter confirmed corpse pickup, save/load/birth identity,
carrier-aligned exports and author live testing remain open. Boar public-release
permission remains blocked by existing asset licence evidence.

The authoritative research/implementation sequence, API observations, private
preview failure audit and reproduction commands are in
[companion guide](../../../shcde-landscape-themes/docs/research/animal_native_logic_r1/README.md).
No game or desktop launch; no game files changed. C-LAND-03 remains open.
