# Third-party sources evaluated, rejected or unused

Materials that were downloaded or reviewed but are not used by any unit. They are listed so that a
later session can tell "evaluated and set aside" from "used but forgotten", and can find the
licence before fitting one. Materials in use are in [../CREDITS.md](../CREDITS.md) and
`tools/release/third_party_models.json`. Downloaded files stay out of git.

| Title | Author | Page | Licence | Reviewed in | Verdict | Date | Notes |
|---|---|---|---|---|---|---|---|
| Viking Sword | Kirhl | https://sketchfab.com/3d-models/viking-sword-44099cd4da344239af199f246fef680d | CC BY 4.0 (confirmed through Sketchfab's API) | art/varangian/gear/NOTES.md | unused, the verified alternative to the CGTrader sword | 2026-09-29 | downloaded as viking-sword.zip; becomes the Varangian's sword if the author chooses it (TRACKING.md item 2) |
| Viking Axe | tim-1982 | see art/varangian/gear/NOTES.md | see NOTES.md | art/varangian/gear/NOTES.md | unused, first pick replaced by Cyril43's axe | 2026-09-27 | kept in the ignored _source folder |
| Early medieval nasal helmet | SebastianSosnowski | Sketchfab | CC BY | art/NIGHT_2026-09-27.md download table | never fitted | 2026-09-25 | |
| Armor for man and horse (1575 Italian plate) | Cleveland Museum of Art | museum open access | CC0 | art/NIGHT_2026-09-27.md download table | never assigned | 2026-09-27 | |
| Rigged Knight in Armor | Xali | Blend Swap | CC0 | art/NIGHT_2026-09-27.md download table | never assigned | 2026-09-27 | |
| Kulah Khud helmet | Akbar | Sketchfab | CC BY 4.0 | art/mameluke/asset_review_r2/README.md | evaluated for the Mameluke | 2026-10-02 | row added from the audit; the reviewing session should complete it |
| High Quality Viking Sword (CGTrader item 650381) | maker "Yaron S" per the FBX metadata; designer page unconfirmed | https://www.cgtrader.com/free-3d-models/military/melee/high-quality-viking-sword | UNVERIFIED (CGTrader blocks scripted reads) | art/varangian/gear/NOTES.md, CREDITS.md "unverified" section | in use on the sword-and-shield Varangian but kept out of releases | 2026-09-27 | the author decides: paste the page's licence line, or switch to Kirhl's sword |

Add a row whenever a download is set aside, in the commit that sets it aside.
