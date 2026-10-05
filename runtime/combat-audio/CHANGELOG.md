# Combat audio changelog

## 0.1.5 (2026-10-04)

- Trace the author's report of a shield bang on every hit with one repeated sound.
  Observed 0.1.4 log: seven distinct custom PCM fingerprints reached Unity;
  last submission checkpoint was 280 across 1,873 eligible hits, 40 per variant.
  These are submission totals, not complete final-dispatch or listening evidence.
- Add separate 50% roll acceptance/suppression and playback skip counters, final
  seven-variant Unity totals, and logging of native weapon clips previously omitted.
  Native axehit has two table entries referencing the same recording; its role
  in the reported repetition is unconfirmed. No audio mix/rate changes.
- State: INSTALLED diagnostic update from 6b1f7883; Release build and existing
  production checks pass. Rollback: `backups/20261004-214511-164/`.
  Root cause and listening fix remain pending.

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
