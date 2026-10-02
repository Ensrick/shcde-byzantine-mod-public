# Cataphract recordings

The author's 20 approved October 2 MP3s follow the [R4 script](../../voices/CATAPHRACT.md):
six selections, five movement responses, four attack cries, dismissal, three
moat refusals and recruitment. Cavalry cannot dig. Recruitment means
"At your service, my lord!". Original MP3s remain unchanged in Downloads.

Run `py -3.13 -B art/cataphract/audio/prepare_recordings.py` from the repository
to decode, master and pack the original files. `--source <folder>` selects
another source directory. The fixed gain is +4.585 dB, applied uniformly to
the whole set with the shared oversampled limiter. The median is -14.13 LUFS;
maximum measured true peak is -1.5 dBTP. Mono 44.1 kHz signed16 PCM retains
every decoded frame count, with zero clipped samples and no silence trim.
`--calibrate` recalculates the gain for a reviewed recording set.

`CataphractVoiceSources.json` records MP3 and decoded WAV hashes;
`VoiceMastering.json` records final hashes, frames, levels and peaks.
The generated DAT and manifest are under `runtime/preview/out/audio`.
Offline checks compare the production decoder's output to every WAV master
and verify all 19 native Knight filenames, preserving their capitalization.

`runtime/units/install_cataphract_voice.ps1 -DryRun` builds committed source
and verifies the planned DLL, metadata and voice bank. Without `-DryRun`, it
backs up and installs those three files with the game closed, verifies installed
data, and preserves other voices, art, effects and settings. It never starts
the game. Deployment evidence is in `runtime/units/cataphract_voice_install.json`;
live listening remains an author check.
