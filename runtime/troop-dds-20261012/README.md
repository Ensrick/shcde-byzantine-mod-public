# Native compressed Byzantine troop artwork

PERF-01 / [GitHub #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60).
Stage: PROPOSED; author in-game acceptance remains pending.

Author scope (October 12): convert deployed troop color atlases to BC7 DDS and
masks to compatible native block formats; wire every affected loader,
preserve sprites and team colors, and measure memory/loading improvements.
This applies to the eight deployed Byzantine units and their private action
and heraldry providers, plus the existing active custom Lord atlas used by the
shared Preview loader. Separate Hospitaller, naval, landscape and UI artwork is
protected, outside this conversion.

## Preservation contract

- Start from a stable capture of the actual installed providers and full
  dependency stack. Carry demand loading and Windows BCrypt verification
  forward; do not rebuild stale shared provider source.
- BC7_UNORM color, one mip, straight alpha, bottom-up Unity storage. Masks
  retain their team-red, cutaway-green and alpha semantics; choose BC3 where
  fractional alpha is required, BC1 only for a proven compatible page. A mask
  may use BC7 only when BC3 fails and BC7 passes the same frame fidelity gates;
  both controls and the reason must be bound to its conversion record.
- Round GPU storage dimensions up to multiples of four using transparent
  right/top padding in Unity bottom-left coordinates. Never resize, resample,
  repack or move source pixels. Record logical and physical dimensions.
- Preserve every original frame table, name, rectangle, pivot, PPU, facing,
  action, pattern, beard, alias and rendered-team selector. Paired normal/white
  pages have identical storage layout. Retain existing material, cutoff, native
  hook, renderer-color and lifecycle behavior.
- Atomically migrate manifest filenames/hashes/header validation and both
  heraldry source-hash registries, companion/standing page paths and loaders.
  Verify actual DDS bytes and dimensions. No silent PNG fallback, omitted
  integrity checks, or mixed-format partial installation.
- Freeze original PNG provenance and map each source to encoder/settings and
  exact DDS hash. Keep originals in the baseline and installation rollback,
  outside runtime plugin/art paths after a successful promotion.

## Evidence and acceptance

| Requirement | Offline evidence required | Remaining live evidence |
|---|---|---|
| Every affected provider uses compressed DDS | Exact installed IL migration scope, production fixtures and complete file/registry mapping | Author exercises units/actions |
| Sprite geometry unchanged | All frame/table/rect/pivot/PPU/alias checks and asymmetric padded orientation fixtures | Current visible sprites |
| Team colors and paired artwork preserved | Decoded compression-quality checks, all palette composites, actual selector/material bindings and white pairing | Author sees all displayed teams |
| Safe demand/lifetime behavior | First use, reuse, corruption refusal, missing pair, release and resource-failure tests; unrelated IL/stack unchanged | First-use behavior and scene changes |
| Memory improves | Exact compressed payload math and separately measured worker private/working-set peaks | Actual Unity/GPU/process memory |
| Loading improves | Controlled PNG decode versus compressed parse/upload preparation, disk volume and verification timing | Comparable full startup and first use |
| Reviewable installation | Committed export, source bindings, independent review, current dependencies, native ABI, guarded lock/backup/rollback receipts | Author verdict; issue stays open |

Standalone image tools and pure managed parsing/hash fixtures may run offline.
The game, Unity engine entrypoints and desktop are not launched or controlled;
background tasks are left untouched. Offline loading and memory results must
name their boundaries and cannot establish full game startup or driver memory.
