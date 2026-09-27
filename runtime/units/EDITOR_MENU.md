# Place Byzantine Troops — editor tab

The editor tab is owned by `ByzantineUnits` (`src/EditorPanel.cs`). It is inserted after the
native Bedouin tab in `HUD_Main.BottomTabs1`, using the native `BTN_RADIO_Image` style. Its icons
are derived only from the real unit `button.png` renders by `tools/build_editor_menu_art.py`.
The 30×35 tab artwork and eight 50×55 unit icons are copied by `install.ps1` into the plugin's
`assets` folder. The static 496×90 strip proof is
`review/editor_byzantine_tab_mock.png`; it is **not** an in-game screenshot.

Clicking the new tab sets the game's native eight-slot Bedouin editor page (`SubMode=51`,
`buildScreenID=20`). The eight native Bedouin buttons are temporarily hidden and our eight
type buttons occupy their strip at x=4+53i, y=2. The plugin hides only their attached
`PropEx.ButtonVisibility` while its tab is active and restores the value captured immediately
before hiding them on exit or HUD detach. The game alone controls each native button's
`Button.Visibility`, enabled state, and page transitions. Native callbacks and mapper commands
are not replaced. The tab order is:

1. Hoplite
2. Vanguard
3. Sentinel
4. Varangian
5. Fire Siphoner
6. Icon Bearer
7. Border Rider
8. Cataphract

The Varangian tile opens a small chooser for Danish axe, sword and shield, and one-hand axe.
This keeps eight unit **types** in the primary row while retaining three distinct saved
Varangian identities. A small Cheer button is separate from those eight slots. It exists for
the Hoplite victory-animation QA requested by the author.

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
pending. `iconPath` overrides the committed menu picture only when it points to a final framed
50×55 PNG. A raw 96×76 `button.png` leaves the committed crop in place; rerun the art script
when a source portrait changes.

The old `ByzantinePreview.EditorButtons` overlay should be suppressed only after successful
bridge registration **and** `IsAvailable=true`; registration alone can succeed when the Units
plugin is off, has no art, or fails to attach its HUD. The fallback remains in those cases.
The new Cheer button uses the registered auxiliary callback.

## Offline validation and remaining live check

Run `py -3 runtime/units/tools/build_editor_menu_art.py` after changing source portraits, then
`py -3 runtime/units/tools/render_editor_menu_mock.py`. Build
`runtime/units/ByzantineUnits.csproj` and run `runtime/units/install.ps1 -DryRun`; this does not
install or launch the game. The real HUD still needs an author-supervised visual and click
check: tab placement, stock-tab restoration, exactly one Hoplite/Border Rider tile, pending
Border Rider disabled, Varangian chooser, Cheer, tagged placements, and no stock unit takeover.
