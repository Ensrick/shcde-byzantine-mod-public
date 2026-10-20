# S-EDITOR-03: editor placement must not play recruitment speech

Status: **Source-fixed; exact candidate built; installed verification pending**.
The held C1 Units `9a49091d` and Preview `6d904c3e` remove editor recruitment
triggers while retaining verified paid recruitment acknowledgements. The live
Units `ee793d47` and Preview `39023361` predate this correction. See the
[current audit](../../docs/issues/remaining-offline-20261019/REPORT.md#s-editor-03-editor-recruitment-speech-status).
Issue #3 remains open until the corrected installation is verified.

The failed baseline placement hooks explicitly queued a recruit clip for six Units
catalog families and the Border Rider. Hoplite audio subscribed to the editor's
`HoplitePlaced` event and queued the same clip. This change removes only those
editor paths. `TryTagPaidReservation` still queues all six Units families and
the Border Rider; `HoplitePaidReserved` still queues the Hoplite. Normal order,
movement and attack speech mapping is untouched. The editor callbacks still
tag the exact unit and log its placement.

## Native-behavior and APIShared contract (author, 2026-10-14)

The recruit line belongs to normal gameplay only. Editor placement must not
play it. The paid route above is a **mod-added acknowledgement** after the
Garrison's audited native purchase and verified exact-unit reservation; it is
not a native troop speech substitution. The installed stock troop voice tables
have no `Recruit1` WAV slot. Do not describe a verified payment receipt as proof
that the game itself requested speech, or play this line for a mere button click,
`MakeTroop` request, rejected purchase, editor spawn, save/load restoration, or
unit conversion. Native select/order/attack speech still comes from the game's
speech dispatcher and is replaced only for the exact tagged speaker.

Serpens's APIShared `GameActionEvents` observes and forwards the managed
`MakeTroop` request. Its accepted/post notifications explicitly are **not** a
native recruitment-success acknowledgement. Integration with APIShared must
preserve the single native purchase, use the verified Garrison receipt for any
custom recruitment acknowledgement, and route native speech through one
cooperating speech owner rather than stacking detours on the same site. Do not
register a second action or trigger another bark from APIShared's request event.
The framework currently has no public speech broker; coexistence and exact
timing remain to be verified before integration or installation.

`py -3 runtime/editor-placement-speech/check.py .` follows the eight production
entry paths. Against the pre-change files from HEAD it fails for all eight
editor queues. Against this source it passes, with all eight paid paths retained.
The Units `--voices-only` offline suite builds with zero warnings and passes,
including voice-pack parsing and exact native-file mapping.

Historical build attempts before the later C1 qualification: a full Units build
against then-installed Script Extender 2.14.1 failed in unrelated code using removed
`GameUnit.N00000569` and `N0000019A` members. An isolated Preview build of
both baseline and candidate source fails with the same two removed members
plus two `ushort`-to-`byte` Lord route conversions. The narrow Preview source
diff introduces no new diagnostic class; the baseline and candidate build
outputs are preserved under ignored `_work/editor-placement-speech/`.
These logs describe the earlier baseline, not the current qualified candidate.
The later C1 compile and method comparisons supersede that compilation blocker;
coordinated deployment and actual runtime/audio verification remain pending.

After a guarded install, the author's acceptance check is: place each of the
eight Byzantine choices from the editor and hear no recruitment line; recruit
each through a successful paid Garrison purchase in normal gameplay and hear
its line at most once per accepted batch. Failed purchases, save/load and
APIShared request observation must not produce a bark. Ordinary stock troops
and Byzantine select/order speech must remain unchanged. Compare the timing
with normal troop recruitment; if the native game emits a corresponding speech
event, prefer substituting at that event to a separate playback call. Until
then, S-EDITOR-03 remains open.
