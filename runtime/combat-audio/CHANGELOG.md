# Combat audio changelog

## 0.1.4 (2026-10-04)

- Allow Sentinel beaked-axe attacks and both Varangian axe loadouts to trigger
  shield contacts against the existing shield defenders. Sword rules remain active.
- Keep the configured 50% chance, nonfatal melee damage/identity/swing guards,
  seven-clip rotation and native weapon/kill audio. Spear and mace attacks remain excluded.
- State: INSTALLED from 3d531c6d; Release build passes with zero warnings/errors. Checks pass for
  8,100 native sword/defender pairs, 270 axe/native defender pairs, exact mod
  loadouts, fatal/identity/broken-shield exclusions and existing sound rotations.
  Installed with receipt/hash verification and rollback backup. In-game listening pending.

## 0.1.3 (2026-10-04)

- Restore all four native bow-release clips alongside the four supplied custom
  recordings. Each shuffled eight-shot bag uses every choice once, with no
  adjacent repeats. Preserve one cue per release and native volume, pan and timing.
- Latest 0.1.2 game log confirms 192 final Unity calls, 48 per custom recording,
  matching PCM readback/clip identities, zero mismatches and zero missing dispatches.
  The author still reports repetitive sound; correct dispatch is not acceptance.
- State: INSTALLED from bb2cbdf8. Production pack checks and 10,000 mixed eight-choice bags pass.
  Native/custom listening acceptance is pending the next installed game start.
