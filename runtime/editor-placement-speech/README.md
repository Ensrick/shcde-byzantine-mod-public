# S-EDITOR-03: editor placement must not play recruitment speech

Status: **PROPOSED source correction, not installed**. The author reported that
placing troops in the editor plays their recruitment voice. The desired paid
Imperial Garrison recruitment voice remains.

The current placement hooks explicitly queued a recruit clip for six Units
catalog families and the Border Rider. Hoplite audio subscribed to the editor's
`HoplitePlaced` event and queued the same clip. This change removes only those
editor paths. `TryTagPaidReservation` still queues all six Units families and
the Border Rider; `HoplitePaidReserved` still queues the Hoplite. Normal order,
movement and attack speech mapping is untouched. The editor callbacks still
tag the exact unit and log its placement.

`py -3 runtime/editor-placement-speech/check.py .` follows the eight production
entry paths. Against the pre-change files from HEAD it fails for all eight
editor queues. Against this source it passes, with all eight paid paths retained.
The Units `--voices-only` offline suite builds with zero warnings and passes,
including voice-pack parsing and exact native-file mapping.

The installed game has not changed. A full Units build against the installed
Script Extender 2.14.1 fails in unrelated, pre-existing code using removed
`GameUnit.N00000569` and `N0000019A` members. An isolated Preview build of
both baseline and candidate source fails with the same two removed members
plus two `ushort`-to-`byte` Lord route conversions. The narrow Preview source
diff introduces no new diagnostic class; the baseline and candidate build
outputs are preserved under ignored `_work/editor-placement-speech/`.
The runtime re-baseline must resolve these compile errors before a committed-
source install. Do not copy a dirty build into the shared game.

After a guarded install, the author's acceptance check is: place each of the
eight Byzantine choices from the editor and hear no recruitment line; recruit
each through a paid Garrison purchase and hear its line once. Ordinary stock
troops and Byzantine order speech must remain unchanged. Until then,
S-EDITOR-03 remains open.
