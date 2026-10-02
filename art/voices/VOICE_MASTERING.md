# Installed troop voice levels

The author reported on 2026-10-02 that the custom voices sounded quiet against
native troops. All six currently recorded families (140 clips) now share a
median integrated loudness target of -14 LUFS. Stock Pikemen and Swordsmen
measured about -15.5 and -15.3 LUFS; the target gives the custom cast some
presence above that reference. This remains subject to the author's listening.

| Family | Clips | Additional uniform gain | Before median | After median |
| --- | ---: | ---: | ---: | ---: |
| Hoplite | 27 | +5.31 dB | -18.17 LUFS | -14.09 LUFS |
| Sentinel | 25 | +0.80 dB | -14.80 LUFS | -14.12 LUFS |
| Vanguard | 24 | +3.63 dB | -16.54 LUFS | -14.11 LUFS |
| Varangian | 20 | +8.86 dB | -21.59 LUFS | -14.11 LUFS |
| Icon Bearer | 24 | +0.20 dB | -14.20 LUFS | -14.00 LUFS |
| Border Rider | 20 | +2.66 dB | -15.54 LUFS | -14.07 LUFS |

These gains are relative to the WAVs at Git baseline
`4670ff19e2ed8c458a2e79dab8e3daa1825f82df`. That baseline contains the October
Varangian rerecording and the earlier Border Rider +7.1 dB correction.
Source MP3s remain unchanged. Each unit gets one gain for its whole set, keeping
soft dismissal delivery and differing command/attack delivery. Peaks are
limited after oversampling to 192 kHz, then the audio returns to mono 44.1 kHz
signed16 PCM. Measured true peaks stay at or below -1.5 dBTP; the verification
ceiling is -1 dBTP. Every clip retains its baseline frame count with zero
clipped samples. No silence is removed and no clip is individually normalized.

## Reproduction and provenance

Run `py -3.13 -B art/voices/master_roster.py` to reproduce the mastered WAVs and
all six DAT/JSON banks. `mastering_profiles.json` records the fixed gains.
The script reads the pinned WAVs from Git, so repeated runs do not accumulate
gain. It refuses unknown WAV changes; new takes need a reviewed baseline/profile
update before mastering. `--calibrate` finds the family gains against the target.
The raw conversion scripts remain the source-decode stage, and can overwrite
final levels if used alone. Finish with the roster mastering step for this set.

Each unit's `VoiceMastering.json` records input/output WAV hashes, frames and
measured loudness/true peak. `VoiceSources.json` files describe the original
decode provenance. `loudness_before_20261002.json` compares each native family
and custom set; `loudness_mastered_20261002.json` records all final clip levels.
Measurements use the installed FFmpeg loudnorm analyzer's input statistics.

`py -3.13 -B art/voices/master_roster.py --verify` compares the full decoded
payload of all 140 clips with their hashed WAV masters. Add
`--installed-game <game path>` to inspect installed banks. The voice-only
PreviewChecks and UnitsChecks also validate closed native mappings and the
production DAT parsers for Border Rider and all four units-plugin families.

## Playback and installation

The inspected game's MyAudioManager applies `UnitSpeechVolume * MasterVolume`
to both native troop speech and our custom speech. The custom clip loaders
decode signed16 PCM without extra attenuation. No automatic per-clip loudness
normalization was found in that path. ReduceMusicVolumeForSpeech reduces music
while speech plays. No game settings are changed by this correction.

Build the two check projects, then use
`runtime/install_voice_roster_levels.ps1 -DryRun`. Run it without -DryRun with
the game closed to replace the six banks. It backs them up, checks every decoded
clip, and hashes all other BepInEx plugin/config files before and after. Both
runtime DLLs, sprites, armor/combat effects and settings are protected. It never
launches the game. Deployment evidence is in
`runtime/voice_roster_level_install.json` after installation.

Installed on 2026-10-02: all 140 decoded clips passed source and installed
verification. The installer retained 1,841 other plugin/config files by SHA-256.
The prior six banks and both installation records are saved in the receipt's
backup folder. No game launch or live audio capture was performed.

Fire Siphoner and Cataphract have no custom voice banks installed yet; their
future recordings should be mastered to the same target. The Lord has no voices.
Offline checks establish file/level integrity, not in-game listening approval.
