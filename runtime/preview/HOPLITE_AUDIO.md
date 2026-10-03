# Hoplite voice route (preview 0.1.8; R2 recordings installed)

## R2 recording replacement — 2026-10-01

The author requested immediate installation of the new Downloads recordings.
There are 23 new MP3s: six selections, five moves, four attack cries, dismissal,
three ladders, three moat-work responses and recruitment. All 27 runtime slots
now use these new takes. Missing attack filenames are filled by sharing the
four new cries across both native attack families:
`ATKS2 = ATKW2`, `ATKS3 = ATKW3`, `ATKS4 = ATKW4`, and `ATKW1 = ATKS1`.
This mapping was the stated default while awaiting the author's optional preference.
No previous take remains in the bank.

Source MP3s are untouched. [HopliteVoiceSources.json](../../art/hoplite/audio/HopliteVoiceSources.json)
records each slot's source and hashes. Rebuild these masters with:

```powershell
py -3.13 -B art/hoplite/audio/convert_downloads.py --alias Hoplite_ATKS2=Hoplite_ATKW2 --alias Hoplite_ATKS3=Hoplite_ATKW3 --alias Hoplite_ATKS4=Hoplite_ATKW4 --alias Hoplite_ATKW1=Hoplite_ATKS1
py -3.13 -B art/hoplite/audio/audit_voices.py
py -3.13 -B art/hoplite/audio/build_voice_pack.py
```

The installed DAT decodes exactly to all 27 WAV masters (23 distinct recordings).
The PCM audit found zero clipped samples and no level/silence flags; PreviewChecks
passed with the new bank. These are technical checks, not a listening review of
Greek wording or performance. In-game playback/timing remains author QA.
Only `HopliteAudio/HopliteVoices.dat` was replaced; the runtime DLL, ladder routing,
sprite assets, spear-impact bank and config were retained. See
[installation receipt](hoplite_voice_r2_install.json) for hashes and the backup
of the previous installed bank and all previous WAV masters. The game was closed
and was not launched.

## Original voice-bank implementation

The original 27 named MP3 files were converted without modifying the MP3s.
The WAV masters are `art/hoplite/audio/Hoplite_*.wav`: mono, 44,100 Hz, signed
16-bit PCM. The set is the 26 Pikeman speech-family names with the `Hoplite_`
prefix, plus `Hoplite_Recruit1.wav`. There is **no victory voice line**.

Rebuild the masters and DAT:

```powershell
py -3.13 -m pip install imageio-ffmpeg==0.6.0  # only if ffmpeg is absent
py -3.13 -B art/hoplite/audio/convert_downloads.py
py -3.13 -B art/hoplite/audio/audit_voices.py
py -3.13 -B art/hoplite/audio/build_voice_pack.py
```

The converted WAVs stay in `art/hoplite/audio/`. The builder writes the
deterministic 27-clip `runtime/preview/out/audio/HopliteVoices.dat` and a
manifest JSON beside it. The installer copies only that DAT into
`BepInEx/plugins/ByzantinePreview/HopliteAudio/HopliteVoices.dat`.
`HopliteVoicePack` decodes a selected clip in memory for the game's
`MyAudioManager` speech channel; it never writes a playable clip in the game
folder. The DAT's XOR keystream is obfuscation, not security.

`HopliteAudioRuntime` uses the audited `CrusaderDE.dll` speech generation,
queue, and selection entry points (RVA `0x3BC0`, `0xEDF0`, `0x1918A0`). It
checks their original mapped-image hashes **and** live prologues before
installing native detours. The queue substitute is made only while a speaking
Pikeman has a saved, exact Hoplite global ID and belongs to the local player.
Ordinary Pikemen retain their original filename and voice. Each native
`Pike_*` name maps to the same numbered `Hoplite_*` recording, preserving
`M5` as the long-distance response. The native Pikeman ladder table refers
to `Spear_Ladder1–3`; those are mapped to `Hoplite_Ladder1–3` only if the game
actually queues them for an exact Hoplite. Ladder order playback remains
unverified. No wall-order or victory bark has been invented.

The Map Editor button tags an exact Hoplite and queues the recruit line once.
The installed preview also listens for the Imperial Garrison add-on's
`NativePurchaseReserved` receipt. Only `byzantine:hoplite` with a Pikeman
carrier and the same live unit, owner, and Stone Barracks global IDs gains the
Hoplite tag and queues its recruit line. The add-on verifies the payment and
native transition before publishing the receipt. This route has compiled,
passed offline checks, and was installed with the main Hoplite candidate at
2026-09-26 19:48 local. In-game purchase/audio playback remain unverified.
The Unity-frame driver debounces recruitment speech and
avoids stacking clips. The voice route is disabled in multiplayer
and in batch mode. If `RangerPrototype` is installed, its soft dependency
starts it first; because both plugins would otherwise detour the same native
speech entry points, the Hoplite voice guard leaves Ranger's hooks alone and
the Hoplite keeps native Pikeman speech until a shared voice API exists.

**Shared voice families (voice-route, 2026-09-27).** These hooks stay the only native speech owner.
A single-player line that is not an exact Hoplite's may be claimed by a family registered with
ByzantineUnits' `ByzantineVoiceApi`; presently that is the Varangian's `Sword_` family. `src/ByzantineVoiceBridge.cs`
binds to it by reflection, and ByzantineUnits may be absent or load later. Its speaker is the clicked
unit, else the first selected live local unit of the speaking carrier. A claimed line is queued as
`byzvoice:<token>` (at most 57 characters, inside the native 64-byte buffer). The line is played and
loaded through the same `MyAudioManager` path from the family's own pack. Any other line keeps its
native filename. The Hoplite branch is unchanged. See `runtime/units/README.md`, "Varangian voice".

Offline checks:

```powershell
dotnet build runtime/preview/ByzantinePreview.csproj -c Release -nologo --no-incremental
dotnet build runtime/preview/checks/PreviewChecks.csproj -c Release -nologo --no-incremental
dotnet runtime/preview/checks/bin/Release/net9.0/PreviewChecks.dll
py -3.13 -B runtime/preview/tools/check_hoplite_native_voice.py
```

The checks validate game/SE references, the exact route's source guard, the
27 names and DAT headers, and absence of a victory clip. The audio audit
found no clipped PCM samples in any clip. `Hoplite_Moat1.wav` has about 0.65 s
of leading quiet; that file is intentionally left as recorded for the author
to audition. Automated analysis cannot verify whether any ElevenLabs
direction text was spoken. Playback, speech timing, volume, selection changes,
and save/load behavior still need in-game QA; the installer did not launch the game.

## Version note (voice-route, 2026-09-27)

The shared voice-family change (commit c10ba73, described above) made no version edit.
ByzantinePreview's version constant lives in `PreviewPlugin.cs`, which voice-route left to Sol.
The change ships in the first ByzantinePreview version committed after c10ba73, which is Sol's
pending 0.1.8. The then-installed 0.1.7 did not have it; the current 0.1.8 does.

## Spear combat update, 2026-10-02

The installed impact shuffle and exact-Hoplite 2:1 spear/chop kill mix are tracked
in [SPEAR_AUDIO.md](SPEAR_AUDIO.md). These are combat effects; the 27 speech clips
and voice levels were retained.
