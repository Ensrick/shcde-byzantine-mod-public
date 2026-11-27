# Vanguard live slice probe changelog

## 0.1.0.2 (2026-11-27; PROPOSED, staged, not installed)

Metadata-only release. The installed 0.1.0.1 (A3CABE61) is a loose DLL in BepInEx/plugins, so the
Script Extender reads no info.json for it and lists it to lobbies as a gameplay mod (SE v2.14.6
GameNetworkAPI.cs:302-310). This release ships in its own folder
BepInEx/plugins/ByzantineVanguardLiveSliceProbe/ with info.json (GUID ByzantineVanguardLiveSliceProbe,
Manifest 1, NetworkMode 0). The loose DLL must be retired in the same install.

0.1.0.1 has no source of its own: it is the 2026-10-08 AbiMigrate rebind (R1, R2, R4) of 0.1.0
(D16FF06D, built from 6bd47f76; the source here does not compile against SE 2.14). The 0.1.0.2 DLL
is AbiMigrate of that same preserved input with --plugin-version 0.1.0.2 (deterministic, two runs
byte-identical, AbiMigrateVerify PASS); its IL differs from installed 0.1.0.1 only in the BepInPlugin
version string and the SHCDESE reference version (2.14.0 -> 2.14.6).

No simulation writes (checked in VanguardLiveSliceProbe.cs): it subscribes to OnUnitCreate,
OnUnitTransition, OnUnitAIStateChange, OnProjectileSpawn and the map load/unload events and only reads
unit/projectile fields and logs; it assigns no event argument or native field. Lead decision
2026-11-27 under the author's 2026-11-26 NetworkMode 0 approval.

## 0.1.0.1 (2026-10-08)

AbiMigrate rebind of 0.1.0 to Script Extender 2.14 (runtime/abi/receipts/20261008-072807.json).

## 0.1.0 (2026-09-27)

Guarded read-only Vanguard throw-order diagnostic (README.md).
