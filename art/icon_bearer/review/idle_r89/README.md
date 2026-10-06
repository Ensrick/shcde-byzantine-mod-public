# Icon Bearer R89: idle on the current outfit

Author: "Excellent! Next?" (2026-10-05, after the R88 run). The approved alert idle (R48 motion, R49 accepted
"Excellent!", 2026-10-01) predates the current cape (R85W, accepted 2026-10-05) and banner physics (R84D).
R89 keeps that motion exactly and re-simulates today's cloth on it. Status: **3D review candidate, author
review pending.** No sprites or game files.

**ACCEPTED by the author 2026-10-06: "Good, let's get the death's done".**

- Carrier: the Bedouin healer's idle slots 640-895 (32 phases) serve both idle states: state 1 loops 1-32,
  state 2 (enemy near) ping-pongs phases 1-9 (`art/hoplite/CARRIER_BEDOUIN_HEALER.md`). One idle covers both.
- Body: `IB_Alert_Vertical_R48` keys copied exactly (`tools/build_idle_r89.py`; replay error 6e-7), feet together,
  standard planted upright on the R64 palm socket, sword low in the right hand. Lead-in 1-25 is a cloth warm-up.
  The 4 s motion is reviewed at its approved speed; the game plays 32 phases at about 3 updates each (~2.4 s
  plus holds).
- Cloth: `tools/bake_walk_cloth_r86.py` with the accepted inputs unchanged (R85W cape: Cotton, gentle
  wind 5 / Flow 0, air 1; R84D banners: Wind 65 / Flow 1, soft .20 goals). No run options.

## Results

Candidate `D:/CodexArtReviews/icon_bearer_idle_r89/icon_bearer_idle_r89_LOCAL.blend`, SHA-256
`c4e97791e17ac8c180884ab502967636128a77d6d4204d802ab6d459f943c218` (keep its `blendcache_` folder). Loop frames 265-385
(the third of three cycles). Media: `idle_review.gif` (real time, every second frame, four views),
`idle_sheet_*.png` (all 60 decoded frames per view).

| Check | Coverage | Result |
|---|---|---|
| Motion | every frame, two cycles | R48 keys reproduced, max matrix error 6e-7 |
| Sewn edges | every frame | cape .0003 mm, banners .0001 mm |
| Cloth repeat | cycle to cycle | cape 24 then 2.8 mm (settles); banners under .4 mm |
| Loop seam | frame 265 vs 385 | cape 1.2 mm RMS (frame step 0.74); banners 0.06 mm |
| Cape vs body and gear | 61 sampled frames, rendered thickness | 0 with every listed body/gear mesh |
| Cape self-contact | same frames, raw | 0 |
| Banner vs helmet | same frames | 0 |

Visual review (agent): all 240 frames opened. Standing alert, standard planted, cape hanging with small
breathing response, banners steady in the field. Author review pending.
