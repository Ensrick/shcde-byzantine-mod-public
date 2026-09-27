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
`ByzantineUnits.ByzantineCheerApi` bridge synchronously starts the other known native
victory blocks for **tagged and ordinary** Archers, Swordsmen and Knights (GM 18/42/44).
The original idle request remains cached and is repainted when the audition ends, an order
changes, a renderer is recycled, or the editor leaves troop placement.

The Horse Archer, Arabian Grenadier and Bedouin Healer carriers have no authored victory
block. The Bedouin Skirmisher's victory state repeats its normal idle. Border Rider, Fire
Siphoner, Icon Bearer and Vanguard therefore remain in their native idle during this
comparison. Other stock military carriers are not yet mapped; do not describe this as a
literal all-troop Cheer in a release. Add a carrier only after documenting and checking its
real victory frame table. Live editor QA has not run.
