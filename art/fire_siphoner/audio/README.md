# Fire Siphoner recordings

The author's 19 approved October 2 MP3 recordings cover all 18 native Agrenadier
speech filenames plus recruitment. Dialogue follows [the R3 script](../../voices/FIRE_SIPHONER.md),
including refusal of moat digging. Original MP3s in Downloads remain unchanged.

Run `py -3.13 -B art/fire_siphoner/audio/prepare_recordings.py` from the repository
to decode, master and pack the recordings. Use `--source <folder>` for another
source location. This reuses the roster's mastering pipeline: one uniform
+3.13 dB gain, oversampled limiter, mono 44.1 kHz signed16 PCM, no silence trim.
The median is -14.07 LUFS; maximum measured true peak is -1.5 dBTP, below the
-1 dBTP verification ceiling. All decoded frame counts are retained, with no
clipped samples. `--calibrate` recomputes the gain for a reviewed recording set.

`FireSiphonerVoiceSources.json` records original and decoded hashes;
`VoiceMastering.json` records final hashes, loudness, peaks and frames. Generated
`FireSiphonerVoices.dat` and its JSON manifest are under `runtime/preview/out/audio`.
The production parser and decoder are checked against every WAV master.

`runtime/units/install_fire_siphoner_voice.ps1 -DryRun` builds the committed
runtime and runs full offline checks. With the game closed, omit `-DryRun` to
install only the units DLL, its metadata and this bank, with backups and checks.
Existing sprite files, other voices, armor effects and settings are retained.
The script never launches the game. Deployment produces
`runtime/units/fire_siphoner_voice_install.json`; in-game listening remains an
author check.
