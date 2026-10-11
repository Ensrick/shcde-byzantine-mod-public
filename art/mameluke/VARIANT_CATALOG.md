# Mameluke armor-style catalogue

## Current approved standard styles — 2026-10-11

Keep both **lamellar** and **scale mail** as appearances for the same Mameluke. The author approves the exact R97 scale outfit: “Great, I like it, it looks good. Let's proceed with this as a variant”. Its belts remain leather; the chest centerpiece matches its armor color with a gold rim. The five existing finishes and gold/silver trim selections are preserved.

Current hash-checked sources and twenty standard style/finish/trim combinations: `appearances/approved.json`. Exact scale approval: `design_r97/AUTHOR_APPROVAL_2026-10-11.json`. Native static selector: `appearances/source_selector.py`. Armor style is independent of horse color, team and weapon; no recruitment odds, stats or default have changed. Motion fit, full facing/team/loadout coverage and game integration remain open.

The independently approved rare fire-gilded design in R45 also remains preserved. This twenty-entry index covers the standard finishes; it does not cancel or replace R45's separate render-time palette. Its Mameluke rarity and silver-trim/scale propagation have not been decided or completed.

## Historical finish checkpoint notes — 2026-10-05

**Weapon-design review: R42.** Darker-ruddy gold/silver lance prototypes
have a sheathed native sabre and the new Arabic-style lance in the original
right-hand grip. Minimal 60 mm sheath/ring offset clears the exposed hilt
from the untouched shield arm; one strap refitted. Full blade is preserved
but hidden in its stowed 3D display state. See `design_r42/manifest.json`
for final scenes ending `Clear_Sheathed_Hilt_R42.blend`. Future melee pool:
50% sabre, 50% lance, independent random-first/exhaust-pool rule. This is
recorded art direction, not deployed spawn logic. All ten R41 scenes below
remain preserved; propagate the reviewed weapon design later.

**Current equipment checkpoint: R41.** All ten finishes now include the
accepted R40 carried kit. Scabbard, suspension rings, bow-case rolled lip
and sword hilt metal use each armor trim's actual gold/silver palette.
Native blade steel, grip leather, surface wear/roughness/normal maps and
all body/team-color detail stay unchanged. Final scene names end in
`Matched_Kit_Isolated_Hilt_R41.blend` in
`D:/CodexArt/shcde-mameluke-design/design_r41/`.
Exact ten paths/hashes and source mapping: `design_r41/manifest.json`.
Independent reopened preservation: `design_r41/verified.json`.
Original no-kit checkpoints below remain preserved as historical sources.

Ten independent art designs: five base finishes, each gold or silver trim.
The red pair now also has a darker R37 revision for review, with both
original R35 checkpoints preserved. R37 multiplies only the red armor
palette by 0.78 in linear space; gold/silver trim and cloth stay unchanged.
Its exact scene paths and hashes are in `design_r37/manifest.json`, with
independent source-preservation checks in `design_r37/verified.json`.
Current models share geometry, pose, cloth/team-color setup and equipment.
Helmet alternates matching base metal with its trim; shield motifs follow
trim. Gold/yellow cloth embroidery is independent of metal ornament.

These are preserved offline art checkpoints, not installed game variants.
Appearance awaits author selection; recruitment/spawn pools and animation
exports are separate work. Every referenced candidate has a verified source
preservation receipt and packed-scene backup.

