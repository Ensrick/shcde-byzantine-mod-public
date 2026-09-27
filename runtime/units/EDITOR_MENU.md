# Place Byzantine Troops — editor tab

The editor tab is owned by `ByzantineUnits` (`src/EditorPanel.cs`). It is inserted after the
native Bedouin tab in `HUD_Main.BottomTabs1`, using the native `BTN_RADIO_Image` style. Its icons
are derived from real idle atlas frames by `tools/build_editor_menu_art.py`.
The 60×70 spear-shield resource displays at 30×35 in the native tab. It and ten
transparent 44×55 unit icons are copied by `install.ps1` into the plugin's
`assets` folder. The static 496×90 strip proof is
`review/editor_byzantine_tab_mock.png`; it is **not** an in-game screenshot.

The spear shield uses the author's chosen image. `tools/cutout_user_shield.py`
removes its white background and external cast shadow. `tools/polish_tab_shield.py`
reduces the spear within that shield, softens its fine detail at native size, and
preserves the shield silhouette. `tools/build_editor_menu_art.py` rebuilds this
60×70 normal icon and its hover, selected and disabled palette states. The
source and repeatable reduction rules live in `art_sources/` and `tools/`. Native
reference crops can be extracted locally from the installed game with
`review/extract_native_tabs.py`; they are intentionally not committed.

Clicking the new tab sets the game's native Bedouin editor page (`SubMode=51`,
`buildScreenID=20`). The eight native Bedouin buttons are temporarily hidden and our ten
unit-choice buttons occupy the panel at x=1+47i, y=2. Each picture shows the complete idle
silhouette without a button border. The last picture ends at x=468, inside the native HUD clip.
The tab starts the game's own scroll transition and page sound when selected, including when
switching directly from the Bedouin tab, which shares native screen 20.
The plugin hides only the stock buttons' attached
`PropEx.ButtonVisibility` while its tab is active and restores the value captured immediately
before hiding them on exit or HUD detach. The game alone controls each native button's
`Button.Visibility`, enabled state, and page transitions. Native callbacks and mapper commands
are not replaced. The tab order is:

1. Hoplite
2. Sentinel
3. Vanguard
4. Border Rider
5. Cataphract
6. Varangian — Danish axe
7. Varangian — sword and shield
8. Varangian — one-hand axe
9. Icon Bearer
10. Fire Siphoner

Each Varangian button arms its own saved loadout identity directly. The separate developer
Cheer control remains in `ByzantinePreview` for animation QA.

## Cross-plugin contract

`ByzantinePreview` should register on the Unity thread, retrying until the `ByzantineUnits`
assembly is present. The public static methods on `ByzantineUnits.ByzantineEditorMenuApi` are:

```csharp
bool RegisterExternal(string key, string owner, Func<bool> ready,
    Func<bool> tryArm, string iconPath);
bool RegisterAuxiliary(string key, string owner, Func<bool> ready,
    Func<bool> tryRun, string iconPath);
bool IsAvailable { get; }
bool IsActive { get; }
```

Use owner `ByzantinePreview` and keys `byzantine:hoplite`, `byzantine:border_rider` and
`byzantine:hoplite:cheer`. Registering the same key and owner again replaces its delegates;
a different owner cannot claim it. `ready` must return true **only** when its exact placement
route and art are ready. `tryArm` must arm that route and report success. The tab never maps an
external key to a stock placement fallback. An absent or false callback visibly dims its tile
and disables hit testing. The Border Rider icon can still be displayed while placement is
pending. `iconPath` overrides the committed menu picture only when it points to a final
44×55 PNG. A raw 96×76 `button.png` leaves the committed full-body picture in place; rerun the art script
when a source portrait changes.

The old `ByzantinePreview.EditorButtons` overlay should be suppressed only after successful
bridge registration **and** `IsAvailable=true`; registration alone can succeed when the Units
plugin is off, has no art, or fails to attach its HUD. The fallback remains in those cases.
The registered Cheer callback remains available to `ByzantinePreview`.

## Offline validation and remaining live check

Run `py -3 runtime/units/tools/build_editor_menu_art.py` after changing source portraits, then
`py -3 runtime/units/tools/render_editor_menu_mock.py`. Build
`runtime/units/ByzantineUnits.csproj` and run `runtime/units/install.ps1 -DryRun`; this does not
install or launch the game. The real HUD still needs an author-supervised visual and click
check: tab placement, stock-tab restoration, exactly ten unframed buttons, pending Border Rider
disabled, three distinct Varangian placements, Cheer, tagged placements, and no stock unit takeover.
