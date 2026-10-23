# Human Mameluk Rider voices received23 October2026

All20 requested cues are present. This is a staged audio asset package, not an
installed or playable Mameluk runtime. The current work items still leave unit
export/integration open; there is no registered Mameluk voice consumer to install
this bank into yet. Vanilla Horse Archer and every existing troop bank remain
unchanged. No game, UI or audible playback was launched.

## Source and preparation

The named source is Downloads/MamelukRider.rar, pinned SHA256
bb477766cdfe7d66a7a4150565f82f73ce6f968a55f6a636ea9e7b27aad85a56.
It contains21 WAV entries for20 cues: MameukRider is a consistent filename typo;
the second S6 under the correct spelling is byte-identical and is packed once.
Original named WAV bytes are preserved under source_wavs. The RAR and earlier
Mamluk.rar full-session archive are untouched; the latter is referenced and
hashed without extracting another copy. Older AI takes stay unchanged.

Every source is already mono44100Hz PCM16, with no clipped samples. The20 cues
total29.822seconds. Masters retain every original frame. One uniform+5.710dB
family gain and the established192kHz oversampled peak limiter bring the family
median from-18.80 to-14.385LUFS, near the existing-14LUFS custom troop target.
Worst true peak is-1.49dBTP; clipped samples remain zero. No trimming, denoising,
speed/pitch change, replacement speech or individual clip normalization.

The first calculated+4.800dB gain reached-14.91LUFS after peak limiting and failed
the unchanged-14.6to-13.5 gate. FIRST_GAIN_PROBE.json and the frozen builder under
evidence preserve that measurement/source. The final frozen profile compensates
the one shared gain; all other gates and original recordings remain unchanged.

Mapping uses the actor's supplied filenames and the22October bilingual script.
No independent transcription or listening verdict is asserted. The actor's name
for credits has not been supplied here. ClipIndex.csv includes the intended
Arabic/English and exact native slot for every clip.

## Files and checks

- masters contains20 canonically named MamelukRider WAVs.
- pack/MamelukRiderVoices.dat holds all20 decoded PCM payloads in the existing
  Byzantine voice-container layout, with separate Mameluk identity constants.
- pack/MamelukRiderVoices.json lists source slots and WAV hashes.
- PREPARATION.json records source/tool/archive hashes, every clip's levels and
  frame counts, the gain, duplicate check and20 full saved-bank PCM readbacks.

Reproduce with the bundled workspace Python and prepare.py. It reuses the
existing FFmpeg binary from Python313/imageio_ffmpeg, without installing tools
or changing any environment. A pinned source hash, safe archive member allowlist,
CRC checks, actual-output FreeSpace gate and changed-output refusal guard writes.

## Runtime handoff

The future exact-unit loader needs magic MMLKVOX1 and SHA256 key material
ByzantineMod/MamelukRiderVoices/v1. Layout matches BorderRiderVoicePack.cs:8-byte
magic, int32 count, then length-prefixed ASCII name, int32 sample rate, uint16
channels, int32 frame count,16-byte nonce, int32 payload length and encoded PCM.
The keystream is the project's existing obfuscation scheme, not DRM/security.

Route19 native Ahorse command filenames only when the unit is our distinct
Mameluk identity; never replace the global Ahorse WAVs or all carrier type74.
Play Recruit1 through the separate exact-unit recruitment callback. There are
no new victory, wall, mount/dismount, per-hit or weapon-specific speech banks.
The same20 clips serve both armor styles and saber/lance loadouts. Runtime
registration, coexistence checks, committed installation and silent actual-game
launch verification must precede a user in-game test. Listening remains with
the author after integration. No runtime work is claimed complete by this pack.
