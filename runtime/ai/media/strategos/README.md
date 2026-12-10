# Strategos: talking-video candidates

**Location (2026-12-10):** the Krea originals and the converted copies are in
`D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Strategos` (`originals\` = the MP4s, `MANIFEST.csv` = ids and hashes).
A Downloads sort moved them there on 2026-11-09; older lines below that say Downloads mean this folder.

These five author-supplied Krea clips for the **Strategos** were prepared on
2026-10-10 for a future custom-lord package. They are not installed or mapped to
message events yet. The original MP4s remain unchanged in Downloads. Converted
copies are also in `D:\Game Mods\Stronghold\Stronghold Crusader DE\Byzantine_Lord_Videos\Strategos`.

| Action | VideoPath within a local Strategos lord package | Source suffix | Output SHA-256 |
| --- | --- | --- | --- |
| Looks aside thoughtfully | `Assets/GUI/Video/strategos_thoughtful.webm` | `1n4ow411rnauzp9lae34` | `35BEAB979292589DF2C4DFE3912E4E4F0986AE0D75DDD01B04620CBE00CDF952` |
| Slowly nods | `Assets/GUI/Video/strategos_nod.webm` | `jz1vup8y9rm3xat6sb0a` | `A8601CA3FAC0D63CE66C1ECE252202C0FCB50C6ACAA496AEC3F47BA40077387A` |
| Shakes his head once, then looks away | `Assets/GUI/Video/strategos_headshake.webm` | `fqpqg48wgs0wfocwleue` | `C6FCCAEF4D48A3CE2DC3BC4C939EC949874F4C6581FF85053F2C75360566B6A0` |
| Removes helmet and bows his head | `Assets/GUI/Video/strategos_defeated.webm` | `7f3gy5k969uwlq5ug3x0` | `C95538DDA658A89B2E53CBC7A38F27502010F5441829D5548AA83DCA10482A71` |
| Turns away | `Assets/GUI/Video/strategos_turn_away.webm` | `qcbe9fzzu0xntqlaiisj` | `65B110AC8AB60DC728C6B875CEB918B643CF4FF9CAFBD20C0CA144EA133446DA` |

All five outputs are **348 × 348 VP8 WebM, 30 fps, four seconds, video-only**.
The other four came from 640 × 640 square MP4s. `turn_away` came from an
854 × 480 widescreen MP4: crop a fixed 480 × 480 square beginning at source
pixel `(210, 0)`, then scale to 348 × 348 with Lanczos. That crop keeps the
helmet, face and turn within frame across the clip. AAC audio and source
metadata were removed. Each complete output decoded headlessly, and late
frames were inspected at game resolution. The repository and Downloads copies
have matching SHA-256 hashes.

**Superseded and excluded:** the earlier head-shaking source with suffix
`5lfd4ggg3ljmgksmforz` was rejected by the author. The newly supplied
`fqpqg48wgs0wfocwleue` clip is its replacement. The staged action names are
descriptive; final event-to-expression mapping is still pending.

For a future lord package, copy this `Override/` tree into the Strategos folder
and reference these relative `VideoPath` strings in `lordmeta.json` with
`AssetMode: Local`. Map events only after the final clips and dialogue are
approved; speech belongs in separate `AudioPath` entries.
