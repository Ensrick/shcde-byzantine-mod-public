# #64 selection-bar split, staged for the Units fold

State: **PROPOSED** (built and checked offline; not installed; author in-game verdict pending).
GitHub #64 / S-EDITOR-02: "Selected-unit bar groups custom units with their vanilla donor".

## Why it is staged here

The installed Units is 0.1.71 (DLL 178aedb3): compiled from 940052eb
`art/vanguard/game_ready_r135/baseline_source/runtime/units/src` overlaid with
`art/vanguard/game_ready_r137/src` (DLL da5e9f37, reproduced byte-identically by
`docs/issues/rebaseline-20261012/scripts/repro66.py`), plus IL layers (`docs/issues/rebaseline-20261012/PLAN.md`).
`runtime/units/src` at HEAD is the stale 0.1.50 tree and does not build against the installed Script
Extender 2.14.1 (pre-existing CS1061 on `GameUnit.N00000569` / `N0000019A`). **This patch lands in
`runtime/units/src` only after the A1 rebaseline** makes the installed base the one tree; until then nothing
in Units can be installed. The code is written and built against that base, and every base member it uses
(`UnitPlacement.TryReadTag(int, out int, out UnitVariant, out int, out int)`, `UnitVariant.Key/Loadout/Chimp/
DisplayName`, `UnitCatalog.Variants` (8) and `DanishAxe/SwordShield/OneHandAxe`, `UnitsPlugin.garrisonReceipts`,
the `try { panel = new EditorPanel(...)` block, EditorPanel's `<plugin>/assets` folder) was cross-checked
against an ilspycmd decompile of the installed 178aedb3 DLL.

## Files

| File | Goes to | What |
|---|---|---|
| `src/SelectionBar.cs` | `runtime/units/src/` | Hooks `HUD_Troops.SetupSelectedTroops` (re-lays the bar after native) and `MainViewModel.TroopsLeft/RightClickCommand` (carrier clicks by ID while split). |
| `src/SelectionBarPolicy.cs` | `runtime/units/src/` | Pure: kind and carrier tables, group order, paging, click semantics (`IdsToDeselect`). |
| `checks/SelectionBarChecks.cs` | `runtime/units/checks/` | 75 offline checks: policy, installed Assembly-CSharp / crusader.txt / ByzantinePreview facts, wiring. |
| `overlay.py` | (tool) | Copies the three files into a units tree and makes the anchored edits: UnitsPlugin.cs (field + guarded construction before the editor panel), UnitsChecks.csproj, checks/Program.cs (`--selection-bar-only`). Idempotent; fails on a missing anchor. |
| `build_check.py` | (tool) | Reproduces the 940052eb base (must hash da5e9f37), overlays, builds plugin and checks, runs the checks. |
| `check_log.py` | (tool) | Log gate for a preserved `LogOutput.log`: registry line present, no fault line; `--expect-split`, `--expect-clicks`. |

Fold: after the A1 go, `py -3 runtime/units/pending/selection-bar-64/overlay.py runtime/units`, bump the
version (the three places must agree: `ByzantineUnits.csproj` `<Version>`, `UnitsPlugin.Version`,
`info.json` `Version`; installed is 0.1.71, so the next unused number is 0.1.72), add the changelog entry
below, then remove this folder in the same commit.
The installed 178aedb3 itself disagrees with itself: `[BepInPlugin]` 0.1.71, `UnitsPlugin.Version` const
0.1.68, InformationalVersion/FileVersion 0.1.69, installed info.json `Version` 0.1.69 plus a stray
`version` 0.1.68 (PLAN.md L8 "version unify").

The UnitsPlugin.cs hunks overlay.py makes (the checks hunks are in overlay.py):

```diff
@@ fields, after the Garrison bridge
         private static GarrisonReceiptBridge garrisonReceipts;
+        private static SelectionBar selectionBar;
@@ Start(), after the failed-start catch that returns, before the editor panel
+            // #64: each Byzantine kind gets its own group on the troop selection bar. A failure here
+            // keeps native grouping and must not stop the rest of the plugin.
+            try { selectionBar = new SelectionBar(logSource, placement, unitsDirectory); }
+            catch (Exception ex)
+            {
+                selectionBar = null;
+                logSource.LogWarning("Troop selection bar split unavailable; Byzantine units stay in their carrier's group. " + ex);
+            }
             try
             {
                 panel = new EditorPanel(logSource, placement, unitsDirectory);
```

The plugin has no teardown path (the game destroys the plugin object during startup), so like the other
runtimes the bar lives for the process; `SelectionBar.Dispose` removes its hooks and buttons if called.

Run: `py -3 runtime/units/pending/selection-bar-64/build_check.py <new empty dir> [--full]`.

## Behaviour (ported from the Expansion mod's VariantSelectionBar, team-colour art dropped)

- Kinds: Vanguard, Sentinel, Fire Siphoner, Cataphract, Icon Bearer, each Varangian loadout (three
  groups), and ByzantinePreview's Hoplite and Border Rider. Catalog kinds by `UnitPlacement.TryReadTag`;
  Preview kinds by reflection on `PreviewPlugin.hoplites/borderRiders` `.ReadIdentity(int, out int, out bool)`.
  Missing Preview: those units stay in their carrier's native group (one log line).
- Each kind is its own group right after its carrier's, eight groups a page. Its button copies the
  carrier button's style and shows the kind's editor menu icon (`assets/menu_<kind>.png`; the carrier's
  art with one warning if missing). Tooltip: native's carrier phrase with the carrier's word replaced
  ("Select / Deselect Varangians (Danish axe)").
- Kind button: left keeps only that kind, right drops only that kind. Carrier button while a kind of it is
  split off: left keeps only its plain units, right drops only its plain units; otherwise native.
  Clicks pass the IDs to deselect to `EngineInterface.TroopSelectionChanged` (it deselects what it is
  given); keeping nothing uses native's deselect-by-type. Ignored while paused, as native.
- Singleplayer only. Any exception restores native's layout and leaves the bar native for the session.

Evidence lines (plugin log, Info/Warning): `BZSTAT ... feature=selection_bar` with `kind=registry` at start,
`kind=summary event=first_split_layout` (groups, pages, native and kind counts) once,
`kind=summary event=first_click` once per target and button, `kind=registry event=preview_identity_bound`,
and on failure `kind=fault state=faulted` plus at most one `kind=counter state=faulted` per 400 ticks.

## Changelog entry for the fold

```
## 0.1.72 selected-unit bar split (#64) (<date>)

- #64: the troop selection bar gives every Byzantine kind its own group right after its carrier's
  (Vanguard, Sentinel, Fire Siphoner, Cataphract, Icon Bearer, each Varangian loadout, Hoplite, Border
  Rider), with its editor menu icon, its own count and native's tooltip wording. Left/right click keeps or
  drops exactly that kind by unit ID; the carrier's own group acts only on its plain units while a kind is
  split off. Port of the Expansion's VariantSelectionBar without team-colour art. Singleplayer; any failure
  restores the native bar for the session (BZSTAT fault line). Offline: 75 selection-bar checks PASS.
  Author in-game acceptance pending.
```
