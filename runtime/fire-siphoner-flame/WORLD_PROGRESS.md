# World-space stream slice, 2026-10-03

Author authorized starting hit/tile integration while testing the game. Everything
here is **staged offline**. No installed files changed, no live process inspected,
no desktop/game input, no game launched or closed.

## Implemented and checked

- `WorldStream.cs`: normalized 3D nozzle origin/direction; expanding stream radius;
  continuous swept-box obstacle intersection; vertical troop-capsule intersection;
  separate ground/building contact records. Unknown map cells stop the trace.
- `StreamBurst.cs`: committed direction and a travelling front/tail, simulation-tick
  pulses, one hit intent per eligible global victim ID per pulse, no repeated
  paused-tick damage, exact-source identity/owner gates, attack-token replay guard,
  cancellation and map reset. Initial target death does not cancel the direction.
- `FlameDrawer.DrawWorld`: receives the same clipped world interval, projects its
  particle centers through a caller-supplied world projection, and limits billboard
  lengths at that interval. It is separate from the character renderer. Native
  lateral occlusion, depth sorting and appearance are not live-tested.
- `NativeReadSnapshot.cs`: compiled against the **installed** Script Extender.
  Read-only unit coordinates/global ID/owner/state/height and native tile ID,
  height, building ID. It requires the host's actual engine lock and verified
  native-build gate. It has no subscription and was **not invoked against the game**.

Release build: zero errors/warnings. **38 offline assertions** cover multiple hits,
elevation separation, walls, thin blockers, parapets, actual ground contact,
building contact without automatic ground ignition, unknown-cell blocking, pulse
deduplication, same-owner and caller-excluded allied troops, ordinary carrier
exclusion, source reuse, cancellation/death/ownership/movement, expiration and reset.
`world_checks.json` contains six exact fixture results. `review_world.py` creates
`review/world_trace_cases.png`, inspected by the agent. Geometry figures use common
synthetic units, not measured native wall or soldier dimensions.

Blockers use a conservative L-infinity radius envelope. This can stop a stream
slightly early near oblique corners. Capsule queries minimize distance to a vertical
body axis against the expanding radius. These are custom prototype collision
volumes; they are not native game hitboxes. Traversal is bounded to 1,024 cells,
64 solid volumes per cell, range 16 cells and end radius one cell.

## Still to connect before an in-game build

1. **Calibration:** native `r_CurrentWorldPositionX/Y` are sub-tile coordinates;
   inspected `UnmanagedVector2Extensions` converts by eight. Native height bytes,
   unit elevation, packed map coordinates, structure tops/parapets and the 3D
   nozzle need a verified common metric/basis. Raw tile height is not a wall's top.
   `NativeReadSnapshot` intentionally returns raw values rather than guessing.
2. **Live scene bridge:** under the simulation lock, resolve source through existing
   `UnitPlacement.TryReadTag`, enumerate alive nearby bodies with current global
   IDs, and filter diplomacy through native relationships. Every `StreamBody`
   requires an explicit `AuthorizedDamageTarget`; sharing a different owner ID
   alone must not make an allied troop a valid enemy. Populate actual solid
   volumes, eligible surface IDs, and a matching Unity projection/depth policy.
3. **Emission event and animation:** subscribe to the exact tagged source's native
   release with a unique attack token. Do not suppress its pot until burst startup,
   damage bridge, effect and matched held-pose timing are ready. Refresh R3 sockets
   after its export; current installed atlas remains finish_r1.
4. **Fire damage adapter:** current outputs are `FireHitIntent` only. No HP writes,
   damage calls or death logic are performed. Extend the existing guarded shared
   native fire route rather than stacking a second overlapping detour. Validate
   fire resistance/aura, attribution, death selection and current victim identity
   before native delivery. Reuse unit slots only after rechecking global IDs.
5. **Ignition adapter:** contacts produce at most one candidate per stable surface
   or building per burst. There is no random roll, eligibility override or native
   fire creation yet. A failed future roll must remain recorded. Building ignition
   and optional ground ignition have separate policies/caps. Hitting a wall defender
   does not create either contact merely from its feet's tile.
6. **Clock/profiles:** draw and hit controllers must share start tick, speed and
   emission/lifetime settings. The `100` hit-intent amount, 4-tick pulse and sample
   body sizes are harness values, not accepted balance. No fuel/refill/afterburn
   system was added. Current core needs each simulation tick; skipped snapshots
   do not cause catch-up damage against a later world. Persistence is not implemented.
7. **Deployment/QA:** once linked, install with the game closed and verify actual
   native coordinates, obstruction, visibility, zoom, elevated targets, interruption,
   damage, ignition and ordinary Fire Thrower isolation in the user's session.

The active game still uses its original native firepot. Neither the separate visual
prototype nor this world controller has been installed or activated.

## Reproduce this slice

```powershell
dotnet build runtime/fire-siphoner-flame/ByzantineFlamePrototype.csproj -c Release
dotnet build runtime/fire-siphoner-flame/checks/FlameChecks.csproj -c Release
runtime/fire-siphoner-flame/checks/bin/Release/net481/FlameChecks.exe --world runtime/fire-siphoner-flame/world_checks.json
py -3.13 -B runtime/fire-siphoner-flame/review_world.py
py -3.13 -B art/fire_siphoner/flame_candidate/r1/check_parity.py
```

The final command separately verifies the earlier approved visual plan remains
unchanged. No command installs into or launches the game.
