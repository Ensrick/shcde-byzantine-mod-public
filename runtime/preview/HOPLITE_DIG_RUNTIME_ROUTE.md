# Private Hoplite dig route (source-only; not installed)

The B4 shovel correction is a separate `body_pikeman_dig` atlas. It must not
replace the stock Pikeman file or the installed Hoplite `body_pikeman` atlas.
The existing B3 dig remains the fallback whenever the private atlas is absent
or fails validation. The private route compiles and passes offline checks, but
has not been installed or tested in the game.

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

## Implemented fail-closed route

1. `body_pikeman_dig` is an optional private `CarrierFile` beside the
   existing alert/rest files in `PreviewCatalog`. It is not in
   `PreviewCatalog.Units[*].Files`, which maps global GM numbers.
2. `PreviewArtLoader` checks `frames.tsv`, colour/mask page dimensions, and
   complete normal slots `0..119` before allocating Unity textures. It
   repeats the completeness check during loading. Missing, duplicate,
   alternate, or out-of-range entries reject the entire track, leaving B3.
3. `SpriteSwap` receives the private `FileArt` only when the exact-Hoplite
   route is available. Its hook lets the stock renderer paint first, then
   rechecks the binding's global ID and Hoplite tag. Ordinary Pikemen,
   editor-cursor ghosts, and pooled renderers do not receive private dig art.
4. For GM 40 and native slot 482–601, it selects
   `digArt.Normal[nativeSlot-482]`. The selector rejects `x` alternates and
   uses `SpriteSlotSelection.NativeSlot`, not a remapped `ArtSlot`. Walk,
   alert, rest, and the editor cursor remain separate. The existing
   stock-sprite reference check leaves another mod's changed frame alone.
   The private frame supplies the normal team-mask and foot-chop materials.
5. On tag loss, global-ID reuse, missing frame, or art-loading failure, the
   next paint falls back to B3/main Hoplite art (or stock when the main atlas
   is unavailable). Visual removal restores a renderer that held private dig
   art before it is reused. No native GM 40 file is patched globally.

No extra AI-state gate was added: the carrier's approach frames and possible
boundary-frame lag make that unsafe to guess without a live trace. Exact
identity plus the measured native slot range is the source-only route. In
the first QA pass, trace one tagged Hoplite digging and filling: log state, native
image/slot, facing, renderer binding, and whether the engine ever requests
482–601 outside those actions. Confirm fill reverses the art as expected and
that the shovel's carried soil/clods read correctly in both directions.

## Offline checks and staging

`check_hoplite_dig_atlas.py` checks the source action, all 120 phase/facing
slots, hand/shovel clearance, soil visibility, back-shield transforms, camera
pivot, selected team-mask strength, 0.90 sprite scale, packed page hashes, and pixel-exact
crop round trips. It also produces a native-size all-facing review sheet.
The private atlas lives under ignored `runtime/preview/out/` and an exact
copy was staged at `runtime/preview/out/units/Hoplite/body_pikeman_dig/` for
offline asset checks. `install.ps1` excludes it by default. A separate,
explicit author QA install would pass `-HopliteTracks Dig`; the script checks
its 120-frame manifest, mask presence, and scale/strength match to the main
Hoplite before copying. The original staged copy uses a 0.76 mask and is
incompatible with the current 1.0-mask main/alert art. Use the checked
`runtime/preview/out/hoplite_darker_colour_dig_candidate/units/Hoplite/body_pikeman_dig/`
for a selective dig-only QA install; its matching colour recipe is documented
in `HOPLITE_DIG_ART.md`. No dig install or game launch was run here.
