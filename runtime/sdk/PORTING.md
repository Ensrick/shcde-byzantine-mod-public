# ByzantineSdk: why it exists and how the port was proved

## Why

Until 2026-10-08 the Imperial Garrison (StrongholdStaticPreview) and ByzantineNaval called APIs that
existed only in an uncommitted private build of the Script Extender (a "fork" carrying the 2.12.0
identity): `GameRecruitmentAPI`, `GameBarracksVariantAPI`, `GameMapperAPI`, `GameSimulationAPI`,
`GameBuildingUIAPI` and their argument types. The official SE 2.14.0 update replaced that build, the
types vanished, and both plugins failed with TypeLoadException at startup: no Garrison recruitment
for any Byzantine unit, no naval placement (incident: `docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md`).

Keeping our own APIs inside someone else's binary means every SE release silently deletes them.
They now live in this plugin, which runs on the unmodified official SE, so SE updates are ordinary
dependency updates that `tools/abi` checks before they are applied.

## What was ported, from where

- Source of truth for the installed behaviour: the fork build installed with Garrison 0.5.4 on
  2026-10-04 (SHCDESE.dll SHA-256 D7013CE2..., kept in the SE 2.14 rollback backup).
- `GameRecruitmentAPI.cs`, `GameBarracksVariantAPI.cs`: the source snapshot
  `stronghold-static-preview/backups/garrison-native-ui-20261004-171753/` (taken before the v0.5.5
  edits). The newer v0.5.5 forms (rally points, purchase sound, a new 0xE2610 fingerprint) are on
  shcde-script-extender branch `preserve/garrison-sdk-extension-2.12-fork` (a725fe8) for the Garrison
  owner's next release.
- The other five API files: that same branch (unchanged between 0.5.4 and 0.5.5).
- Glue the fork had spread through SE internals: `ManagedHooks.cs` (EngineInterface start/place
  mapper, MainViewModel.setUpInbuilding, FatControler.NoesisGUIUpdateChecksInGame detours),
  `NativeHooks.cs` (the barracks finder clone hook and the C0942 formation context hook, in our own
  RedBird transaction), `SdkPlugin.cs` (the initialization order of SE's Plugin.cs).

Mechanical edits only: namespace `SHCDESE.API`/`SHCDESE.Detours` -> `ByzantineSdk`; `LogHelper` is our
BepInEx-backed logger; the two fork-only hook handles and `GameUnitManagerAPI.WithNativeRecruitmentCosts`
moved to `SeCompat.cs`, which computes the cost tables exactly as SE does (module base + the public
`GameGlobalsManager.UnitEUGoldCostTableRVA` / `UnitEUGoodTypeCostsTableRVA`).

## Evidence (2026-10-08, offline; live acceptance is the author's)

| Check | Result |
|---|---|
| Decompiled every ported type (ilspycmd) from the installed fork DLL and from ByzantineSdk.dll and diffed | identical except the `using` lines, logger call arguments, and the SeCompat touch points listed above |
| `AbiTests sdk-surface` against the fork DLL | all 10 public types, every public/protected member, identical signatures, no extras |
| Fork's own native execution test (`stronghold-static-preview/native-integration/tools/hook-execution`) compiled against this port and SE 2.14's RedBird 1.5.0 | PASS: 1,670 executed native finder checks (production transaction, forced GC, all skip branches) |
| Native fingerprints the APIs check at startup, recomputed from the installed CrusaderDE.dll (FBCB9319...) | 7/7 match, no base relocation inside any window |
| Hook map: every SE 2.14 byte pattern located in CrusaderDE.dll and checked against the SDK's patch and pristine-entry sites | 377/378 patterns located, no overlap; SE's transition hook inside the purchase routine is the one the API requires |
| `ManagedNativeArray.GetBaseAddress` (RedBird.Core) | returns the constructor pointer, so SeCompat's addresses equal SE's |
| `tools/abi/SdkSmoke` on .NET Framework x64 against the installed SE 2.14 assemblies | all 6 startup contracts resolve at run time; a mapper event raised through SE's internal `R3EventHook.Raise` (SeCompat) reaches an R3 subscriber; a placement observer's `SkipOriginal` round-trips (8/8) |

## Contracts

`Contracts.cs` checks at load (one log line each) the members a compile-time reference cannot
guarantee: the internal `R3EventHook<T>.Raise(T)` (bound by reflection to raise mapper events),
`BulkUnitDetours.c_game_unit_transition_hook2_c_game_player_buy_eu_mercenary`, the two
`GameGlobalsManager` RVAs, `EngineInterface.threadLock` and `MainViewModel.instance`.

## Consumers

The installed Garrison 0.5.4 and Naval 0.2.1 binaries were rebound to this SDK with
`tools/abi/AbiMigrate` (rule T1, plus a hard `[BepInDependency("byzantine.sdk")]` for load order),
installed as 0.5.4.1 and 0.2.1.1. Their owners' next source builds reference `ByzantineSdk.dll` and add
`using ByzantineSdk;`; nothing else in their source changes.

## Installed behavior recovered into source (2026-10-22)

SDK `ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0`, installed
October 12, contains later changes that had remained in committed IL-graft recipes rather than this
project's source. The original project now includes their source equivalents:

| Committed authority | Recovered behavior |
|---|---|
| `05e84febf0`, `runtime/garrison-editor-20261011/` | Mapper entry/gate/dispatch/placement diagnostics, activated for mapper 87, limited to 64 records |
| `fc4d082529`, `runtime/garrison-availability-20261011/` | Lifecycle/availability diagnostics with a separate 64-record limit; original availability store remains first |
| `5f2c749829`, `runtime/garrison-lifetime-fix-20261011/` | Independent hidden persistent owner, guarded immediate initialization and callbacks, retained shell resources, serialized/deferred cleanup |

The corresponding INSTALL.json and independent reviews remain historical evidence. Source recovery
changes SdkPlugin, ManagedHooks and GameMapperAPI and includes PersistentOwner, LifetimeTrace and
MapperTrace in the existing project. No native implementation, hook predicate, new placement API or
readiness policy is introduced. The private availability field uses a normal C# name while retaining
the public property and store-before-trace order. Bounded current consumer inspection found no
dependency on its generated private name; computed reflection remains outside that proof.

Actual installed assembly identity is `ByzantineSdk, Version=1.0.0.0, Culture=neutral,
PublicKeyToken=null`, with FileVersion 1.0.0.0. Keep project Version 1.0.0; BepInPlugin 1.0.0.3 is a
separate value. The public Version constant/readiness text remain 1.0.0, matching installed behavior.
The next committed build must stamp its actual new source commit rather than retain the old
InformationalVersion suffix `c4ba3534e777db7cb2f6bc5ae86addd13e309e2e`.

This is **source recovery only**, with source/consumer review complete. Original-project compilation,
actual candidate ParityGate/metadata/public ABI review, existing mapper/availability/lifecycle checks,
current dependency/cohort qualification, guarded installation and silent installed launch remain
pending. Preserve raw compiler/private-metadata differences and disposition each exact difference;
the existing 43-assertion lifecycle replay uses controlled boundaries and does not establish Unity or
native behavior. This source commit changes no installation or acceptance state.
