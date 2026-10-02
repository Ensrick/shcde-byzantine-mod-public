# Border Rider approved Greek recordings

Current WAV/runtime levels use the [shared roster mastering](../../voices/VOICE_MASTERING.md)
pass. VoiceMastering.json records final hashes, loudness and unchanged frame
counts; source-conversion and earlier level audits below retain their provenance.

The author supplied all 20 R2 MP3s on 2026-10-02, named to match
[the approved script](../../voices/BORDER_RIDER.md). The originals remain in
Downloads and are never edited.

Run `py -3.13 -B art/border_rider/audio/prepare_recordings.py` to convert the
recordings to mono 44.1 kHz signed-16 PCM WAV masters and generate
`runtime/preview/out/audio/BorderRiderVoices.dat` with its JSON manifest.
The 43.4-second pack uses +7.1 dB uniform gain and a -1 dBFS sample-peak
ceiling, with a 5 ms lookahead limiter and latency compensation. No trimming
or silence removal is applied; every clip retains its original frame count.
The default correction is reproducible from the unchanged original MP3s.
There are zero clipped PCM samples. Source and processed-master hashes and
before/after levels are in BorderRiderVoiceSources.json.

The author reported quiet speech in game on 2026-10-02. Before correction,
median active speech RMS was -22.5 dBFS, versus -17.4 dBFS for the stock
Horse Archer. The first +5.1 dB correction measured -17.7 dBFS, but the
author still found it a tad quiet in game. The current +7.1 dB correction
measures -16.2 dBFS, about 1.2 dB above the stock comparison. The same gain is applied
to every recording, retaining the softer dismissal and louder attack delivery.
See level_comparison_before.json and level_correction_audit.json for measurements.

The current game's Assembly-CSharp.dll was inspected with ILSpy on 2026-10-02.
MyAudioManager.LoadClip and updateSpeechVolumeFromSettings multiply unit speech
by UnitSpeechVolume and MasterVolume. Both native troops and our custom route
use this category; custom PCM decoding adds no further attenuation. The saved
settings had unit speech at 1.0, master at 0.2, and music at 0.0. These settings
were left unchanged. No per-clip normalization or speech distance attenuation
was found in the inspected path. ReduceMusicVolumeForSpeech ducks music,
not speech. SFXManager.playSpeech ignores its incoming float volume argument,
so the custom detour omitting that argument does not introduce a volume difference.
This is a code/settings audit, not a measurement of live speaker output.

ByzantinePreview maps all 19 native Ahorse_ speech slots one-to-one.
Only a saved, live, local Border Rider identity can use the replacement.
Stock Horse Archers, other players and multiplayer retain native speech.
Recruit1 uses a verified paid Garrison reservation or exact editor placement;
the Unity-thread callback rechecks owner, global identity and carrier and
coalesces burst recruitment with a 1.25-second cooldown. No stock WAV is overwritten.

PreviewChecks uses the production parser and verifies the native inventory,
malformed-container rejection and decoded PCM equality to every WAV master.
The narrow installer changes only the preview DLL and this DAT, preserving all
art, other audio banks, config and the reproduced installed runtime baseline.
See runtime/preview/border_rider_voice_install.json for deployment and backup.
Offline verification does not establish live listening approval.

For a level-only update, use
`runtime/preview/install_border_rider_voice_levels.ps1 -DryRun`, then the same
command without -DryRun after the game is closed. It replaces only this DAT,
backs up the old bank and receipt, verifies decoded PCM against all 20 masters,
and preserves the installed preview DLL, art, other audio banks and config.
The louder bank was installed on 2026-10-02 and passed source and installed
checks. See runtime/preview/border_rider_voice_level_install.json for backup,
checksum and retained-file evidence. Listening approval of this correction is pending.

