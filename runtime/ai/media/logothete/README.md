# Logothete: talking-video candidates

**Location (2026-12-10):** the Krea originals and the converted copies are in
`D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Logothete` (`originals\` = the MP4s, `MANIFEST.csv` = ids and hashes).
A Downloads sort moved them there on 2026-11-09; older lines below that say Downloads mean this folder.

These five author-supplied Krea clips for the **Logothete** were prepared on
2026-10-10. They are media for a future custom-lord package, not installed or
mapped to message events yet. The original MP4s remain unchanged in Downloads.
Converted copies are in `D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Logothete`.
The close-up source concept is in `art/ai_lords/logothete/`.

| Action | VideoPath within a local Logothete lord package | Source suffix | Output SHA-256 |
| --- | --- | --- | --- |
| Gloats | `Assets/GUI/Video/logothete_gloat.webm` | `6ft8b5ymflqljumm6xbe` | `17B7ED785EB71E14FBC4B1D91ED1A7CA33852A67D1E82DB0129A8F3A71E980B4` |
| Cowers in fear | `Assets/GUI/Video/logothete_fear.webm` | `93ozq5nq6sum2wk3thdg` | `2AF2ABD89BDD00B4CB50156CA6DB3B6D358E42D696BCD93659EBF281C3B9A7D4` |
| Points angrily | `Assets/GUI/Video/logothete_angry.webm` | `y1co2ny1y9p5rtbwwt9p` | `809FC20A77467DA2426C6A40F053AD7BD5F48596CA0DBC5F4F1A132CC1832276` |
| Claps and celebrates | `Assets/GUI/Video/logothete_celebrate.webm` | `xzfv5j8sd2aivyyu16iq` | `380BB18F9E48369854E61491CAF8AEDC28B65C977682EC51126E4D9B73242755` |
| Turns to flee | `Assets/GUI/Video/logothete_flee.webm` | `rfn54pxj92fmg44v1xb2` | `45041573AB54EA438F9887CFEAE0F7A273F2164F27020E38007716130D9BF7AF` |

All outputs are **348 × 348 VP8 WebM at 30 fps, video-only**. Gloat and fear
are 4.00 seconds, from 640 × 640 sources. Angry, celebrate and flee are 5.13
seconds, from 768 × 768 sources. All were scaled with Lanczos; any source
audio streams and source metadata were removed. No crop was required. Each
complete WebM decoded headlessly, and early and late frames were checked for
framing and action. The flee clip ends with the character leaving the frame,
as in its source. Repository and Downloads copies match by SHA-256.

The older gloating source with suffix `0wtrb5kao0sjgd7qifji` was not staged;
the newer `6ft8b5ymflqljumm6xbe` take above is used instead.

For a future lord package, copy this `Override/` tree into the Logothete's
folder and use the relative `VideoPath` strings above in `lordmeta.json` with
`AssetMode: Local`. Several message events may reuse a clip; speech belongs in
separate `AudioPath` entries. Decide event-to-expression mapping when the
Logothete's dialogue is authored.
