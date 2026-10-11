# R97 — leather straps and armor-colored chest centerpiece

Author request: “The belts on the scale mail should remain leather, the centerpiece on the chest should have gold trim with the same armor color”.

Source: final saved R96 v2 in `../design_r96/scene_receipt_v2.json`. New namespace; R96 remains intact. Only ten derived body material copies and their torso slot bindings change. No geometry, UV, weights, pose, grip, head/neck, shield attitude, horse, team cloth or action edit.

The isolated engraved strap UV islands recover the packed original albedo, metallic and roughness maps on leather, excluding actual metal fittings. The chest medallion center uses the existing selected armor palette. Its original relief rim uses the actual lamellar gold ramp in every finish, including silver-edged outfits; other silver decorations remain silver. Original normal map and wear remain. No raster mask or sprite painting.

`build.py` guards all existing material graphs and source image bytes, mesh/state/rig/pose/action data before save and after reopening. `preview.py` renders ruddy gold and silver for inspection first; `complete.py` adds the other eight finishes, front/side/back/full views and two actual game-density views. `compose.py` places exact R96 frames beside the corrected renders on dark grey with identical camera/lights. Review compositing changes no unit color.

Reproduce with Blender 4.4 through `run.ps1 -Stage build|preview|complete -Tag FRESH_TAG`, then bundled Python `compose.py`. Scripts refuse existing native/media/log destinations; use a fresh namespace for another correction. Render-only detailed bow import ownership is captured before rendering and cleaned afterward, never saved into this candidate. Full source hashes and receipts accompany the review.

Static material review only. Author verdict pending. Retained original action bank is not connected/revalidated on the fitted static scale carrier. Full motion, appearance/team/loadout review and game integration remain separate.

## Author approval — 2026-10-11

The author approves this shown appearance and asks to keep it as a variant: “Great, I like it, it looks good. Let's proceed with this as a variant”. `AUTHOR_APPROVAL_2026-10-11.json` binds the exact native/gallery hashes. This supersedes the earlier pending appearance state; retained original receipts stay historical. `../appearances/approved.json` registers scale mail alongside lamellar. Next gate is native motion fit on a separate candidate, then the requested full variant/team gallery and bow audit before export/game.
