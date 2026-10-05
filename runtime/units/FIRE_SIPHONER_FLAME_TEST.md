# Fire Siphoner: continuous stream test (0.1.45)

Author direction: a steady stream while attacking, with half the previous ground
ignition opportunities per unit of game time, regardless of emission rate.
Ground fires retain their native lifetime and spread. The approved character art,
90% fire resistance, voices and other troops remain unchanged.

## Current behavior

- Exact-tagged Siphoners acquire targets within 14 tiles. Distance checks use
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
   11 and 14 tiles, wall targets and downward shots.
4. Inspect burning deaths. Repeated exposure to flammable ground should provide
   less frequent ignition opportunities; the stream must remain continuous even
   during windows in which it cannot create ground fire.
5. Compare the Siphoner's fire resistance with an ordinary Fire Thrower and with
   the Icon Bearer aura. Pause/unpause, save/load and leave the map: no stale fire
   damage or old visual emitter should remain.

## Reproduce, preserve other updates and diagnose

`install_fire_siphoner_flame.ps1 -DryRun` builds a committed export plus the two
hash-pinned Garrison source inputs from the preserved installed Medium release:
`runtime/economy/recruitment-release/units-source-20261004-163020-237513/runtime/units/src`.
An archived copy can be supplied with `-BaselineSource`. It does not read the
current dirty Garrison sources. Keep those inputs with the release package.

The installed prerequisite is **0.1.44**, SHA256
`67525D73378F2DE8FB8C4C1196CE3230BCF3B841F9621B00768CA588B60CB435`.
The compiled preservation check compares all unrelated methods and type layouts
against that actual DLL, including its Medium/Garrison work and armor-group audio
repair. Only four flame classes, release metadata and the startup version text
may differ. Another installed runtime must be audited before installation.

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

Logs: `Fire Siphoner combat ready`, `grenade replaced by stream`,
`first native 2D stream drawn`, and `Fire Siphoner totals`. Totals distinguish
stream starts, burn contacts and successful native fire-creation calls.
Live acceptance is pending the author; packaging is not in-game acceptance.
