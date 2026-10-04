# Fire Siphoner flame renderer prototype

The main **ByzantineUnits 0.1.39** now has a first native-event-driven 2D flame
test using this `FlamePlan`, embedded nozzle sockets and the game's original
fire sprites/materials. See `../units/FIRE_SIPHONER_FLAME_TEST.md` for deployment
and concrete QA. It retains native firepot combat; continuous stream damage is
not implemented. This separate experimental assembly is not installed.

The [world-space controller slice](WORLD_PROGRESS.md) now adds height-aware
obstruction/body tests, separate surface contacts, tick-based hit intents and a
shared clipped-path drawing route. **38 offline checks pass.** It is staged;
native calibration, damage/ignition delivery and host subscriptions are not done.

Staged separate assembly, no registration, hooks or installation. See
`art/fire_siphoner/flame_candidate/r1/README.md` for the reviewed
offline effect, source provenance, repro commands and exact remaining integration.

`FlamePlan` uses simulation ticks and the projected nozzle axis. `FlameDrawer`
reuses supplied native flame sprites/material without mutating shared assets.
Its caller owns identity verification, actual emission events, displayed-slot
socket lookup, visibility, depth ordering, scene disposal and interruption signals.
The drawer does not apply damage, spawn projectiles, ignite terrain or buildings,
consume fuel, or infer a complete attack state machine. It is not game-ready combat.

Current defaults match the reviewed JSON profile. The compiled planner's output
matches 5,400 offline particle records to floating-point precision. Compilation
proves installed Unity type compatibility, not live rendering or hook correctness.
