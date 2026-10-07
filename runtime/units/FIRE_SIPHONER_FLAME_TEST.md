# Fire Siphoner: attack audio withdrawn (0.1.49)

The author rejected the added hit/kill sounds as rapid sound spam. All custom
Siphoner attack-sound production is removed in 0.1.49; no replacement sound fix
is authorized. See [issue F-03](FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md) and its scoped
installation receipt. The 0.1.46 gameplay/size changes below are retained.
The earlier claim that faster bash animation raises melee DPS is retracted.

2026-10-07 correction: the author reports that only ground fires hurt enemies.
The scoped contact override now runs even when the native type table gives zero
damage. Logs count measured HP loss rather than attempted calls. This corrects
an identified code path; the author's next game test must establish whether it
resolves the reported behavior completely.

Exact Fire Siphoner sprites draw at **90% of their previous world size**, using
pixels-per-unit rather than resampling the atlas. This covers every pose, shadow
and editor placement ghost. Both nozzle offsets use the same scale. Menu button
art is unchanged. Flame range is **10.5 tiles**, exactly 75% of the previous 14;
whole-tile target search uses 11 and the exact contact check stops at 84 fine units.
Visual particle travel also drops 25%.

Melee states 106/107 use two updates per native phase rather than three (four
for the former building attack). All native animation phases and both bash
animations remain. Visible bashes loop approximately **1.5 times faster**; this
does not change native melee DPS. The added per-HP-loss mace sound producer
was rejected and removed completely in 0.1.49. Native audio and voices remain.

**Team trousers are prepared, not installed:** see
[the 3D review](../../art/fire_siphoner/trousers_scale_r1/README.md).
The author must review the red/blue material previews before sprite export.
Version 0.1.49 deliberately retains the currently installed atlas.

Author direction: a steady stream while attacking, with half the previous ground
ignition opportunities per unit of game time, regardless of emission rate.
Ground fires retain their native lifetime and spread. The approved character art,
90% fire resistance, voices and other troops remain unchanged.

## Current behavior

- Exact-tagged Siphoners acquire targets within 10.5 tiles. Distance checks use
  native fine coordinates, avoiding a rounding mismatch at the range boundary.
  Ordinary Arabian Fire Throwers retain their native range and grenades.
- The existing attack entry leads into a held hip-fire pose. The stream continues
  until the target changes, dies, leaves range, becomes obstructed, or another
  order changes the unit state. It then uses the existing lowering recovery.
  Holding native timer phases 20/21 stays within approved aim frames 19/20 in
  all eight directions and all three aim banks. No model or atlas export changed.
- Separate native 2D fire sprites emit once per simulation tick (40 per game
  second). Only 30 particles remain alive at a time; continuous firing does not
  grow the pool. Emission follows the displayed nozzle. The tail clears within
  30 ticks after stopping. This replaces repeated bursts with an uninterrupted
  stream; it does not multiply damage by the suggested 20x visual rate.
- Contacts apply **75 native HP every six ticks**, or **500 raw HP per game
  second** during sustained exposure. This approximates the former burst average
  (three 600-HP contacts per 143-tick action, about 504 HP/s). It needs live
  balance testing. Native burn damage, health bars, burning deaths and player
  attribution remain; individual source-unit kill credit is not established.
- Ground ignition uses **143-tick windows**, the original action cadence. Exactly
  one of each two windows can ignite ground, with a staggered initial phase per
  unit. Within enabled windows, each reached cell gets one 20% roll and at most
  two successful native fire-creation calls occur. Rolls change per window,
  never per particle. Thus ignition opportunities are halved overall, instead
  of accelerated by the visual rate. Actual fires depend on terrain and native
  flammability; this does not guarantee exactly half as many visible fires.
- Terrain/building height clips the strip and each victim's ray. Units far above
  or below a level shot are excluded. Tower/cliff shots do not ignite distant
  ground beneath them. Allies in the stream also take damage; the shooter does not.
- Exact Siphoners take **10% fire damage (90% resistance)**, composing with the
  Icon Bearer aura. Ordinary Fire Thrower defenses remain unchanged.
- Singleplayer only. Native build/byte guard or visual capture failure leaves
  the carrier attack intact. Movement, death, map/load changes and reused IDs
  clear active streams. Streams are transient across saves; native fires save.

`FireSiphoner.FlamePreview=true` enables this at the next start; the installed
configuration does not need changing. Native visual-to-map reach, ordering and
continuous pose behavior still require the author's in-game review.

## What to test after installation

