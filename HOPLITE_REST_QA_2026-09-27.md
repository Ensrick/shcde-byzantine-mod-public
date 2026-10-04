# Hoplite eight-facing relaxed idle: in-game QA

> **Historical snapshot (the 2026-09-27 19:48 rest install, rejected by the author).** The approved rest is D3 (2026-09-30), recorded in art/hoplite/APPROVALS.md.

Installed 2026-09-27 19:48 by the selective Hoplite runtime/rest installer. The 65 installed Preview files match the receipt. Only `ByzantinePreview.dll` and four files under `units/Hoplite/body_pikeman_rest/` changed; the previous package is backed up at `runtime/preview/backups/20260927-194837-hoplite-rest-runtime`. The game was not launched by the installer.

- [ ] Place a Hoplite and a stock Pikeman. Turn each to all eight directions, then let them enter the relaxed/sitting pose. The Hoplite should keep its actual facing; the Pikeman should remain stock.
- [ ] Watch the shield-lowering section from front, side, and rear. The hand should stay clear of the shield, and the shield should return cleanly to guard.
- [ ] Turn a Hoplite while it is already resting. Its art should update to the new direction without restarting, freezing, or flashing a front-facing frame.
- [ ] Check the same red/blue team-color treatment and 0.90 scale as the approved standing art. The new 256-frame atlas preserves the previous 32 front-facing images pixel-for-pixel.
- [ ] Check attack, walk, alert, dig, fill, and Border Rider/Lord appearances only for regression; their art files were retained byte-for-byte.

This install does not enable the ladder route, faster jog, helmet shine, smoother attack timing, or newer Vanguard/Varangian equipment. Those remain separate changes in [ISSUES.md](ISSUES.md).
