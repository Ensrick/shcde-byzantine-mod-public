# Byzantine Hoplite balance changelog

## 0.3.1.1 (2026-11-26)

- Add info.json: GUID ByzantineHopliteBalance (the BepInEx GUID), NetworkMode 0
  (Clientside), approved by the author on 2026-11-26 ("Yes, add NetworkMode 0"). The
  Script Extender stops logging "Mod has no info.json" for this folder, and multiplayer
  lobbies list the plugin as client-side instead of a bare gameplay mod.
- Clientside is acceptable because every simulation write is gated per call:
  HopliteMovementRuntime.OnTick returns before any write when
  GameNetworkAPI.IsMultiplayerGame() (src/HopliteMovementRuntime.cs:43), and the optional
  standalone stats in runtime/shared/ExactUnitStatsRuntime.cs test Enabled (:217-224,
  multiplayer at :222) in the tick (:240), melee (:353) and projectile (:388) handlers.
- Otherwise version strings only (project, BepInPlugin). Built from the installed 0.3.1
  commit d3c852ed on branch claude/hoplite-balance-0.3.1.1-info-json; later main changes
  to runtime/shared/ExactUnitStatsRuntime.cs are not included. No changelog existed
  before this release.
- State: PROPOSED (staged bundle); install and silent launch check by the lead.
