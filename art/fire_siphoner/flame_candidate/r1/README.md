# Separate flame stream: first visual prototype, 2026-10-03

Author request: start a trial-and-error flame effect, referencing game fire.
**Review candidate, not installed. No combat behavior changed.**

## What was built

An independently animated stream of the game's original `body_fire-0` through
`body_fire-31` sprites. Narrow at emission, wider and fading as the flame travels.
`profile.json` controls emission density, speed, width, length, lifetime and seed.
The first sparse pass looked dotted; one emission per simulation tick and longer
overlapping sprites produced the current continuous-looking jet. No AI-generated
flame art, edited soldier atlas, baked model fire or shared asset replacement.

`extract.py` reads installed `resources.assets` through UnityPy. Its manifest records
the source file hash, Sprite path IDs, texture names, pivots, scale and extracted
PNG hashes. We inspected all 144 `body_missile_fire` frames (these contain arrows,
so were not used), the first 32 `body_fire` and `body_fire2` frames. `body_fire`
provided the cleaner flame tongue. Smoke is extracted for future reference only;
no smoke or ground fire is added to this pass. Native image files are ignored local
references, not a distributable asset pack.

The preview uses the installed **finish_r1** character atlas and its exact saved
nozzle offsets. The approved R3 stepping footwork and +/-18-degree aim are **not
yet exported**. The low/high preview therefore shows the old installed small pitch
range. Do not describe it as proof of the newly approved aim angles or wall reach.

## Review files

- `review/right_burst.gif`: 2x nearest enlargement of game-size sprites, full burst
  and disappearing tail; no additional pixel sharpening or painted detail.
- `review/eight_directions.gif` and `.jpg`: all eight facings.
- `review/aim_bands.gif` and `.jpg`: installed low/middle/high nozzle orientations.
- `review/burst_phases.jpg`: start, growth, full stream, cutoff, tail, cleared.
- `review/isolated_burst.gif`: effect alone.

Agent inspected the native reference sheets, full burst phase sheet, all eight
direction proof, and low/middle/high proof. The author approved the shown visual
prototype; `author_approval.json` records the scope. These are
offline composites using ordinary alpha blending, **not in-game screenshots**.
They do not certify the game's actual fire material, occlusion or camera behavior.

## Staged runtime route

`runtime/fire-siphoner-flame/FlamePlan.cs` implements the same deterministic particle
plan. `FlameDrawer.cs` is a separate pooled Unity SpriteRenderer adapter. It compiles
against installed Unity assemblies but has **no plugin registration or native hook**.
The main ByzantineUnits plugin and installed files are unchanged.

The next [world-space implementation slice](../../../../runtime/fire-siphoner-flame/WORLD_PROGRESS.md)
is staged with 38 offline geometry/lifecycle checks and a shared clipped-path
drawing method. Native damage, ignition and live scene calibration remain pending.

Checks: 42 review ticks across 10 facing/aim combinations, **5,400 particle records**
matched between compiled C# and Python; maximum numerical delta
2.22e-16. Current peak is **30 live particles per unit**, with a hard 40-renderer
pool limit. All 420 direction/aim effect frames fit their canvas. Expired bursts,
emission cutoff, negative/very large elapsed ticks and invalid directions were checked.
These planner checks do not exercise a live Unity scene, pooled game units or fog.

The adapter requires exact `byzantine:fire_siphoner` identity/global ID and explicit
emission start. It clears on caller-reported cancellation, death, hidden device,
identity mismatch, expired burst or rewound tick. Hidden units' effects are hidden;
the caller still has to supply correct native visibility. It does not infer those
conditions from render appearance or native carrier identity alone.

## Next integration slice

1. Review the effect's shape, thickness and flicker before treating settings as final.
2. In a guarded experimental runtime route, load native GM 118 sprites directly
   through `GetGMSprite`, selecting the actual native fire material after inspecting
   the projectile renderer. Do not copy the soldier team-color material onto flames.
3. Resolve attachment by **final displayed private slot + alternate flag**. Verify
   the attachment table's atlas hash. Transform the socket through its renderer,
   preserve projected-axis magnitude, and start once per actual emission event.
4. Supply simulation time, exact identity, attack validity and fog visibility.
   Validate sorting against terrain, troop, building and wall layers. The staged
   drawer currently uses a caller-selected constant sort order; it does not solve
   depth across an extended stream or obstruction. Add an overall effect budget.
5. Test pause, cancellation, death, scene change, slot reuse, camera rotations/zoom,
   elevated aim and multiple units. Current plan assumes a stationary firing hold;
   moving-nozzle trails need birth-position snapshots instead of moving old particles.
6. Add combat only after visual routing is proven. Damage, obstruction, building
   ignition, optional surface ignition, fuel and refill remain separate work in
   `runtime/FIRE_SIPHONER_RESEARCH.md`. A visual particle must never spawn damaging
   fire or deal damage during Unity drawing. The native carrier pot is unchanged
   until an exact-identity controller is intentionally implemented and tested.

No live game was launched, no desktop used and no install performed.

## Reproduce

From repository root, with the existing UnityPy dependency folder for Python 3.13:

```powershell
py -3.13 -B art/fire_siphoner/flame_candidate/r1/extract.py
py -3.13 -B art/fire_siphoner/flame_candidate/r1/preview.py
dotnet build runtime/fire-siphoner-flame/ByzantineFlamePrototype.csproj -c Release
dotnet build runtime/fire-siphoner-flame/checks/FlameChecks.csproj -c Release
py -3.13 -B art/fire_siphoner/flame_candidate/r1/check_parity.py
```

The profile values are visual experiments in sprite world units, not accepted
combat range or balance. Runtime defaults currently mirror that profile; parity
checks catch divergence when tuning. The reviewed images and source receipts are
local; the original character sources, atlases and installed package are preserved.

Primary references rechecked 2026-10-03:
[projectile API](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/api/SHCDESE.API.GameProjectileManagerAPI.html),
[simulation ticks](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/api/SHCDESE.API.Components.Timer.StrongholdFrameProvider.html).
These expose projectiles and timing, not a ready-made flame beam. The rendering
approach follows the local published feasibility note's separate sprite proposal;
native fire behavior there is documented static research, not tested stream combat.
