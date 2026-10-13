# Rawhide Stockpile visual review

This is a **mockup**, not an installed Stockpile UI change. The nine goods in the
existing row are Planks, Hops, Stone, Rawhide, Iron, Pitch, Wheat, Ale, and Flour.
They use a 51 px display-space pitch so they fit without moving the Market button.
The source is `rawhide_icon_source_v1.png`, generated specifically for this
prototype from a native-goods style reference. The rendering script composites
it with locally extracted, unmodified game art; native art is deliberately not
included in this directory. Run:

```powershell
py -3 art/medium_armor/extract_gui_reference.py
py -3 runtime/livestock/rawhide/review/render_stockpile_preview.py `
  --native art/medium_armor/_native/gui_reference
```

`stockpile_rawhide_v1_game_scale.png` was the first review. At game size its edge
was too soft. `v2` adds a three-pixel dark brown outer rim at native source size,
which becomes about 1.5 px at display size. It leaves the hide's interior texture
intact. `rawhide_icon_native_size_v2.png` is the exact icon used by the v2 mockup.

The installed 0.1.0 plugin only adds a temporary text count. An offline geometry
check found that count overlaps Flour's native count: Hide `(421,128)-(521,156)`
against Flour `(435,126)-(486,154)`. Version 0.1.1 moves it to
`(488,128)-(558,156)` without changing the nine-good layout. Run
`check_ui_clearance.py` against the installed `HUD_Buildings.xaml` to check this
specific geometry. The 0.1.1 text fix (retained by 0.1.2) and the nine-icon mockup are separate;
neither is evidence that an in-game icon or world Stockpile pile works.
