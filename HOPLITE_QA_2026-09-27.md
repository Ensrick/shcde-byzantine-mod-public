# Hoplite in-game QA: 2026-09-27 18:57 install

> **Historical snapshot (the 2026-09-27 18:57 install).** Later installs replaced this art; the per-action record is art/hoplite/APPROVALS.md and the backlog is ISSUES.md.

The game was not launched by the installer. The installed `ByzantinePreview` receipt has 63 verified files: darker Hoplite main/alert, private 32-frame rest, private 120-frame dig/fill, and 24 longer-reach attack frames. Border Rider and Lord files were retained. Record pass/fail and a short observation beside each item; the receipt alone does not establish that an animation plays correctly.

- [ ] **Startup:** Load a disposable editor/skirmish map and confirm the Hoplite still appears as a separate Byzantine unit while a stock Pikeman keeps stock art.
- [ ] **Color:** Put red and blue Hoplites beside vanilla Archers. Confirm the darker team-color areas match the approved look in both normal and alert idle, without a brightness pop between them.
- [ ] **Rest (H-03):** Let a Hoplite enter its relaxed/rest cycle. Watch the shield-lowering section for the hand going through the shield, and check that the shield returns cleanly to guard.
- [ ] **Dig (H-04):** Order a Hoplite to dig a moat. The shield should be correctly on the back, hands should grip the shovel away from its end, and soil should remain on the shovel from pickup until the toss.
- [ ] **Fill (H-04):** Order the reverse fill action. Check shovel/dirt/shield appearance and that the animation does not jump or run backward unnaturally. Repeat beside a stock Pikeman to ensure its art is unchanged.
- [ ] **Attack reach (H-07):** Watch level, upward, and downward spear strikes if terrain permits. The thrust should visibly extend farther without an art pop at the reach frame; compare a stock Pikeman. Attack rate and timing have **not** been changed yet.
- [ ] **Regression:** Check walking, alert facing, smaller arrow death, voice, and spear-hit sound only for unexpected changes; these were not edited in this install.
- [ ] **Other installed preview art:** Check the new provisional Border Rider horse, ground shadow, four-coat cycle, and Lord portrait separately. They were retained by the Hoplite-only swaps but have not been accepted in-game.

Not in this install: Hoplite jog/speed (H-05), ladder climb (H-06), smoother/slower attack timing and helmet sheen (remaining H-07), and the newer native-menu Cheer fix (H-08). They remain tracked in [ISSUES.md](ISSUES.md). The full installer now refuses a future silent Hoplite art overwrite.
