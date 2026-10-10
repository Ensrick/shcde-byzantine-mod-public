# E-03: editor spear tab states

Asset bundle **2026.10.10.1** corrects the four existing60x70 tab PNGs. The
author's spear/shield, alpha silhouette,30x35 control size, callbacks and layout
remain. Hover and selected states now have continuous neutral beveled edges
matched visually to fresh crops of the actual installed native troop tabs.
No native pixels are copied into the distributable assets.

The author localized the selected red dot to the upper-right side of the shield,
over the spear tip. The old brightness-based recoloring mask missed softened tip
pixels and turned them pink-red. The new mask comes from the complete actual
composited spear layer, including antialias pixels. Separate saturated red residue
in nearly transparent perimeter pixels is also neutralized. The selected shield's
wood remains red, as on the native tabs; its spear remains gold.

## Evidence and boundaries

The baseline records actual installed Units0.1.60.3, Garrison0.5.5.3,
SE2.14.1, native managed/XAML inputs and all four old PNG hashes. The actual
installed `EditorPanel.SetTabSprites` binds normal/hover/active/disabled to
Sprite1/2/3/4 (method body SHA256
`1bf575affabc4bc547fbaa949e0c74520ea8b6853fdf33940c83992a59cded4f`).
The actual native `BTN_RADIO_Image` template selects those four images; it
contains no separate selection dot. Its last disabled trigger wins over hover,
press and check. The game's image loader premultiplies RGB by alpha.

`checks.py` reproduces the old missing neutral outline, red fringe and recolored
tip pixel, then checks the complete four corrected assets. It also validates all
16 native trigger combinations and executes the actual canonical `tab_art`
pipeline in an isolated output directory. These are offline image/contract
checks, not live Noesis execution or the author's visual acceptance.

An initial diagnosis of a shield center boss was disproved by the source: the
art has no boss. That draft was rejected without installation. A broken old
temporary UnityPy dependency was replaced only in the ignored task workspace
to extract fresh native reference crops. Neither dependency nor native crop is
part of this installation.

## Build and install

Run `build.py build --game <game> --source-ref <committed ref> --out <fresh path>`.
It exports exact committed inputs, pins source and output hashes, checks fresh
official SE currency, actual installed contract inputs, canonical rebuild and
whole-install/native ABI. Then run `build.py install --game <game> --stage <path>
--dry-run`, followed by the same command without `--dry-run`.

Promotion rechecks currency, source pins, exact old PNGs and protected DLL/native/
audio inputs. The existing shared installer provides the closed-game guard,
single-writer lock, exact four-file backup, full protected plugin/config inventory,
post-install ABI check and rollback receipt. DLLs are not rebuilt or replaced.
The other unit art, Garrison changes, dialogue, bow rotation and10% nonfatal
melee/projectile hurt policy remain byte-identical.

## Author acceptance (issue stays open)

On the next normal game start, open the editor troop tabs. Compare idle, hovered,
selected and selected-with-mouse-away borders to adjacent native tabs. Confirm
the upper-right spear tip stays gold with no red dot, select Byzantine troops,
and switch back to each stock tab. Record the author's result against the
installed asset bundle before closing E-03 / GitHub#6 / S-EDITOR-01.
