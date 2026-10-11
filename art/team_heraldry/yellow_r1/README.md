# Yellow-team artwork source review

Author, 2026-10-11: gold becomes white **on shield and standard artwork** for
yellow. Other displayed colors retain gold; existing white artwork is unchanged.
Equipment metal and armor trim are excluded. This applies first to Hoplite,
Sentinel, Vanguard and Icon Bearer; the other units adopt it at their next
authorized in-game art update.

**Stage: source review candidate. No paired sprite atlases or game installation
has been promoted.** Source approval, full export, production runtime integration
and author live acceptance are separate stages. The shared draw selector has
19 standalone checks; it is not yet called by the installed game plugins.

Review files live outside the checkout at
`C:/CodexArtReviews/yellow_team_heraldry_r1`:

- `all_units_comparison.png`: yellow normal-gold / yellow white-artwork / red
  gold / blue gold, all four units and both Vanguard shield shapes.
- `Hoplite_patterns.png`, `Sentinel_patterns.png`: all four gold designs,
  including compass edges with blue star facets retained.
- `Vanguard_kite_patterns.png`, `Vanguard_triangular_patterns.png`: all five
  gold designs on each shape. Metal bosses stay metal.
- `IconBearer_standard.png`: quarter/rear current eagle banner, with the
  armor, pole, finial and standard metal fittings retained in gold.
- `native_projection_proof.png`: native 1x and nearest-neighbor 4x source
  projections. These do not claim a finished sprite or live game screenshot.
- Per-unit `receipt.json`, `Vanguard/native_receipt.json`,
  `visual_checks.json`, `unchanged_checks.json`: pinned source/image hashes,
  exact silhouette/mask comparisons, material edits and exact restorations.

The 20 close comparisons have identical raw alpha and team masks. All 10 native
projections have identical masks; nine also have identical raw alpha. One
Icon Bearer facing has one thin-edge alpha pixel differing by11. Fixed-sample
rerendering did not remove it; the original failed comparison is retained under
`render_sampling_audit`. The paired export/proof reuses the exact normal matte
using `runtime/team-heraldry/pair_white_atlas.py`, preserving the white 3D RGB.
That helper rejects dense silhouette changes, large alpha deltas and excessive
edge differences; this is not a geometry waiver or a raw-alpha pass.

## Source scope

`materials.py` changes explicitly identified artwork sockets. It never guesses
artwork from a sprite's hue. Every edit is reversible and its original shader
digest is verified after restoration. Other material graphs and object/bone
transforms are checked before/after. Source scene files are read-only.

| Unit | Normal source | Yellow edit |
|---|---|---|
| Hoplite | R52 Sentinel-matched warm-gold candidates, on frozen R50 pattern geometry | Only `Hoplite_Pale_Cream_Gold` constant; original compass gold selector retained |
| Sentinel | Approved R63/R64 pattern registry on R65 source-depth idle assembly | Artwork socket only; compass gold key preserves blue facets |
| Vanguard | Approved R132/R134 kite paint and R138 native triangular libraries | Kite paint color before its leather grain multiply; triangular paint object's opaque color branch |
| Icon Bearer | Approved R89 native cloth, current spathion provider | Eagle gold tint, preserving photograph luminance/paper transparency; legacy `IB_Banner_Gold` art |

Hoplite's R52 normal warm-gold sources are themselves review candidates; the
current R50 game still has the earlier cream recipe. This package does not
describe that warm-gold candidate as already installed. Vanguard's subsequent
R139 gait correction and proposed R140/R141 deeper materials remain with their
owner; this rule can be reapplied after any newly approved material adapter.

The existing flower/crescent patterns, Sentinel diamond and Vanguard white
stripes are no-ops. Unknown equipment patterns are refused. The guard checks
include the actual unchanged Hoplite/Sentinel source materials; source dig,
grips, cloth, scale and equipment were not rewritten for this color change.

## Reproduce

From the repository root, with Blender 4.4 at the documented local path:

```powershell
./art/team_heraldry/yellow_r1/render_hoplite.ps1
```

Run headless Blender with `--python-exit-code 1 --python` for
`render_sentinel.py`, `render_vanguard.py`, `render_vanguard_native.py`,
`render_icon_bearer.py` and `verify_unchanged.py`. Run sequentially for GPU
renders. Then use the bundled Python to run `compose.py` and `compose_native.py`.
Inputs and outputs are explicit in those scripts. The isolated Vanguard gear
is turned toward the native renderer's key light; its materials stay unchanged.

## Promotion

Follow [ART_PROCESS.md](../../ART_PROCESS.md): "Render sprites once, after the
author has approved the 3D clips." These are material-only matched 3D renders.
An author verdict on this white-artwork appearance is pending before the full
four-unit sprite bake. The complete pairing and draw contract is documented in
[runtime/team-heraldry](../../../runtime/team-heraldry/README.md). Pair all current
action banks, including Icon Bearer private attacks/Cheer and Vanguard overlays,
against their latest committed installed provenance. Do not rebuild a stale
shared plugin or promote only a subset of the white companions.