| Finish / trim | Scene | SHA256 |
|---|---|---|
| Warm metal / Gold | [Mameluke_warm_Alternating_Helmet_Gold_Eagles_R33.blend](D:/CodexArt/shcde-mameluke-design/design_r33/Mameluke_warm_Alternating_Helmet_Gold_Eagles_R33.blend) | `8cf3377ba5df502492986784454848dd0f504cc3475c4f27b4895cf480e23382` |
| Blue-grey / Gold | [Mameluke_blue_grey_Alternating_Helmet_Gold_Eagles_R33.blend](D:/CodexArt/shcde-mameluke-design/design_r33/Mameluke_blue_grey_Alternating_Helmet_Gold_Eagles_R33.blend) | `1eb5d8e53cfbc4a0440993c32fb6863e803be0c4805837d86c5b98f61810bfde` |
| Warm metal / Silver | [Mameluke_warm_Silver_Trim_R34.blend](D:/CodexArt/shcde-mameluke-design/design_r34/Mameluke_warm_Silver_Trim_R34.blend) | `a9f2ee345c8623ec9564b914869a1f06f8bc785844707909be2566e9e7ae2813` |
| Blue-grey / Silver | [Mameluke_blue_grey_Silver_Trim_R34.blend](D:/CodexArt/shcde-mameluke-design/design_r34/Mameluke_blue_grey_Silver_Trim_R34.blend) | `85a3e0b50903f44192f5a5261031d3424fd1b5feee5a0152b5211fd3a531bfe3` |
| Deep ruddy red / Gold | [Mameluke_Deep_Ruddy_Red_Gold_Trim_R35.blend](D:/CodexArt/shcde-mameluke-design/design_r35/Mameluke_Deep_Ruddy_Red_Gold_Trim_R35.blend) | `7d8c8c75d75dc49c9bb955a6a8562ef0c0be0f6cc4f4bc6488a6dd5f5f71558d` |
| Deep ruddy red / Silver | [Mameluke_Deep_Ruddy_Red_Silver_Trim_R35.blend](D:/CodexArt/shcde-mameluke-design/design_r35/Mameluke_Deep_Ruddy_Red_Silver_Trim_R35.blend) | `347507c4aa7701214d47bc68fe582ab7e249c85f90bf792fc42f8abf7ba0c0a4` |
| Muted brass / Gold | [Mameluke_Brass_Gold_Trim_R36.blend](D:/CodexArt/shcde-mameluke-design/design_r36/Mameluke_Brass_Gold_Trim_R36.blend) | `d34bac5bc14b8fef4776517d84296694896ec73182fba97696126dbdb0754a9f` |
| Muted brass / Silver | [Mameluke_Brass_Silver_Trim_R36.blend](D:/CodexArt/shcde-mameluke-design/design_r36/Mameluke_Brass_Silver_Trim_R36.blend) | `9a2df85884d160cbcc4166a823eb5237efc6463a4c174e85628357ea9ede6d61` |
| Charcoal black / Gold | [Mameluke_Charcoal_Gold_Trim_R36.blend](D:/CodexArt/shcde-mameluke-design/design_r36/Mameluke_Charcoal_Gold_Trim_R36.blend) | `6f3de757458b5d78cca98c8888d5f433cded1c33dc8e203c9f863e0ad61ece04` |
| Charcoal black / Silver | [Mameluke_Charcoal_Silver_Trim_R36.blend](D:/CodexArt/shcde-mameluke-design/design_r36/Mameluke_Charcoal_Silver_Trim_R36.blend) | `2014418318422514f57952eabdaa1bf9980696171350eac0d481aab1ee5617f4` |

R35/R36 author previews: `D:/CodexArt/shcde-mameluke-design/design_r36/review/`,
separate mounted/detail boards for ruddy, brass and charcoal. Each board
places gold trim on the left and silver on the right. All models and source
recipes are retained; no desktop control or game launch was performed.

Reproduction: follow the README and manifest in each design directory.
R36 extends the finish process with semantic plate-region guards so brass
cannot be mistaken for gold by the older silver recoloring branch.

R38 adds a separate cavalry-kit fitting candidate on the darker red/gold R37
model: native matching sabre scabbard, Border Rider bow and R12 riding quiver,
fitted leather bow case. All previous finish checkpoints remain unchanged.
See `design_r38/README.md` for private native bow injection and the kit review.
R39 supersedes only that bow/case orientation, lying flat along the flank
and pointing backward. Use its candidate/recipe for the latest kit review;
all R38 and earlier finish sources remain preserved.

R40 raises the accepted R39 bow/case to 35 degrees above horizontal at the
same height/fore-aft origin (20 mm outward clearance) and rolls the matching scabbard 90 degrees around its
native length, rings included. Latest kit review is in `design_r40/`;
finish propagation still awaits equipment approval. Earlier scenes preserved.

2026-10-11 Sol R97 AUTHOR APPEARANCE APPROVED / armor-style registration claim released: exact author quote: Great, I like it, it looks good. Let's proceed with this as a variant. Exact native f48380a990c80770163d35c78e03682a51df7096fa641c78b1f8a9dbaae9af87 and gallery/media/backup hashes in private art/mameluke/design_r97/AUTHOR_APPROVAL_2026-10-11.json. Scale mail retained alongside lamellar as an additional appearance for the same Mameluke. New private art/mameluke/appearances/approved.json registers two styles x five finishes x two trims (20 appearances), source files hash-verified. Scale belts remain original leather; medallion center matches armor with gold rim on every trim. Existing model/material sources, lamellar motions, stats/defaults and all prior review evidence preserved; no armor-style spawn weights invented. Static headless source selector available; scale motion carrier/rest/walk validation, full eight-facing teams/coats/loadout gallery and mounted bow aim/gait/layer audit are the next gates. Historical pending receipts superseded only for this shown native appearance. Full unit acceptance remains OPEN; no sprite export/runtime/game/Steam/desktop/install.
