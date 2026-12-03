# Combat audio changelog

## 0.2.0.3 (2026-12-03; PROPOSED, staged for the author's bow listening check, builds issue #38 / AUD-05)

- Source: Codex's file image `bow-release-normal-product-source-1/image` (shcde-framework-plan .local
  autonomous-20261130), committed unchanged except the version strings. Versioned 0.2.0.3 because 0.2.0.2 is
  Codex's shared-pain line (branches codex/combat-shared-pain-20261202, codex/shared-combataudio-cohort-20261202).
- Bow route: a failing log listener can no longer stop the one stock forward or the per-clip count line
  (NativeSfxSwapRoute catch and summary). Bow rotation, BowShots.dat and the clip mix are unchanged.
- Batch mode: no swap or hurt route installs under `-batchmode` (self-test runs).
- Shared pain path (from the 0.2.0.2 line), dormant on every current APIShared: `SharedHurtPlayback` binds
  APIShared.Audio by reflection only when `SoundSituation` defines MeleePain and ProjectilePain; installed 0.73.4 and
  staged 0.84.0 define neither, so `Prepare` returns Legacy and the existing private 10% melee/projectile hurt
  routes install exactly as in 0.2.0.1. No compile-time APIShared reference. It activates only with an APIShared
  release carrying #160/#161.
- Sound quarantine unchanged: bow is still the only reopened family; no other sound is reactivated.
- Listening acceptance is the author's.

## 0.2.0.1 (2026-11-26)

- Add info.json: GUID ByzantineCombatAudio (the BepInEx GUID), NetworkMode 0
  (Clientside), approved by the author on 2026-11-26 ("Yes, add NetworkMode 0"). The
  Script Extender stops logging "Mod has no info.json" for this folder, and multiplayer
  lobbies list the plugin as client-side instead of a bare gameplay mod. Fits the code:
  every route only swaps or drops native sound requests (the melee route hooks the
  hurt-audio function 0x196D30, not damage); NativeSfxSwapRoute and RangedHurtRoute
  also test multiplayer per call.
- Otherwise version strings only (project, BepInPlugin, startup line). Source is the
  installed 0.2.0 (d50bbca6; src unchanged since). Config, BowShots.dat, the 10% hurt
  filters and the sound quarantine are unchanged; no sound family is reopened.
- State: PROPOSED (staged bundle); install and silent launch check by the lead.

## Hurt configuration installed (2026-10-08 17:06 CDT; no DLL release)

- Author authorized installation. Current official SE2.14.1, game closed and
  shared lock acquired; committed a9017d0386 exact config100% to10% applied.
- Actual installed/native melee filter91 checks PASS; before/after whole ABI
  PASS23 assemblies/5 existing warnings. All protected plugins/banks/configs
  and native bytes unchanged. Backup, separate receipt and journal retained.
- Next-start activation/log capture and author listening acceptance pending.
  #34 stays OPEN; shared projectile setting also10%, #35 acceptance separate.
  [Current receipt](HURT_REDUCTION_INSTALL_2026-10-08.json).

## Hurt-config correction preparation (2026-10-08; not a runtime release)

- #34: installed filter passes 91 actual native/hook checks on SE 2.14.0, including
  deterministic 100%-baseline/10%-candidate, state/wood/silence, detach and conflict.
  Current 100% setting disables it; the October 4 reset predates the SE update.
- Repair the schema1-only setter for current receipts. Config-only10% proposal
  uses committed source, installer lock, currency, installed hook probe, protected
  hashes, AbiCheck and rollback; 14 isolated transaction regressions pass.
- PROPOSED, not installed: official SE 2.14.1 is newer and another chat holds the
  running-game test lock. [Incident and author acceptance gate](HURT_REDUCTION_INCIDENT_2026-10-08.md).

## Tracking audit (2026-10-08; no runtime release)

- Author reports hurt vocals constant and asks to treat all non-dialogue sound changes as not working. All24 requirements now have OPEN dedicated GitHub issues and current-version acceptance gates.
- Installed config and captured startup confirm100% pain and unhooked melee/projectile filters. Previous25% approval/10% trial do not apply to the current installation.
- [Complete inventory, source history and preserved evidence](NON_DIALOGUE_AUDIO_AUDIT_2026-10-08.md). Historical release entries/receipts below remain unchanged; no game/config/audio changes.

## 0.2.0 (2026-10-04)

- New model, swap-only: one hook on `MyAudioManager.playSFX`. When the game itself plays a
  sword impact (banks 65/66, 16 clips) a configured share (`SwordImpactCustomPercent`, default
  50) uses one of the seven custom blade-on-shield recordings instead. The game still decides
  when, where and how loud; every request is forwarded exactly once. Bows keep the 0.1.3
  four-custom + four-vanilla bag, which the author confirmed works.
- Root cause of the rejected 0.1.x melee audio, from the author's 0.1.6 trace
  (`backups/20261004-222725-684-reset/diagnostics/`): one Swordsman fight produced 4,908 melee
  damage events in 20 s. 0.1.x added a sound on 50% of them: 595 custom hits played (about 30
  per second, 190-420 ms each), all 20 SFX channels stayed full, 1,836 more were refused, and
  228 of 262 native combat sounds (87%) were dropped by the game for lack of a channel. The game
  itself requested only 115 sword impacts in that fight.
- Removed: per-damage shield contacts, identity/loadout resolver, final-dispatch audit and JSONL
  diagnostics (moved to `retired/0.1.6/`). Pain vocal filters stay in the code but are unhooked
  by default (`NonfatalMeleeHurtPercent = 100`).
- Not shield-aware: the game's sound request carries no victim, so the custom clip can fill a
  sword impact against an unshielded target. Axe and spear impacts are untouched.
- State: INSTALLED 2026-10-04 from d50bbca6 (combat-audio tree identical to f9d8cfc1);
  DLL SHA-256 8f383ba7...c69839, packs unchanged (bow d4e0758c, shield c7f138a2); other
  BepInEx files and native DLL verified unchanged; rollback `backups/20261004-224819-525/`.
  Listening pending.

## Reset (2026-10-04)

- DISABLED the standalone combat-audio plugin at the author's request. The author
  rejects native sword clanking being obscured by an overlapping repeated effect.
  Their audible report is the acceptance result; offline checks do not overrule it.
- Archived exact plugin, packs, config, receipt and latest log outside BepInEx.
  No loadable standalone plugin remains. Unit/voice assets and separate existing
  spear/armor order sound layers are retained and documented in the handoff.
- Source/evidence is preserved for a fresh implementation by the next session.

## 0.1.6 (2026-10-04)

- Add complete event-level JSONL diagnostics for the reported bang across any
  attacker/defender: all melee matchups, native banks, every SFX request and final
  Unity one-shot, unknown clip names, short PCM fingerprints, timing/repeats and
  nominal overlap counts. Exact custom shield origins and rejection/skip reasons
  connect chance decisions to actual playback. Native unit associations remain
  explicitly unknown after the positional queue loses IDs.
- Bounded nonblocking background writer, periodic per-clip totals, explicit
  overflow/error reporting, normal-quit drain and offline JSON report tool.
- State: INSTALLED from 6049c0fd; Release build passes with zero warnings/errors; 8,000 concurrent
  writer events, JSON locale/escaping, loss accounting, repeat/overlap expiry and
  installed bank signatures pass, alongside production audio checks. Two offline
  report replay tests pass. Receipt/DLL hashes verified; rollback
  `backups/20261004-220351-950/`. Live trace capture pending. Sound behavior
  is unchanged; repeated bang diagnosis and listening fix remain unresolved.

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
