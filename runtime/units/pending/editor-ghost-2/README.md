# #2 editor placement preview, staged for the Units and Preview folds

State: **PROPOSED** (built offline; not installed; S1 acceptance and the author's in-game verdict pending).

**2026-10-16:** the Units half is folded into the re-baselined `runtime/units` (src/EditorPixie.cs, UnitSprites.IsEditorCursor; Units 0.1.73). Only the Preview half (`overlay_preview.py`) waits here, for the Preview re-baseline (PLAN.md phase D); remove this folder with that fold.
GitHub #2 / S-EDITOR-02: "Editor placement preview shows the donor's walk frame".

## Cause (log evidence)

S1 `_work/selftest/run-20261015-193200`, `-212710` and `-222957` (windowless): for all 10 Byzantine kinds the
editor hover reaches the engine (`EngineInterface.PlaceMapperItem`, constructingOnly) but `GameMap.processTestMap`
gets no cursor record (case 5). The preview is an unparented pooled `simpleSprite` painted with the donor's body
sheet at image 1 (Vanguard file 212 `body_skirmisher-0`, identical to the stock Skirmisher control). In the
decompiled game that sprite is a pixie: records 8/9 -> `GameMap.addUpdatePixie`, which takes it from ObjectPool
pool 0 without a row container (so its parent stays `ContainerUsedObjs[0]`, "GeneralPool") and paints it through
`SpriteMapping.SetBodySprite`. Every other pool-0 sprite the game paints is in a row container or is reparented to
its unit or fly before the paint; the two cursors are unparented.

Units (`UnitSprites.IsEditorCursor`) and Preview (`SpriteSwap.IsEditorCursor`) draw the armed variant's idle ghost
frame only on the two `mouseCursorGO` renderers, which this path never uses. Same code in the installed DLLs
(Units 178aedb3, Preview 4f4908f8; ilspycmd decompiles).

## Fix

`src/EditorPixie.cs`: `EditorPixie.Is(renderer)` is true when the renderer's parent is the general pool's
used-objects container (read once per frame by reflection; a missing member answers false, keeping today's
cursor-only behaviour). `IsEditorCursor` answers true for it too, so the existing ghost path (armed variant, file
equal to its carrier, `EditorGhostFrame.IdleSlot`, the stock-sprite conflict guard, `ReleaseGhost` on disarm)
draws the custom idle frame on the preview. Border Rider Actions binds Preview's `IsEditorCursor` through
`PreviewBridge`, so it sees the same answer. `ObjectPool.instance` and `ContainerUsedObjs` are guarded by
`tools/selftest/BindingCheck` (163 PASS).

## Files

| File | What |
|---|---|
| `src/EditorPixie.cs` | Goes to `runtime/units/src/` (namespace ByzantineUnits) and, through `overlay_preview.py`, to `runtime/preview/src/` (namespace ByzantinePreview). |
| `overlay.py` | Units: copies EditorPixie.cs and adds `\|\| EditorPixie.Is(renderer)` to `UnitSprites.IsEditorCursor`. Idempotent; fails loudly on a missing anchor. |
| `overlay_preview.py` | Preview: copies EditorPixie.cs and puts `if (EditorPixie.Is(renderer)) return true;` first in `SpriteSwap.IsEditorCursor`. Idempotent. |
| `build_check.py` | Reproduces the 940052eb Units base (must hash da5e9f37), applies overlay.py twice (the second run must say "present") and builds. |

## Checks run (2026-10-15)

- Units: base reproduces da5e9f37; candidate builds with 0 warnings, 0 errors (DLL bc466b45... on the 0.1.66 base).
- Preview: HEAD `runtime/preview` does not build against SE 2.14.1 (8 errors: `GameUnit.N00000569`/`N0000019A`
  and two ushort->byte, the re-baseline's step 16 port). With the overlay the error list is identical: the new
  file and the edit add no error. It builds for real only on the re-baselined Preview tree.
- Acceptance: S1's `S1 editor placement preview (#2)` check must PASS for every Byzantine kind with both stock
  controls still PASS, then the author's in-game look. Only then is #2 fixed.

## Fold

After the A1 go and the re-baseline: `py -3 overlay.py runtime/units` and `py -3 overlay_preview.py runtime/preview`,
bump each version (three places each must agree), add the changelog entries, then remove this folder in the same
commit. Units and Preview install together (DeferredArt is shared; PLAN.md risk 5). After the install: S1, then the
author's look at a Byzantine unit's placement preview in the editor.
