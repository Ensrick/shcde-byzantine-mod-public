# Isaac II Angelos: four talking videos

**Location (2026-12-10):** the Krea originals and the converted copies are in
`D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Isaac_II_Angelos` (`originals\` = the MP4s, `MANIFEST.csv` = ids and hashes).
A Downloads sort moved them there on 2026-11-09; older lines below that say Downloads mean this folder.

These are the author's four new Krea clips for the **easy Byzantine AI lord**,
prepared on 2026-10-09. They are media ready for a future Isaac custom-lord
package, not an installed lord or a finished `lordmeta.json` message mapping.
The original MP4s remain unchanged in Downloads. Copies of the converted files
are in `D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Isaac_II_Angelos`.

| Expression | VideoPath within a local Isaac lord package | Source cue | Output SHA-256 |
| --- | --- | --- | --- |
| Neutral / dismissive | `Assets/GUI/Video/isaac_neutral.webm` | bored, waves to leave; source suffix `n8eee2o32od8vumuki7p` | `F116BA7F0AAF070C3021245D909D29A696EBCDA31B52777B610C0D30F93FA928` |
| Angry | `Assets/GUI/Video/isaac_angry.webm` | tries to intimidate; `9wmakn9tudrecliwwlkr` | `178D7A68F1B1F70450591FFFCE120928FFD10CA527F5843C9FEBC1C78165AA56` |
| Confident / gloating | `Assets/GUI/Video/isaac_confident.webm` | gloating; `9lwcvl5v8o8odnvd6z8e` | `CA62ACC3A2F9D34E869B6F7315A06A7EEBB007715E879D9DE7BC8F3878E031B2` |
| Worried / frightened | `Assets/GUI/Video/isaac_worried.webm` | drops goblet; `eq28vgmqd9cd9pd6ok50` | `5FA8C80FE5AE05F01735E958CF4365D18A17E78C4501961DABFC746624B930BB` |

All four outputs are **348 × 348 VP8 WebM, 30 fps, 5.00 seconds, video-only**.
They were scaled from square 640 × 640, 24 fps source MP4s with Lanczos;
their AAC audio streams and source metadata were removed. Each complete WebM
was decoded headlessly, and a late frame was inspected for legibility and
framing. The output and Downloads copies have matching SHA-256 hashes.

When constructing Isaac's package, copy this `Override/` tree into that lord's
folder and use the relative `VideoPath` strings above in `lordmeta.json` with
`AssetMode: Local`. Several message events can point at the same expression
video; supply their speech through separate `AudioPath` entries. Decide the
event-to-expression mapping when Isaac's lines and personality are authored.
