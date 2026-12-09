# xCara / Nano Banana resource-art research (2026-12-09)

**Status: research only.** No Rawhide art, runtime, APIShared dependency, game
installation, or preview was changed by this investigation. The r16 offline
Stockpile preview was rejected and remains reproducible in `quantity_progression/r16`.

## What is established

- xCara is GitHub user [CrynCara](https://github.com/CrynCara/CrusaderDE).
  In the author's 2026-12-08 conversation, xCara described directing Claude,
  having Claude specify the building/sprite to Nano Banana, receiving an API
  cost estimate for approval, then generating and checking the result in-game.
  This is a reported workflow, not a published generator script or evidence that
  a specific Nano Banana model setting, prompt, or atlas format works for us.
- xCara's [APIShared PR #205](https://github.com/SHCDE-APIShared/APIShared/pull/205)
  provides custom Stockpile sector storage. Their merged
  [PR #209](https://github.com/SHCDE-APIShared/APIShared/pull/209) adds
  quantity-driven `VanillaFill(good)` visuals to those sectors. At source commit
  `15baa70` on `develop`, a claimed 2x2 sector can show one of the **existing
  vanilla goods piles** at a height chosen from its custom quantity. This is
  useful for storage state and a placeholder visual; it is not a custom sprite
  loader.
- [APIShared's Native Storage documentation](https://github.com/SHCDE-APIShared/APIShared/blob/develop/docs/NATIVE_STORAGE.md)
  explicitly lists custom art, HUD, AI, cargo and multiplayer as unsupported for
  this Stockpile service. `VanillaFill` is in `develop`; the latest public
  release observed on 2026-12-09 was 0.84.0. Do not install or rely on this API
  until dependency compatibility and release checks are repeated.
- [APIShared's Paint documentation](https://github.com/SHCDE-APIShared/APIShared/blob/develop/docs/PAINT.md)
  describes tile paint passes and replacement registration. It may be a way to
  add scoped custom art later, but no tested Rawhide sector-to-sprite path has
  been established. A global replacement of a vanilla goods frame would alter
  the real good that uses that frame and is therefore unsuitable.
- The public [CrynCara repository](https://github.com/CrynCara/CrusaderDE)
  did not contain the custom-resource visual implementation when checked on
  2026-12-09. The public Lord Graphics converter is a different feature and
  should not be presented as the resource art pipeline.

## Implications for Rawhide

The current Rawhide 0.1.2 plugin reuses native good 5 (cowhide) and shows an
inventory count in the Stockpile panel. It does **not** use APIShared's new
custom Stockpile sectors. Porting Rawhide to that backend would be a separate
design and compatibility decision, not merely attaching an image to this PR.

The failed r16 trial placed independently shaded hide/canvas composites on the
four native tiles. Its numbers checked geometry and quantity variation, but
the author's actual visual verdict was negative. Preserve these observations
for any next candidate:

1. One unstacked hide should lie directly on the native floor; it does not need
   a detached cast shadow beneath it.
2. At native scale, each hide must read as a distinct animal hide, with game-like
   material contrast, lighting and clean edges, without camouflage or blur.
3. Center each hide within its **own** Stockpile quarter. The native 64-pixel
   sprites have horizontal centers at `back=64`, `left=32`, `right=96`,
   `front=64` on the 128-pixel composite. The r16 script places them at
   `64, 41, 87, 64`: its left hide is 9 pixels right of center and its right
   hide is 9 pixels left of center. The deliberate inward shift tightened the
   group but visibly displaced those two piles. Keep the native tile centers
   as anchors; inspect the **visible** hide silhouette as well as the image
   rectangle, since an asymmetric hide may have a different visual center.
4. Four neighboring native tiles must form one coherent 2x2 pile with aligned
   edges and depth. The current design target is four positions of up to 12
   hides each, 48 total, with one layer per four hides.
5. Judge in the actual game renderer and next to native resources before
   approving a new art direction; a synthetic board alone is insufficient.

## Next technical proof

When xCara publishes the resource implementation, inspect its exact asset
format, import/paint hook, quantity-to-sprite mapping, atlas/pivot rules,
prompt/reference process and installation dependencies. Reproduce one public
example from source before adapting it to Rawhide. If the code is still not
available, test an isolated **source-only** APIShared Paint/sector feasibility
prototype first; treat it as unproven until exact per-sector identity and
coexistence with native Stockpile art are demonstrated. Keep any new art
candidate separate from r16, and require author review before integration.

This research does not establish that Nano Banana alone solved the integration.
The reported pipeline combines a human art brief, Claude's technical
specification, image generation and in-game QA. The exact tile/atlas import
stage remains unknown.
