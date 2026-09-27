# Private Hoplite dig route (staged, not wired)

The B4 shovel correction is a separate `body_pikeman_dig` atlas. It must not
replace the stock Pikeman file or the installed Hoplite `body_pikeman` atlas.
The existing B3 dig remains the fallback until this private atlas passes art
QA and a separate exact-Hoplite runtime change is reviewed.

## Slot contract

The measured Pikeman carrier uses GM 40, one-based image numbers, and native
slots 482–601 for both moat commands. For authored phase `p` in 1–15 and
camera-relative facing `f` in 0–7:

```
native slot = 474 + 8*p + f
private slot = native slot - 482 = 8*(p-1) + f
```

Thus the private file has exactly 120 normal slots, `0..119`, with no `x`
alternates. State 124 digs through phases 1→15; state 125 fills through the
same native slots in reverse order, 15→1. Native timing is delay 3, or four
updates per phase at the measured 40-update/s default. Let the game's native
slot request set both frame and timing. Do not add an independent clock or
reverse the private atlas a second time. The approaching unit in either state
can still paint ordinary walk slots 0–127, so state alone cannot select dig
art. These facts come from [`CARRIER_PIKEMAN.md`](../../art/hoplite/CARRIER_PIKEMAN.md),
which is a static carrier analysis, not an in-game trace.

## Fail-closed runtime integration plan

1. Keep `body_pikeman_dig` as an optional private `CarrierFile` beside the
   existing alert/rest files in `PreviewCatalog`; do not add it to
   `PreviewCatalog.Units[*].Files`, which maps global GM numbers.
2. Preflight `frames.tsv`, colour/mask page dimensions, and exact complete
   normal slots `0..119` before allocating Unity textures. Repeat the complete
   table check in `PreviewArtLoader.Load`, as alert/rest do. Reject missing,
   duplicate, alternate, or out-of-range entries. A missing/rejected atlas
   leaves the B3 main frame active.
3. Pass the loaded private `FileArt` to `SpriteSwap` only for Hoplite. In
   `SetBodySpriteHook`, let the stock renderer paint first, then use the
   existing binding/global-ID check to require an **exact tagged Hoplite**.
   Ordinary Pikemen and pooled renderers must never receive private art.
4. For GM 40 and native slot 482–601, select `digArt.Normal[nativeSlot-482]`.
   Use `SpriteSlotSelection.NativeSlot`, not a remapped `ArtSlot`, and do not
   change the alternate/walk, alert, rest, or editor-cursor paths. Apply the
   existing stock-sprite reference check before setting `renderer.sprite`, so
   another mod's changed frame is left alone. Apply the private frame's
   `Unlit/TeamColour` mask material and the same foot-chop value as the main
   Hoplite art.
5. On tag loss, global-ID reuse, missing frame, or art-loading failure, fall
   back to the current B3/main Hoplite frame (or stock when no Hoplite atlas
   is available). Never patch native GM 40 globally or persist a private dig
   sprite on a renderer later reused by an ordinary Pikeman.

There is no existing `PreviewingDig` state or live state trace. An extra
AI-state gate may be useful, but the carrier's approach frames and possible
boundary-frame lag make it unsafe to guess one now. Exact identity plus the
measured native slot range is the source-only route. Before enabling the
override, trace one tagged Hoplite digging and filling: log state, native
image/slot, facing, renderer binding, and whether the engine ever requests
482–601 outside those actions. Confirm fill reverses the art as expected and
that the shovel's carried soil/clods read correctly in both directions.

## Offline checks and staging

`check_hoplite_dig_atlas.py` checks the source action, all 120 phase/facing
slots, hand/shovel clearance, soil visibility, back-shield transforms, camera
pivot, 0.76 team mask, 0.90 sprite scale, packed page hashes, and pixel-exact
crop round trips. It also produces a native-size all-facing review sheet.
The pending private atlas lives under ignored `runtime/preview/out/`; no
installer or game files are changed by this route document.
