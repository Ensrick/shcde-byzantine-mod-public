# ByzantineSdk changelog

## 1.0.0.4 candidate (2026-12-04; rig acceptance of APIShared #204 only, not installed)

- When the installed APIShared provides `MapperStartEvents` (APIShared PR #204), observe mapper starts
  through its shared `StartMapperItem` hook instead of the SDK's own detour. The order is: SDK start
  trace, camera Pre, the original once, camera Post, then `GameMapperAPI.OnStarted`. `OnStarted` is
  still skipped when the original throws.
- Bound by reflection with a soft `APIShared_Serp` dependency: without APIShared, or with a build
  lacking the type, the SDK keeps its own detour exactly as before. `PlaceMapperItem` and the building
  UI detours are unchanged. Assembly identity stays `ByzantineSdk, Version=1.0.0.0`.

## Source recovery (2026-10-22; not built or installed)

- Recover the durable owner and bounded mapper/availability diagnostics already installed in SDK
  `ed3b4af6`, using their committed October 11 sources and receipts. The original SDK project now
  includes all six implementation files; it no longer omits those later grafts.
- Preserve initialization, callback guards, shell retention, cleanup, mapper forwarding and the two
  existing 64-record diagnostic budgets. Use an ordinary private availability field with the same
  public property and store-before-trace behavior. No placement getters or new gameplay behavior.
- Keep assembly identity `ByzantineSdk, Version=1.0.0.0` and project Version 1.0.0. The installed plugin
  attribute 1.0.0.3/public Version constant 1.0.0 distinction is retained. Source/consumer review passed;
  candidate compilation, actual IL/ABI/lifecycle checks and installed launch remain pending. See PORTING.md.

## 1.0.0 (2026-10-08)

- New plugin. Hosts GameRecruitmentAPI, GameBarracksVariantAPI, GameMapperAPI, GameSimulationAPI,
  GameBuildingUIAPI and their types (namespace `ByzantineSdk`), ported from the private Script
  Extender 2.12 fork build installed with Garrison 0.5.4, so the Garrison and Naval run on the official
  SE 2.14.0. Behaviour is the installed build's; evidence in PORTING.md. Live acceptance pending.
