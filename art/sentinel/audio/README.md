# Sentinel recordings — R2

Current WAV/runtime levels use the [shared roster mastering](../../voices/VOICE_MASTERING.md)
pass. VoiceMastering.json records final hashes, loudness and unchanged frame
counts; source-conversion and earlier level audits below retain their provenance.

The author approved the [script](../../voices/SENTINEL.md) and supplied all 25
named MP3s in Downloads on 2026-10-02. `prepare_recordings.py` converts them to
mono 44.1 kHz signed-16 PCM WAV masters without changing or trimming the sources,
then builds `runtime/preview/out/audio/SentinelVoices.dat` and its JSON manifest.
`SentinelVoiceSources.json` records source/master SHA-256, duration and PCM levels.
The source audio has 50.4 seconds of dialogue and zero clipped decoded samples.

The runtime registers the `Arch_` speech family through the existing shared voice
bridge. Only a live, locally owned unit with the exact `byzantine:sentinel` tag
receives these recordings. Ordinary Archers and multiplayer retain native speech.
All 24 native Archer slots map by suffix, including pitch lighting and moat work;
the separate recruitment recording plays on our editor placement or a verified
paid Garrison reservation. Playback rechecks the global identity, local owner and
carrier/paid transformation before speaking. Burst placements receive one bark;
pending recruitment is cleared when the map unloads.

Build and deployment:

```powershell
py -3.13 -B art/sentinel/audio/prepare_recordings.py
pwsh -NoProfile -File runtime/units/install_sentinel_voice.ps1 -DryRun
pwsh -NoProfile -File runtime/units/install_sentinel_voice.ps1
```

The voice installer builds only committed source, runs the unit/voice checks,
backs up and replaces only the units DLL, plugin metadata and Sentinel bank,
then checks the installed folder. It preserves all installed unit art, other
voice banks, other plugins and config. It never starts the game. The result is
recorded in `runtime/units/sentinel_voice_install.json`; live listening remains
a separate in-game check. The normal units installer also includes this pack.
