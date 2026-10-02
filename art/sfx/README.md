# Spear-hit sound QA candidate

The author supplied 23 weapon-effect WAVs in Downloads on 2026-09-26: six
`wooden_spears_in_com_*` (3 s each), thirteen sword/blade clang files (1–2 s),
and four bow/arrow files (1 s). All are 48 kHz, stereo, signed 16-bit PCM.
Their RIFF metadata contains only `ISFT=Lavf59.27.100`; no provider, creator,
license, or redistribution grant is embedded. The source WAVs and resulting
`SpearImpacts.dat` therefore stay in ignored local output for game QA. Verify
their provenance and terms before distributing the audio pack with a public mod.

The three-second spear files contain multiple strikes. Playing one whole file
on every attack would produce several false impacts, so
`build_spear_impact_pack.py` extracts 16 distinct impact crops from all six
author-supplied WAVs, using quiet-separated bursts and excluding multi-burst
endings/doublets. It trims leading silence to 3 ms of pre-roll, downmixes to
mono, fades the edges and limits peak level. The output is a sixteen-clip PCM DAT with a
manifest of exact source filenames, SHA-256 hashes, and crop points. The script
does not modify Downloads.

```powershell
py -B art/sfx/build_spear_impact_pack.py
py -B art/sfx/check_spear_impact_pack.py
```

Local output: `runtime/preview/out/audio/SpearImpacts.dat`, `.json`, and
`SpearImpacts_review.wav` (the sixteen crops in sequence, separated by a quarter
second of silence for listening).
The preview installer should copy the DAT only to
`BepInEx/plugins/ByzantinePreview/SpearAudio/SpearImpacts.dat`; no stock SFX
file is replaced. The new runtime source is
`runtime/preview/src/SpearImpactAudioRuntime.cs`. It creates Unity clips in
memory from the DAT, so the game folder holds no separate WAVs.

## Event route and scope

The Script Extender's `OnUnitTakeMeleeDamage` **Pre** event is used only to
observe a native attack. The game handles damage and its original target
reaction/death sounds unchanged. A cue is queued only when the attacker is
alive, in melee state 106, on an advanced animation frame with a target, and
at a measured contact counter. The small DAT sample plays from the main
thread only while that exact attacker is visible, with screen-position pan.
There is no change to buildings, arrows, projectiles, voices, or multiplayer.

Updated 2026-10-01 after author feedback: the earlier selector used global ID
plus the fixed contact counter, so a Hoplite repeated one clip. Each attacker now
uses its own shuffled bank, visiting every clip once before reshuffling and
avoiding an adjacent repeat at a bank boundary. Event deduplication remains.
Waveform checks bound levels, fades, and contact onset within 30 ms; they do not
certify a listening verdict. Live sound quality/crowd mix remains author QA.

| Attacker | Carrier | Contact counters | Scope |
|---|---|---:|---|
| Spearman | Native type 24 | 6 | Every stock Spearman |
| Pikeman / Hoplite | Native type 25 | 3 | Stock Pikemen and exact Hoplites |
| Camel Lancer | Native type 78 | 13, 29 | Every stock Camel Lancer |
| Border Rider | Native Horse Archer type 74 | 7, 16 | Exact Border Rider global IDs only; stock Horse Archers excluded |

These counters were checked against installed `CrusaderDE.dll` state-machine
calls to the target-hit routine at RVAs `0x1443EC`, `0x1467CA`, `0x173A74`,
and `0x16EEC5` (the Horse Archer analysis is in
`art/hoplite/CARRIER_HORSE_ARCHER.md`). The first three machine-code sites
specifically compare animation counter 6, 3, and 13/29, respectively.
The native target-hit routine (`0x196D30`) can be silent on an ordinary
nonfatal attack; the extra DAT cue provides the spear's weapon contact while
leaving the native sound alone.

The installed enum has no separate Arabian Lancer unit type; Camel Lancer is
the only native type named Lancer. Knights have a lance *visual* family but
retain a sword-style state/audio route, so this patch does not apply to every
Knight. The Bedouin Heavy Camel's weapon/contact animation has not been
verified and is also excluded. The user's sword and bow WAVs were inventoried
but are not routed by this spear-only candidate; their native bow and steel
sounds remain in place.

Compiled offline with zero warnings. Timing, loudness, crowd mix, and effect
quality need an in-game listen. Automated checks can prove that the DAT and
event wiring are valid, but cannot confirm how the thud feels during combat.
