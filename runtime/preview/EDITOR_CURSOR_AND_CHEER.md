# Editor cursor and Cheer preview

The eight Byzantine placement controls belong to the native-style **Place Byzantine Troops**
tab. The old Preview panel now contains only the developer **Cheer** button on troop tabs.

## Placement cursor

`SpriteMapping.SetBodySprite` receives the game's stock carrier frame for the unplaced editor
cursor. The exact armed placement routes are the only identity for these unplaced renderers;
ordinary carrier tools stay stock. The sprite hooks first let the game paint the stock frame,
check that no other mod replaced it, and then use one **normal** private idle frame. They do
not alternate or animate that placeholder:

| Byzantine unit | Private idle slot |
| --- | ---: |
| Hoplite | GM 40 / 192 |
| Sentinel | GM 18 / 688 |
| Vanguard | GM 212 / 984 |
| Border Rider | GM 199 **and** GM 194 / 1200 on both layers |
| Cataphract | GM 44 / 384 |
| Varangian (all three loadouts) | GM 42 / 128 |
| Icon Bearer | GM 209 / 640 |
| Fire Siphoner | GM 196 / 640 |

The game's original cursor sprite and material are saved and restored when the tool is
disarmed. For the Border Rider this includes the horse and rider renderers separately.
Offline checks verify that every staged atlas contains its selected idle frame. The editor
still needs an in-game check after installation, especially for cursor scale and facing.

## Developer Cheer

Cheer is a temporary sprite audition and does not write unit AI state, orders, stats,
owner victory timers or save data. A button press lasts 140 updates at 40 Hz. Idle tagged
Hoplites and ordinary Pikemen show their respective GM 40 victory frames. The optional
`ByzantineUnits.ByzantineCheerApi` bridge synchronously starts other documented native
victory blocks for **tagged and ordinary** Archers, Spearmen, Macemen, Swordsmen and
Knights (GM 18/39/43/42/44). The Spearman uses state 6's 28-entry authored
victory table (GM 39 slots 480-543) from either alert idle 544-559 or relaxed
idle 1688-1719. The Maceman uses state 3's authored victory art (GM 43 slots
352-415) from idle 416-447. Its 31-entry native phase table is condensed into
a 28-entry rise and return for the button's fixed 140-update audition.
The original idle request remains cached and is repainted when the audition ends, an order
changes, a renderer is recycled, or the editor leaves troop placement.

The Crossbowman, Horse Archer, Arabian Grenadier and Bedouin Healer handlers have no
authored victory block. The Bedouin Skirmisher's victory state repeats its normal idle.
The Arabian Swordsman and Bedouin Camel Lancer also choose an idle-frame table in
their victory state rather than a separate cheer block. Border Rider, Fire Siphoner,
Icon Bearer and Vanguard therefore remain in their native idle during this comparison.
Other stock military carriers are not yet mapped; the button does not make literally
every troop cheer. Add a carrier only after documenting and checking its real victory
frame table. Live editor QA has not run.

The offline evidence for Spearman and Maceman is the installed `CrusaderDE.dll`
(SHA-256 `FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`),
unit update entries 24 and 26 at RVA `0x321CB0`, and their state cases at RVA
`0x143400` and `0x146A70`. The byte tables at `0x32EFF0` (Spearman victory)
and `0x32E438` (Maceman victory) supply the phases; their image formulas in the
same handlers supply the GM slots above. This is read-only research, not a game launch.
