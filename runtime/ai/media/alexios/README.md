# Alexios I Komnenos: four talking videos

**Location (2026-12-10):** the Krea originals and the converted copies are in
`D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Alexios_I_Komnenos` (`originals\` = the MP4s, `MANIFEST.csv` = ids and hashes).
A Downloads sort moved them there on 2026-11-09; older lines below that say Downloads mean this folder.

These are the author's four Krea clips for **Alexios I Komnenos**, prepared on
2026-10-09. They are ready for a future custom-lord package; Alexios is not yet
installed, and no `lordmeta.json` message mapping is implied here. Original MP4s
remain unchanged in Downloads. Copies of the converted videos are in
`D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Alexios_I_Komnenos`.

| Expression | VideoPath within a local Alexios lord package | Source cue | Output SHA-256 |
| --- | --- | --- | --- |
| Neutral / thoughtful | `Assets/GUI/Video/alexios_neutral.webm` | looks aside thoughtfully; source suffix `g0crx71aay857f56g5wr` | `80789D1592305006D281000A2C323611C783F994179E017CB01F0F12462C7F53` |
| Confident / victorious | `Assets/GUI/Video/alexios_confident.webm` | celebrates victory; `verqioj3rfe9ocdivo18` | `1E602130B63BFA635BE02890888F7B0B5DEC5ABF2A6610977DB0FF0B6BB551F5` |
| Worried / defeated | `Assets/GUI/Video/alexios_worried.webm` | bows his head in defeat; `ptbcd579msool7maa44d` | `BC76489C2CABEC3A0B2AC6308D4587C10BB7D80E0B09D875D1CE3BD85A4E5DA7` |
| Angry / intimidating | `Assets/GUI/Video/alexios_angry.webm` | raises his sword; `rb0crcohv4gz5rxz11wm` | `39D1092E2F70EEE7CB0B447C16A31BE52A41618A8580AECA5B1442A32D7E4BB1` |

All four outputs are **348 × 348 VP8 WebM at 30 fps, video-only**. Neutral,
confident and worried are 4.00 seconds; angry is 5.00 seconds. They were scaled
from square 640 × 640, 24 fps MP4s with Lanczos. Their AAC audio streams and
source metadata were removed. Each complete WebM decoded headlessly; late
frames were inspected for recognizable expression and framing. The repository
and Downloads copies have matching SHA-256 hashes.

When building Alexios's package, copy this `Override/` tree into his lord folder
and use the relative `VideoPath` strings above in `lordmeta.json` with
`AssetMode: Local`. Multiple message events may reuse an expression video; put
speech in separate `AudioPath` entries. Choose the event-to-expression mapping
when his dialogue is authored.
