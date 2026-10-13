# Rawhide Stockpile visual review

This is a **mockup**, not an installed Stockpile UI change. The nine goods in the
existing row are Planks, Hops, Stone, Rawhide, Iron, Pitch, Wheat, Ale, and Flour.
They use a 51 px display-space pitch so they fit without moving the Market button.
The v1 source is `rawhide_icon_source_v1.png`, generated specifically for this
prototype from a native-goods style reference. The current source is
`rawhide_icon_source_v3.png`, edited with native stone and iron icon references.
The rendering script composites it with locally extracted, unmodified game art;
native art is deliberately not
included in this directory. Run:

```powershell
py -3 art/medium_armor/extract_gui_reference.py
py -3 runtime/livestock/rawhide/review/render_stockpile_preview.py `
  --native art/medium_armor/_native/gui_reference
```

`stockpile_rawhide_v1_game_scale.png` was the first review. At game size its edge
was too soft. The author rejected v2's three-pixel dark outer rim as too thick.
The v6 preview removed that rim but its offset-only shadow was too faint. V8
added a uniform edge; the author requested the native goods' translucent
gradient instead. The v10 preview removed the uniform edge. The author approved
its shape but asked for a less translucent gradient. The current v12 keeps
v10's blur and position: fine ambient shadow (1.4 source px) and a broader cast
shadow shifted six source px downward (4.2 px blur). Opacity increased from 30%
to 38% for the ambient layer and from 52% to 74% for the cast layer. At source
row 88 (below the hide), peak alpha is now 61, between native Stone's 50 and
Iron's 66 there. The top remains thin while the bottom fades out over a wider
area. The hide's interior texture is unchanged. `rawhide_icon_native_size_v12.png`
is the exact icon in the v12 mockup; the author's visual verdict is pending.

The installed 0.1.0 plugin only adds a temporary text count. An offline geometry
check found that count overlaps Flour's native count: Hide `(421,128)-(521,156)`
against Flour `(435,126)-(486,154)`. Version 0.1.1 moves it to
`(488,128)-(558,156)` without changing the nine-good layout. Run
`check_ui_clearance.py` against the installed `HUD_Buildings.xaml` to check this
specific geometry. The 0.1.1 text fix (retained by 0.1.2) and the nine-icon mockup are separate;
neither is evidence that an in-game icon or world Stockpile pile works.
