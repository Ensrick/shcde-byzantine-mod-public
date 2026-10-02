# Vanguard approved Greek recordings

Current WAV/runtime levels use the [shared roster mastering](../../voices/VOICE_MASTERING.md)
pass. VoiceMastering.json records final hashes, loudness and unchanged frame
counts; source-conversion and earlier level audits below retain their provenance.

The author supplied all 24 R2 MP3s on 2026-10-02, named to match
[the approved script](../../voices/VANGUARD.md). Downloads originals are retained unchanged.

Run `py -3.13 -B art/vanguard/audio/prepare_recordings.py` to convert them to
mono 44.1 kHz signed-16 PCM WAV masters and generate
`runtime/preview/out/audio/VanguardVoices.dat` and its JSON manifest.
No trim, gain or silence removal is applied. The 55.4-second pack has
zero clipped PCM samples. VanguardVoiceSources.json records source/master hashes.

The units runtime registers Bedouin_ with the existing shared voice API.
Every native Skirmisher speech filename maps one-to-one; only saved, live,
local byzantine:vanguard identities use it. Stock Skirmishers, other players
and multiplayer retain native speech. No stock WAV is overwritten.
Recruit1 uses exact editor placement or a verified paid Garrison reservation,
rechecked on the Unity thread with burst coalescing and a 1.25-second cooldown.

UnitsChecks loads the production parser, checks all 23 installed native names,
rejects malformed banks and compares decoded PCM to all 24 WAV masters.
install_vanguard_voice.ps1 builds committed source and changes only the units
DLL, metadata and Vanguard DAT, with backup and retained-file checks.
See runtime/units/vanguard_voice_install.json for deployment evidence.
Live listening remains a separate author check.

