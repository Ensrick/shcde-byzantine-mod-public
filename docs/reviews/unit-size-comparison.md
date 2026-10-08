# Installed troop size comparison, 2026-10-07

Author requests a comparison image made from actual installed sprites, after
questioning whether the Icon Bearer's original size was preferable. Current
controller 0.1.4 remains at .95; the original 1.00 view is a comparison only.
No game was launched, desktop controlled or installed art/config changed.

`tools/unit_size_comparison.py` reads `resources.assets` with UnityPy, and the
currently installed ByzantineUnits/ByzantinePreview atlas manifests and frame
tables. It crops the actual packed rectangles, preserves normalized pivots and
pixels-per-unit, and composites the two Horse Archer/Border Rider layers at
their common world origin. It never normalizes each figure to a box. Native
trimmed sprite rectangles are restored before applying their original pivots.
Wide standards/lances reserve pivot-relative space instead of shrinking art.

All figures use phase 0 of the normal walk in facing 3. Knight/Cataphract lance
uses the same phase of the second native family, offset 720. The overview has
128 display pixels per world unit, the Icon focus 192. Actual texture PPU is
read per frame; it is normally 64. The known Fire Siphoner runtime geometry
factor .90 is retained. Icon scale is read from the controller's receipt and
its actual installed DLL hash must match before producing a comparison.

Outputs under ignored `runtime/preview/out/unit-size-comparison-20261007/`:

- `byzantine-vs-vanilla.png`: all eight Byzantine troop types, three Varangian
  loadouts, mace/lance Cataphracts, Byzantine Lord and native size references.
- `vanilla-roster.png`: the full Crusader/Arabian/Bedouin troop rosters plus
  specialist/support troop and Lord references (32 native entries total).
- `icon-bearer-size.png`: identical source pose at current .95 and original
  1.00 beside Swordsman, Varangian and Pikeman.
- `comparison.json`: source identities, dimensions, PPU, pivots, geometry
  scales, native resource hash and verified unchanged-input count.

This is a sprite comparison, not a screenshot. Neutral source atlas colour is
shown before the team's shader tint. It does not emulate camera zoom, terrain,
live renderer translation or extra particle effects. The common line marks
the sprite origin/pivot, which is not necessarily the lowest visible boot.
Motion phase and a bent knee can affect apparent head height. Geometry scale
is preserved; these pictures do not certify final live rendering. The assets
are the installed versions, which may differ from newer approved/unexported
3D source work. Wildlife, civilian job outfits, siege engines and alternate
native Lord skins are outside the requested troop comparison.

Reproduce with Python 3.12 when using the local vendored dependencies:

```powershell
& $Python312 tools/unit_size_comparison.py --game $GamePath `
  --unitypy-deps ../ranger-sprite-prototype/.deps `
  --out runtime/preview/out/unit-size-comparison-20261007
```

The actual run checks every selected installed page against its manifest hash,
verifies no empty/clipped pose, matches the Icon controller receipt, and compares
input hashes again after extraction. It creates only output/review files.
The companion report of missing Icon Bearer victory animation is OPEN I-11;
see `runtime/icon-bearer/VICTORY_TODO.md`. No size verdict is inferred from the
author's tentative comment or from the comparison being generated.
