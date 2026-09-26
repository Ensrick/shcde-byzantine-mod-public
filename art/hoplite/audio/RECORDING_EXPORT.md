# Hoplite recording export

Use `VOICE_SCRIPT_DRAFT.md` as the recording script. Its direction note and Greek line are deliberately together in one cell so they can be copied together into ElevenLabs. Keep the 26 `Hoplite_*.wav` filenames shown there; the `Pike_*.wav` column identifies the installed counterpart and must not be used to overwrite the installed sounds. The three `Pike_Ladder` files are not referenced by the native Pikeman speech table, so their Hoplite recordings are reserved for a future custom ladder feature.

The installed Pikeman samples are mono, 44,100 Hz, 16-bit PCM WAV. Export or convert the Hoplite recordings to the same format, one line per file. Save finished clips in this directory (`art/hoplite/audio/`). Leave a short clean lead and tail, listen for spoken direction text, and keep the same voice across all clips.

The recruitment line at the end of the script is outside the 26 installed Pikeman filenames. There is no Hoplite victory voice line. Voice routing for exact Hoplites is still to be implemented; the recorded files alone will not play in-game yet. `Hoplite_M5.wav` is the native long-distance move response, while the game has no separately named ordinary wall-order bark for Pikemen.
