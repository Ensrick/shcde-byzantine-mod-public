# Icon Bearer approved Greek recordings

Current WAV/runtime levels use the [shared roster mastering](../../voices/VOICE_MASTERING.md)
pass. VoiceMastering.json records final hashes, loudness and unchanged frame
counts; source-conversion and earlier level audits below retain their provenance.

The author supplied all 24 R3 MP3s on 2026-10-02, following the reviewed
[script](../../voices/ICON_BEARER.md). Keep the original Downloads MP3s unchanged.

Run `py -3.13 -B art/icon_bearer/audio/prepare_recordings.py` to create mono
44.1 kHz signed-16 PCM WAV masters and the generated
`runtime/preview/out/audio/IconBearerVoices.dat` and JSON manifest.
No trim, gain or silence removal is applied. The pack contains 53.1 seconds
of audio, with zero clipped PCM samples. IconBearerVoiceSources.json records
source/master hashes and conversion measurements.

ByzantineUnits registers Healer_ with the existing shared voice API. All 23
native speech filenames map one-to-one, including Heal and Moat filenames.
Only saved, live, local byzantine:icon_bearer identities use these recordings.
Ordinary Healers, other players and multiplayer retain native speech.
No stock WAV is overwritten and no gameplay ability is added.
Native Heal playback still depends on the game actually queuing those events;
custom support events would require their own exact-unit callback.

The approved M5 delights in a long march. All three Moat replies proudly
invoke his role as Icon Bearer: he cannot dig moats and does not agree to work.
Recruit1 uses exact editor placement or a verified paid Garrison reservation,
with a Unity-thread identity/owner/carrier recheck, burst coalescing and
a 1.25-second cooldown.

UnitsChecks runs the production parser, checks all installed Healer filenames,
rejects malformed banks and compares decoded PCM to all 24 WAV masters.
install_icon_bearer_voice.ps1 builds committed source and updates only the
units DLL, metadata and this DAT, with backups and retained-file checks.
See runtime/units/icon_bearer_voice_install.json for deployment evidence.
Live listening remains an author review step.
