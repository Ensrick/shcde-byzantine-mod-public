# Bounded DDS compression comparisons

This tool consumes the immutable capture and the exact final, passing conversion
mapping. It changes no source atlas, converter, candidate, plugin or installation.
Outputs belong in a new private directory. No Unity, native shader, game or desktop
is executed. Contact sheets are representative compression review, not live
appearance or complete animation acceptance.

`contracts.json` records captured DLL constants and the actual carrier slot-block
constructor operands, plus documentary route sources. The script selects exact
rows from the captured frame TSVs. It never calls slots 0–7 "standing" merely
because they exist. Known private alert, run, attack and ladder banks are selected
explicitly; absent run/climb routes remain documented omissions. Facing labels are
numeric indices, without guessed compass directions.

The captured Icon `AttackArt.Frame` arithmetic prefix is evaluated as data to
verify cut slots 512–1023 and active thrust slots 0–447. Captured phase constants
are checked too. Sentinel standing/pattern samples use the current compiled dense
relaxed idle at 49664, 64 phases and pattern stride 8192, rather than older source
constants or fallback idles. The arrow sample uses the captured dense level release
bank. These controls reject swapped Icon labels and stale Sentinel ranges. The
captured metadata can be reproduced without loading game/plugin assemblies:

```powershell
./runtime/troop-dds-20261012/preview/capture_contract.ps1 `
  -Baseline _work/bc7-dds-20261012/baseline `
  -Cecil <existing-offline-Mono.Cecil.dll> `
  -Out <new-private-captured-action-metadata.json>
```

Core standing includes eight facings. Other supported actions use facings 0, 3 and
6 at a declared middle phase. Every installed Hoplite shield/beard bank, Vanguard
shield bank, Sentinel pattern, Varangian loadout, Cataphract gold/coat bank and
Border Rider coat has a standing representative. All 111 heraldry standing pages
have corresponding normal and white crops from one exact facing row and a common
mask. The paired source identity comes from `pairs.tsv` and `standing-pages.tsv`.
Recruitment/UI PNGs and excluded providers are not selected.

DDS is decoded in software, vertically flipped, then cropped to logical dimensions
by removing the physical top/right padding in canonical image coordinates. Frame
TSV bottom-left `y` becomes `logicalHeight - y - height`. Full frame rectangles,
including their transparent edges, stay intact. Color and mask hashes, table
hashes, rectangles, pivots, slots, alternates, facings and source/output identities
are recorded in `report.json`. Candidate frame tables must remain byte-identical.

Plain RGBA crops appear at 1x over light/dark mattes and at 2x with nearest-neighbor
sampling. No preview is downscaled. Sheets are paginated within 4096×4096 pixels;
a frame too large for this bound fails instead of silently shrinking. Each unit
also has labelled eight-palette CPU diagnostic rows for a core frame and, where
present, a white companion. The proxy multiplies RGB by
`(1-maskR/255)+(maskR/255)*teamRGB` and preserves color alpha. This is the same
explicit diagnostic formula used for compression comparisons, not a claim about
native TeamColour shading, cutaway, lighting, gamma, sorting or material behavior.

Use existing offline Python dependencies; no package installation is required:

```powershell
py -3 runtime/troop-dds-20261012/preview/checks.py `
  --deps _work/editor-spear-20261010/deps `
  --out _work/bc7-dds-20261012/preview/checks-1.json

py -3 runtime/troop-dds-20261012/preview/contact_sheets.py `
  --baseline _work/bc7-dds-20261012/baseline `
  --out _work/bc7-dds-20261012/preview/selection-1 --plan-only

py -3 runtime/troop-dds-20261012/preview/contact_sheets.py `
  --deps _work/editor-spear-20261010/deps `
  --baseline _work/bc7-dds-20261012/baseline `
  --mapping <final-conversion-root>/mapping.json `
  --candidate <final-conversion-root>/art `
  --out _work/bc7-dds-20261012/preview/final-1
```

The rendering command rejects incomplete mappings, failed fidelity reports,
changed selected PNG/DDS/registry bytes, wrong roles/formats/payloads, changed frame
tables and output paths inside the immutable source/candidate. Decode allocation
is limited to one original/decoded page pair at a time plus selected frame crops
for the current unit; full atlas pages are never saved as previews. Output sheets
and `INDEX.md` are conveniences; `report.json` binds the exact mapping, tool,
decoder versions, selected inputs and rendered output SHA256 values.
