# Changes

## Retired from the game (2026-11-26)

Installed 0.1.4 moved to `BepInEx/plugins_archive` with `tools/game_install/retire_plugin.py`
(receipt `runtime/game_install/retirements/20261126-161234-retire.json`). It refused at every
startup because of its stale Preview pin (FWP-D2-05) and drew nothing. No source or version change;
restore with the receipt's command. See INSTALLED.md.

## 0.1.2 source candidate (R164, 2026-10-14; NOT INSTALLED)

Correct independent horse/rider simulation clocks, standing and moving seat
anchors, native release timing, resolution-aware sampling, and late Preview
repaint repair before the camera draws. Add bounded assignment diagnostics.
The corrected exporter isolates lower geometry after frame evaluation; the
native forward pilot has zero rider pixels in all 512 lower diagnostic frames.

The source build and pilots are not a completed game fix. The full corrected
29-action bank and variant export remain open. A mandatory layer contract and
package checks refuse the old failed bank or partial pilots. No new native
detour, gameplay/state/stat/audio write or game launch is part of this step.
See correction_r164/README.md for evidence and stated test boundaries.

## 0.1.1 (2026-10-11)

INSTALLED 2026-10-11 22:44, author verdict pending (receipt
runtime/abi/receipts/20261011-224352.json, replaced 0.1.0; FWP-U-36; Claude,
with the author's leave of 2026-10-11 to fix Byzantine-family bugs directly;
owner Sol).

info.json named its key "Guid". The Script Extender reads info.json with
System.Text.Json defaults, which match property names case-sensitively, so
ModInfo.GUID stayed empty and SE refused the folder at every launch (SE
v2.14.1 GameAssetModManager.cs:433 and :449-453; LogOutput.log of 2026-10-11
21:28, written by the cdt-gh5 windowless self-test (install journal 21:28:49
to 21:41:04), line 32: "Mod at [...ByzantineBorderRiderActions] declares no
GUID in its info.json and cannot be registered"). Unregistered, the plugin was
listed to multiplayer lobbies as a bare gameplay mod (GameNetworkAPI.cs:
302-310). The key is now "GUID", matching the BepInEx GUID, so SE registers
the folder; NetworkMode stays undeclared (Clientside, ModInfo.cs:74), which
fits this plugin: it only repaints sprites and reads unit state (no
simulation writes, src/Plugin.cs:134 and :140-151).

Version only otherwise: the BepInEx version and the art-route-ready log line
read 0.1.1. The art bank, the bridge and its Preview pin are unchanged, so
the plugin still refuses at startup while the installed Preview differs from
art/preview.sha256 (FWP-D2-05, R138 failed in the author's review of
2026-10-09; not changed here).

##0.1.0 — October9, 2026

Initial isolated companion for the approved R138 Border Rider base art bank:
29 actions, independent horse/target headings and shot/gait clocks, both-layer
owner colour, upright relaxed/attentive spear idles, approved lift and grounded
falls. Uses a guarded saved-identity adapter and managed SpriteMapping hook;
existing stats, audio, orders, config and shared plugin DLLs are preserved.

Pre-install regressions hardened the lift-to-rest clock join, later deselection,
current-request restoration after renderer pooling and disarmed paired ghosts.
Actual Awake/persistent-driver test invocation includes destruction of the
original plugin shell and delayed native sprite readiness. Read the review
records for simulated boundaries and remaining live verification.

Base art is Bay/Chi-Rho. Other coat/shield exports, disease without blood and the
separate automatic hybrid melee-pursuit controller remain unfinished. Installed
state is established only by the deployment receipt; author acceptance is pending.
