# R42 — darker shared black horse coat

Superseded by R43 after the author requested a darker result. The R42 images/scenes/receipt remain frozen; reproduce this historical recipe with the shared helper at commit `60052230`. The current helper has stronger Black settings and reduced specular intensity; see `../darker_black_r43/README.md`.

Author, 2026-10-04: Black appears too grey; darken it on both Cataphract and Border Rider. The other five Cataphract coats are accepted and must stay unchanged.

Change the shared `../apply_coat.py` selector: Black receives one 0.40 linear-RGB Base Color multiplier after its original UV/vertex-color mix. Keep source albedo bytes, grain, normal/specular/roughness and all horse geometry untouched. Native highlights remain physically shaded. Remove the multiplier before every application so Black cannot compound and another coat cannot inherit it. R49's six-coat selector calls this shared helper for the old four, so both units receive this correction in future native renders. Historical PNGs/atlases remain unchanged until explicitly rebuilt; no install here.

Matched Cycles/hoplite-b comparisons use the Cataphract R41 Black saved scene and Border Rider's accepted R71 phase 1 pose with its current shield fitting. No attack, body/arm pose, armor or tack edits. `receipt.json` records source/hash/preservation checks, an actual Black-to-Bay switch compared to the old Bay shader, and repeated-Black idempotence. All existing coat texture hashes are checked. The old helper is frozen privately in `_work/apply_coat_before.py`; Git parent `405fac31` also preserves it. Local preview images/candidate scenes follow the shared horse's ignored-asset policy.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/horse/kenchoo_coats/darker_black_r42/render.py -Tag shared_black_r42 -TimeoutSec 1200
python art/horse/kenchoo_coats/darker_black_r42/compose.py
```

For initial reproduction, copy the old selector from commit `405fac31` to the ignored `_work/apply_coat_before.py`. `black_gain=1.0` renders the old appearance for comparison; the default uses the correction. Do not regenerate or recolor the other five textures. Darker Black appearance and complete action/atlas output remain pending review.