1. Attack for at least ten seconds: the Siphoner should hold his aim and emit
   continuously with no grenade or repeated lowering gaps. An ordinary Arabian
   Fire Thrower should still throw grenades.
2. Switch targets, kill the target, give a movement order and try an obstruction.
   Firing must stop or reacquire normally, without a frozen stance or floating fire.
3. Put multiple enemies along the strip and others beside it. Only units reached
   by unobstructed flame should take damage. Check all facings, targets between
   10 and 11 tiles, wall targets and downward shots. On ground that does not
   ignite, verify that enemies still lose health under the stream.
4. Inspect burning deaths. Repeated exposure to flammable ground should provide
   less frequent ignition opportunities; the stream must remain continuous even
   during windows in which it cannot create ground fire.
5. Compare the Siphoner's fire resistance with an ordinary Fire Thrower and with
   the Icon Bearer aura. Pause/unpause, save/load and leave the map: no stale fire
   damage or old visual emitter should remain.
6. Force melee: compare both complete bashes with the prior build. They should
   cycle faster visually without the added mace sound spam. Native melee damage
   cadence is independent. Compare an ordinary Fire Thrower to confirm its
   timing and sounds remain unchanged.
7. Compare character height and shadows with other troops: 10% smaller in every
   action. Trousers retain the old color until the separate art review/export.

## Reproduce, preserve other updates and diagnose

`install_fire_siphoner_flame.ps1 -DryRun` builds a committed export plus the two
hash-pinned Garrison source inputs from the preserved installed Medium release:
`runtime/economy/recruitment-release/units-source-20261004-163020-237513/runtime/units/src`.
An archived copy can be supplied with `-BaselineSource`. It does not read the
current dirty Garrison sources. Keep those inputs with the release package.

The installed prerequisite is **0.1.45**, SHA256
`06F6AACC58FA2D0E8C01C0CE27446AB5011F86E3D9D02B5CC874133607EA976B`.
The compiled preservation check compares all unrelated methods and type layouts
against that actual DLL, including its Medium/Garrison work and armor-group audio
repair. Five Siphoner classes, two fire-hook methods, the exact sprite load scale,
startup wiring and release metadata may differ. Another installed runtime must
be audited before installation. The isolated audit preserved 702 unrelated
compiled methods and 148 type layouts, excluding only the added melee field.

Omit `-DryRun` after SHCDE closes to install DLL/info only. The installer never
launches, closes or controls the game. It checks that the baseline has not changed,
backs up DLL/info/receipt, verifies all other installed troop art/audio/config,
and restores the previous files on failure.

Offline checks cover continuous contact/lifetime, bounded particles, native firing
sequence hashes, held sockets in eight facings/three aim banks, exactly half of
original-cadence ignition windows, resistance, API/identity separation and
installed asset compatibility. A contact sheet of level aim frames 19/20 and
first recovery frame 24 was inspected in all eight facings. These checks do not
prove live hook behavior, gameplay balance or visual acceptance.

`checks/fire_siphoner_native_harness.py <CrusaderDE.dll> --output <report.json>`
executes the pinned native burn routine in isolated Unicorn memory. It covers
zero/nonzero table results with exact contact, unscoped/mismatched identities,
native protected records, fire resistance/aura composition, health bars,
attacker ownership and lethal native fire-death routing. Managed context hooks
are simulated; their implementation is separately checked by UnitsChecks.
Two scalar cadence cases retain all 32 phases at 96 versus 64 ticks. These are
offline checks, not a live engine timing or sound acceptance test. Requires
Python and `unicorn`; never opens a game process.

Logs: `Fire Siphoner combat ready`, `grenade replaced by stream`,
`first native 2D stream drawn`, and `Fire Siphoner totals`. Totals distinguish
stream starts, **verified damaging contacts / HP removed**, contacts without
HP loss, and successful native fire-creation calls. The old 0.1.45 "burn contacts"
counter counted attempts and is not evidence of damage. New first-contact logs
include actual HP loss and victim flags. Historical 0.1.46–0.1.48
`Fire Siphoner mace accents` counts are per-damage sound requests, not audible
strikes; that producer and log are removed in 0.1.49.
Live acceptance is pending the author; packaging is not in-game acceptance.

## Sound-removal release

`install_fire_siphoner_audio_removal.ps1` builds the committed installed 0.1.48
baseline plus only the committed removal class, matching version metadata and
absence checks. It compares every unrelated compiled method/type with the actual
installed DLL, preserves all installed art/audio/config, and replaces DLL/info
only while the game is closed. It does not launch or close the game. The older
0.1.46 installer above is historical, not the removal deployment route.
