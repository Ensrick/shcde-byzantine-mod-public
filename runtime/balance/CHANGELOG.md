# Byzantine Vanguard balance changelog

## 0.1.0.1 (2026-11-27; PROPOSED, staged, not installed)

Metadata-only release on the installed 0.1.0 source (6bee277de; side branch, because main has later
runtime/shared changes). The installed DLL (3FF8A29A) is a loose file in BepInEx/plugins, so the Script
Extender never reads an info.json for it and lists it to lobbies as a gameplay mod (SE v2.14.6
GameNetworkAPI.cs:302-310). This release ships in its own folder BepInEx/plugins/ByzantineVanguardBalance/
with info.json: GUID ByzantineVanguardBalance (the BepInEx GUID), Manifest 1, NetworkMode 0 (Clientside).
The BepInPlugin version becomes 0.1.0.1; source, assembly identity (1.0.0.0) and behaviour are unchanged.
The loose DLL must be retired in the same install.

Multiplayer gate verified per call at 6bee277de: ExactUnitStatsRuntime.Enabled returns false in a
multiplayer game (runtime/shared/ExactUnitStatsRuntime.cs:168-175, GameNetworkAPI.IsMultiplayerGame) and
every writer checks it first (OnTick :189, OnMelee :285, OnProjectile :326); the save handler only reads
records. The installed config has General.Enabled = false (the plugin was superseded by
ByzantineRosterBalance on 2026-10-02), so VanguardBalancePlugin.Start returns before any hook is
installed. Lead decision 2026-11-27 under the author's 2026-11-26 NetworkMode 0 approval.

## 0.1.0 (2026-09-27)

First-test exact Vanguard balance (runtime/balance/README.md).
