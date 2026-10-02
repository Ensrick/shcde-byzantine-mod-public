# Border Rider approved Greek recordings

The author supplied all 20 R2 MP3s on 2026-10-02, named to match
[the approved script](../../voices/BORDER_RIDER.md). The originals remain in
Downloads and are never edited.

Run `py -3.13 -B art/border_rider/audio/prepare_recordings.py` to convert the
recordings to mono 44.1 kHz signed-16 PCM WAV masters and generate
`runtime/preview/out/audio/BorderRiderVoices.dat` with its JSON manifest.
No trimming, gain or silence removal is applied. The 43.4-second pack has
zero clipped PCM samples. Source and master hashes are in BorderRiderVoiceSources.json.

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

