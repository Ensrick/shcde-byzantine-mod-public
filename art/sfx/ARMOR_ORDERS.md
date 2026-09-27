# Vanguard and Varangian armor order accents

The five WAVs downloaded on 2026-09-27 are kept in the author's Downloads
folder. `build_armor_order_pack.py` accepts only their recorded SHA-256 hashes,
copies their 48 kHz stereo PCM without trimming or normalization, and writes
`runtime/preview/out/audio/ArmorOrders.dat` plus `ArmorOrders.json`. The DAT is
an ignored local QA output. It contains no game audio, and the installer copies
only the DAT into `BepInEx/plugins/ByzantineUnits/ArmorOrders.dat`.

| Group size | Input WAV | Duration | Playback volume |
| --- | --- | ---: | ---: |
| One | `clanking_of_armor_wh_#1-1790544769780.wav` | 2.0 s | 0.32 |
| One, next variation | `clanking_of_armor_wh_#2-1790544778297.wav` | 2.0 s | 0.32 |
| One, next variation | `clanking_of_armor_wh_#3-1790544783661.wav` | 2.0 s | 0.32 |
| Two | `armor_clanking_while_#1-1790545027398.wav` | 3.2 s | 0.48 |
| Three or more | `armor_clanking_while_#2-1790545037581.wav` | 3.2 s | 0.60 |

The single-unit variations rotate; volume and clip length preserve the native
one/two/many group distinction. Playback uses the game's `MyAudioManager`
SFX channel and pans to the unit's screen position. A 120 ms same-unit guard
keeps one order from stacking two accents. If the ordered unit leaves the view
before the queued clip plays, that order uses centered pan.

The WAV names, timing and 48 kHz format, together with a browser visit to
ElevenLabs Sound Effects immediately before the downloads, strongly indicate
the author generated them there. The files have no embedded creator or licence
metadata. [ElevenLabs' terms](https://elevenlabs.io/terms-of-use) permit
commercial use of output generated on a paid plan; its
[publishing policy](https://help.elevenlabs.io/hc/en-us/articles/13313564601361-Can-I-publish-the-content-I-generate-on-the-platform)
limits free-plan output to noncommercial use with attribution. The account tier
at generation is not recorded in the files. Confirm paid-plan generation before
including this DAT in a public release.

## Native route

Installed `CrusaderDE.dll` calls RVA `0x11C650` from the move-order caller at
`0x195E30`; the Swordsman branch queues positional SFX IDs 173, 174, or 175
for one, two, or at least three selected men. UI target orders call `0x11CC30`,
and building-target and wall/tile-target order feedback calls `0x11C3F0` and
`0x11C490`; all queue the same family. These are `fx/oneswdsmanwalk_01/02`,
`fx/twoswdsmanwalk_01`, and `fx/multswdsmanwalk_01` in the installed managed
SFX catalog. They are one-off order/selection accents, not gait loops. Vanguard
uses the Bedouin Skirmisher carrier, which has no Swordsman walk cue. It gains
the custom accent on these order paths; stock Skirmishers keep native sound.

`ArmorOrderAudioRuntime` guards the installed native function bytes and live
prologues before detouring. It runs the native order code first. For a Varangian
only, it inspects records appended to the native sound queue and changes one
record's ID to FX_NULL if the command, tile, pan/volume flags, Swordsman cue,
mode-1 wrapper, and group size all match. Speech and other SFX records stay
byte-for-byte. The Swordsman cue wrapper at RVA `0x2990` writes mode 1 into the
42-byte queued record; mode 0 belongs to another wrapper and must not match.
The order hooks' second argument is the selected tribe, not a unit ID. The
guarded native selector at RVA `0x18D460` supplies the representative unit and
its current tile, just as the native cue does. Group validation uses the
native `r_UnitHover` selection flag; `r_UnitSelected` can be stale after a group
reselection. The selected tribe is a distinct index whose live record must
belong to the local player; its number is not the local player ID. A returned
unit ID outside the unit array, that tribe, or the local exact group leaves the
native cue untouched.
Every selected local unit must be an exact Vanguard or exact Varangian of the
same family, so mixed stock/custom selections retain native audio. All three
Varangian loadouts share that key. Batch mode and multiplayer leave native
audio untouched. A missing DAT, clip load error, changed native build, or
another detour leaves the feature off or preserves the original cue.
The main thread must also confirm loaded clips, an audio manager, camera, and
map before any Varangian record is silenced. This is a best-effort preflight:
the manager can still disappear between the native order and Unity playback.
The runtime writes each diagnostic reason only once per process, with move,
target, building, wall, exact-group, muted, queued, and played counters. A `cue-NoCue` line
includes the first queued record fields for debugging without changing them.
If a command gives no corresponding `move-hook`, `target-hook`, `building-hook`
or `wall-hook` diagnostic, its cue originates in another route and needs
separate inspection before broader interception.

```powershell
py -3 -B art/sfx/build_armor_order_pack.py
dotnet build runtime/units/ByzantineUnits.csproj -c Release -nologo --no-incremental
dotnet build runtime/units/checks/UnitsChecks.csproj -c Release -nologo --no-incremental
dotnet runtime/units/checks/bin/Release/net9.0/UnitsChecks.dll
```

The offline checks validate source hashes through the builder, DAT structure
and SHA, native function fingerprints, group mapping, and record rewriting
exclusions. They cannot establish audible volume, pan, command timing or
whether every native target-order branch emits a Swordsman cue. Those need
in-game listening after the local candidate is installed.
