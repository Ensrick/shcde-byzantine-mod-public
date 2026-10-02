# Varangian voice masters

Current WAV/runtime levels use the [shared roster mastering](../../voices/VOICE_MASTERING.md)
pass. VoiceMastering.json records final hashes, loudness and unchanged frame
counts; source-conversion and earlier level audits below retain their provenance.

**Source:** the author's October 1–2 rerecordings of the approved Greek R2 script
([VARANGIAN.md](../../voices/VARANGIAN.md)), 20 named MP3s in Downloads:
`Varangian_s1`-`s6`, `m1`-`m5`, `ATKW1`-`ATKW4`, `Disband1`, `Moat1`-`Moat3`
and `Recruit1`. The converter only reads the MP3s and checks each one's SHA-256
before and after conversion. Source/master hashes, durations and sample peaks
are recorded in VarangianVoiceSources.json. Earlier takes remain in Git history.

**Format:** `Varangian_*.wav` in this folder, mono, 44,100 Hz, signed 16-bit PCM, the same as the Hoplite masters. Each WAV keeps its MP3's name, which is the native `Sword_*` carrier name with the `Varangian_` prefix (lower-case `s` and `m`, as in the game). The conversion is a straight decode: nothing is trimmed, normalised or otherwise changed.

**Rebuild:**

```powershell
py -3.13 -m pip install imageio-ffmpeg==0.6.0  # only if ffmpeg is absent
py -3.13 -B art/varangian/audio/convert_downloads.py
py -3.13 -B art/varangian/audio/audit_voices.py  # add --json <path> to save the full report
py -3.13 -B art/varangian/audio/build_voice_pack.py
```

`build_voice_pack.py` writes the deterministic `runtime/preview/out/audio/VarangianVoices.dat`
(git-ignored) and a JSON manifest beside it: all 19 Sword lines plus
`Varangian_Recruit1`, 43.0 seconds total. It uses the HopliteVoices.dat layout
with its own magic and key. The October audit reports zero clipped samples;
see recording_audit_20261002.json. Recordings are left at their supplied levels.

The audit only reads: these masters, the Hoplite masters as the reference set, the game's native `Sword_*.wav` files for length, and each clip's expected Greek line from the current [VARANGIAN.md](../../voices/VARANGIAN.md), so a pause between two phrases of one line is not flagged. It prints its report and writes nothing unless `--json` is given.

**Recruitment:** `Varangian_Recruit1` ("The guard reports!") is now recorded.
Runtime 0.1.35 queues it only on exact editor placement or verified paid Garrison
reservation. Main-thread playback rechecks the original global ID, owner and
carrier, coalesces bursts, applies a 1.25-second cooldown and clears on map unload.

**Runtime route:** ByzantineUnits installs the DAT as
`BepInEx\plugins\ByzantineUnits\VarangianVoices.dat` and registers the native
`Sword_` family with its voice API. ByzantinePreview's shared speech route plays
the recording only for a live local Swordsman with an exact `byzantine:varangian`
tag. All three Varangian loadouts share the new recordings. Stock Swordsmen,
other players and multiplayer keep native speech; no game WAV is replaced.
The installed ByzantinePreview shared voice bridge is required.

Use `runtime/units/install_varangian_voice.ps1 -DryRun`, then run it without
-DryRun while the game is closed. It builds from committed source and changes
only ByzantineUnits.dll, info.json and VarangianVoices.dat. It backs up the prior
files, verifies source and installed checks, and preserves sprites, other voice
banks, ArmorOrders.dat, the shared armor rules, the preview plugin and config.
The author's stock Swordsman comparison will guide later armor-distribution changes;
Vanguard and Varangian currently share the same five recordings, cycle and volumes.
Offline verification does not establish listening approval.

**Installed, 2026-10-02:** all 20 October recordings and runtime 0.1.35 passed
source and installed checks, including decoded PCM equality and deterministic
rebuild from the masters. The old DAT/runtime/metadata were backed up. The
installer verified that every other units-plugin file and other plugin/config
fingerprint was retained. See runtime/units/varangian_voice_install.json for the
installed checksums and backup. In-game listening approval remains pending.

**Historical audit of the superseded September takes, 2026-09-26:**
- No clipped samples.
- `s6`, `m4` and `Moat1` stop while the voice is still sounding on their last word (μου, σταθώ, φτυάρι). The cut is in the source MP3s, not the conversion.
- `Moat2` ("Να σκάψω; Με τι;") has a 0.58 s pause between its two phrases, as expected.
- `ATKW1`-`ATKW4`, `Disband1` and `m5` are 3.6 to 6.7 dB quieter than the Hoplite masters.

Those findings describe the superseded takes. Consult the October audit for the current pack.
