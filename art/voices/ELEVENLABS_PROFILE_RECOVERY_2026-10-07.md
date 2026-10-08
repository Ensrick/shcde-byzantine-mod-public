# ElevenLabs voice profiles recovered for Byzantine troop lines

The project retains the original author-downloaded MP3s in `Downloads`, but
their filenames were changed to unit/slot names before conversion. Their MP3
metadata contains no ElevenLabs voice name or ID. The mapping below compares
each batch's download-completion times with the `recently-used-voice-ids` record
in the author's local ElevenLabs browser storage. A last-use time only a few
seconds before the final MP3 in a batch is strong circumstantial evidence; it
is **not** a per-file generation receipt. Public voice listings and the locally
cached voice list supply names where available. Prefer the **voice ID** when
searching ElevenLabs because display names can change.

All times below are America/Chicago local time, October 1–2, 2026.

| Unit | ElevenLabs voice | Voice ID | Last source MP3; last voice use | Confidence |
| --- | --- | --- | --- | --- |
| Hoplite | Elias — Professional | `LjADh1ECU2fAah7OCeE8` | Oct 1 23:50:57; 23:50:48 | High |
| Varangian | Olaf — Clear and Natural | `xF681s0UeE04gsf0mVsJ` | Oct 2 00:15:00; 00:14:52 | High |
| Sentinel | **Unresolved** | **Unresolved** | Oct 2 00:30:04; no isolatable voice-use record | Unknown |
| Border Rider | Eugene — Expressive and calm | `5DAtyqt3LGjv9jkjNVFd` | Oct 2 00:43:26; 00:46:54 | Likely; use follows batch by ~3.5 min |
| Vanguard | Yiannis — Friendly and warm (author's spelling: Yannis) | `2KCRgZhHPaecTJfl6gAl` | Oct 2 00:58:52; 00:58:46 | High for original ID; name identified by author on Oct 8 and new download filename |
| Icon Bearer | Theos — Narrational | `n0vzWypeCK1NlWPVwhOc` | Oct 2 12:32:52; 12:32:43 | High |
| Fire Siphoner | Nikos — Deep and resonant | `QnPbsq4pmOZkrE4RQQCA` | Oct 2 15:17:04; 15:16:55 | High |
| Cataphract | Atlas — Expressive | `ejJ1ETWS2ohLMMeCu1H3` | Oct 2 16:53:45; 16:53:36 | High |

The local cached voice list independently contains `Olaf - Clear` for the
Varangian ID and `Nik... - Deep` for the Fire Siphoner ID. The first name is
expanded by ElevenLabs' [Norwegian voice page](https://elevenlabs.io/text-to-speech/norwegian);
the second by an [indexed ElevenLabs voice listing](https://themoviestudio.app/).
The [Greek voice catalog](https://json2video.com/ai-voices/elevenlabs/languages/greek/)
lists the matching IDs and names for Elias, Eugene, Theos, and Atlas.

`Dimitris` (`oM0rTT4KZZcrSuEN0UnQ`) was used just before the Cataphract
download batch, but Atlas was the voice last used immediately before its final
download. Do **not** label the Cataphract as Dimitris without checking the
individual generation receipts. No voice-use timestamp uniquely identifies
the Sentinel batch. It may have shared a voice with a later unit or the local
recent-voice record may be incomplete; this file does not pick one.

## Author clarification and replacement voices — October 8

The author identifies the Vanguard voice as **Yannis**. The new MP3 download
filename spells the display name **Yiannis — Friendly and warm**. This resolves
the missing display name; the original ID above still comes from the timestamp
comparison, rather than a new per-generation receipt.

The author thinks the original Sentinel may also have used Yiannis but is
uncertain. They explicitly used **Theos — Narrational, Assertive and Warm**
for the new Sentinel replacement recordings. Keep these two facts separate:
Theos is the author's new replacement choice, not a verified identification of
the original Sentinel batch. Icon Bearer's recovered original voice is also
Theos. Generic Theos filenames alone cannot identify the intended unit/slot.

To settle the original Sentinel name and confirm any borderline match, use the
author's ElevenLabs **Text to Speech → History** around the timestamps above.
The official [generation-history API](https://elevenlabs.io/docs/api-reference/history/list)
returns `voice_id`, `voice_name`, and generated `text` for each item. Match the
English/Greek line text and time to the original named MP3 before generating a
replacement. Record the model, speed, stability, similarity, and style settings
from that history entry as well; the saved named MP3s do not expose those
settings.

This is a provenance lookup only. No WAV, voice bank, or game installation was
changed.
