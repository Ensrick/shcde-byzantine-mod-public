# Varangian voice masters

**Source:** the author's ElevenLabs recordings of the Varangian lines (script: [VARANGIAN.md](../../voices/VARANGIAN.md)), 19 named MP3s in Downloads: `Varangian_s1`-`s6`, `m1`-`m5`, `ATKW1`-`ATKW4`, `Disband1` and `Moat1`-`Moat3`. The converter only reads the MP3s and checks each one's SHA-256 before and after conversion.

**Format:** `Varangian_*.wav` in this folder, mono, 44,100 Hz, signed 16-bit PCM, the same as the Hoplite masters. Each WAV keeps its MP3's name, which is the native `Sword_*` carrier name with the `Varangian_` prefix (lower-case `s` and `m`, as in the game). The conversion is a straight decode: nothing is trimmed, normalised or otherwise changed.

**Rebuild:**

```powershell
py -3.13 -m pip install imageio-ffmpeg==0.6.0  # only if ffmpeg is absent
py -3.13 -B art/varangian/audio/convert_downloads.py
py -3.13 -B art/varangian/audio/audit_voices.py  # add --json <path> to save the full report
py -3.13 -B art/varangian/audio/build_voice_pack.py
```

`build_voice_pack.py` writes the deterministic `runtime/preview/out/audio/VarangianVoices.dat` (git-ignored) and a JSON manifest beside it: the 19 Sword lines, plus `Varangian_Recruit1` once it is recorded. It uses the HopliteVoices.dat layout with its own magic and key.

The audit only reads: these masters, the Hoplite masters as the reference set, the game's native `Sword_*.wav` files for length, and each clip's expected Greek line from the current [VARANGIAN.md](../../voices/VARANGIAN.md), so a pause between two phrases of one line is not flagged. It prints its report and writes nothing unless `--json` is given.

**Recruit1 gap:** `Varangian_Recruit1` ("The guard is ready.", a custom line with no native Sword file) is not recorded yet. The converter reports it as missing and converts it once `Varangian_Recruit1.mp3` is in Downloads.

**Runtime route (built and checked offline, not heard in game):** ByzantineUnits installs the DAT as `BepInEx\plugins\ByzantineUnits\VarangianVoices.dat` and registers the native `Sword_` family with its voice API. ByzantinePreview's Hoplite speech route, the only owner of the native speech hooks, plays a Varangian line only for a live, local Swordsman with an exact `byzantine:varangian` tag. Ordinary Swordsmen keep their stock voices, and no game WAV is replaced. The Varangian voices therefore need ByzantinePreview's Hoplite voice runtime to be running (a ByzantinePreview build with c10ba73 or later, with its Hoplite art); without it Varangians keep the Swordsman voice. Details: `runtime/units/README.md`, "Varangian voice".

**Audit, 2026-09-26:**
- No clipped samples.
- `s6`, `m4` and `Moat1` stop while the voice is still sounding on their last word (μου, σταθώ, φτυάρι). The cut is in the source MP3s, not the conversion.
- `Moat2` ("Να σκάψω; Με τι;") has a 0.58 s pause between its two phrases, as expected.
- `ATKW1`-`ATKW4`, `Disband1` and `m5` are 3.6 to 6.7 dB quieter than the Hoplite masters.

All clips are left as recorded for the author to audition.
