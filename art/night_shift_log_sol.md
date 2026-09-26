# Sol night shift log — 2026-09-26

## 1. Placeholder wearables and lineup — complete

- Asset commit: `38812629f701472650583a7ebf10031aa3cd4be5`.
- Made eight editable uniform-scale outfit files in `art/outfits/`: Hoplite and Sentinel keep the Hoplite wearables; Vanguard has bright steel lamellar; Fire Siphoner has brass lamellar and enlarged deep-brown hands; Varangian has steel lamellar and the source helmet's mail skirt; Border Rider wears light cloth with no armour or shield. Cataphract has dark steel lamellar and Icon Bearer simple cloth and a cap.
- Review: `art/outfits/review/lineup_sheet.png` and `art/outfits/review/lineup_idle_game_timing_40fps.mp4`. The sheet shows game camera facings 1 and 3 at 57.37 px/m, enlarged 3×, and a three-quarter lineup. The MP4 is 84 frames at 40 fps.
- Motion source: CC0 Quaternius UAL2 `Idle_Shield_Loop`, world-space retargeted with `anim_cookbook.retarget_action` and layered over the upright rest pose. Validation: 8/8 rigs at uniform scale, 15 moving body bones per unit, 0.299° maximum per-frame joint step, 0.177° loop seam. The four new lamellar coats have 60 plates each, at most 4 weight influences per vertex, and maximum weight-sum error `1.12e-7`.
- Choices to review: Cataphract and Icon Bearer had no specific outfit brief tonight, so these are conservative placeholders. The Border Rider file is clothing only; the cavalry agent owns the horse and weapon setup. The Varangian reuses the existing helmet's textured mail skirt for now. No team colour or sprites were made.
