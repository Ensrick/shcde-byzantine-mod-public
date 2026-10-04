# Fire Siphoner: first in-game flame test (0.1.39)

This update adds the reviewed separate flame graphics to the actual SHCDE unit.
The native projectile-spawn Post event starts the effect only for an exact live
`byzantine:fire_siphoner` identity. Ordinary Fire Throwers remain unchanged.
The displayed sprite's nozzle socket supplies the start position and direction,
including the private low/high aim banks. Native `body_fire` sprites and their
native material are drawn by a separate pool of 2D SpriteRenderers.

The stream uses simulation ticks, so pause/speed changes follow the game clock.
Emission ends when the weapon lowers; existing flames travel and fade from the
captured origin. Movement, death, a reused identity or map/load changes clear it.
An invisible source hides the effect. Maximum 64 simultaneous emitters, 40 pooled
sprites per emitter. The new option `FireSiphoner.FlamePreview` defaults to true.
The runtime rejects nozzle metadata if the installed Fire Siphoner atlas changes.

**Combat remains the native Fire Thrower's firepot attack.** Its projectile is
still visible, and its impact handles damage, ground/building ignition and credit.
The flame stream does not yet damage every troop along its length. Neither the
experimental WorldStream collision module nor native damage detours were added
to this test. Wall occlusion uses the source body's sort order and needs further
work. The initial stream length is visual, not calibrated to native attack range.

The previously approved R3 footwork has not been exported into this build. This
is a focused flame runtime update; the installed character atlas remains intact.

## What to test

1. Place a Fire Siphoner using the Byzantine editor page, start a battle against
   nearby enemies, and look for a stream from the horn nozzle during each shot.
2. Attack toward different facings; check attachment, direction, length, width,
   layering and whether it stops emitting before he lowers the weapon.
3. Try targets on walls and on the ground, including shooting down from a wall.
   Report clipping separately from native impact/damage behavior.
4. Give a movement order during firing; kill a firing Siphoner; pause/unpause;
   save/load or leave the map. No persistent floating streams should remain.
5. Put an ordinary Arabian Fire Thrower next to him: it must retain stock art
   and must not receive this stream.

Live visual/combat acceptance is pending the author's test. Offline checks cover
the installed API members, exact sprite/socket export, identity/art/voice
compatibility, native build guards and particle-plan parity. They do not prove
that the release event fires or that the effect looks right in the live scene.

## Reproduce and diagnose

Build `runtime/units/ByzantineUnits.csproj -c Release`. The project links the same
`runtime/fire-siphoner-flame/FlamePlan.cs` checked against the offline preview.
Run `py -3.13 -B runtime/fire-siphoner-flame/build_native_sockets.py --check`.
The socket builder pins the original 3496-record export and embeds its 768 firing
poses in `assets/fire_siphoner_sockets.tsv`. It does not repaint sprites.

Deploy with `runtime/units/install_fire_siphoner_flame.ps1`; it builds from a
committed export and updates only ByzantineUnits.dll and info.json, with backup,
hash verification and receipt updates. It refuses while SHCDE runs and never
launches or controls the game. `-DryRun` performs preflight only.

In BepInEx/LogOutput.log, look for `Fire Siphoner flame preview armed`,
`native release captured` and `first native 2D stream drawn`. A missing captured
release identifies an event-route problem; captured without drawn identifies
pose/identity/visibility handling. Exceptions stop only this preview for the
session and leave native combat intact.
