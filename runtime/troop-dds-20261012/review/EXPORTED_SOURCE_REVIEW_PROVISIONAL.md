# Independent exported-source and preview review

Reviewer: Sol (ChatGPT Codex), independent read-only review subagent,
2026-10-12. Root claim: `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`.

State: **PROVISIONAL; not promotion approval.** This review supplements
`LOADER_REVIEW.md` and `INTEGRATION_REVIEW_PROVISIONAL.md`. It resolves specific
source findings and reviews bounded preview tooling. The real final conversion
mapping, supplemental mask-channel gate, shipping transform, committed release
export and exact installation plan remain separate review gates. No build,
native/game entrypoint, desktop, dependency or production installation operation
was performed by this reviewer.

## Exact inputs checked

The committed conversion source export is
`_work/bc7-dds-20261012/source-ce5af5dcdd`, at commit
`ce5af5dcddc16f6a08e445dc7db5e38fce18fa2f`. All **52** source bindings in
`source-export-conversion.json` matched the actual exported files during this
review. The receipt SHA-256 is
`22b9284557b3e263d120cf92326526038d36416805b27d05e15ab5d7f9877104`.
Its archive SHA-256 is
`f272077b5da154be9a83e4abef604b1fdec4d154ace59a3c7425336f0daa0ace`.
This export does not include the final release transaction or the later preview
and supplemental mask-channel sources. Normalized exported line endings explain
some differences from earlier working-tree source receipts; final shipping tests
must bind their own exact exported source bytes.

The frozen baseline remains
`43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064`.
No baseline replacement was accepted.

The check-13 transform receipt SHA-256 is
`65cadec45130019aec1f498170067b3a4b34f1af06ce88db2e7c3600d95c765f`.
All five candidate DLLs, five scopes and five generated recipes match that
receipt. All five repeat scopes record the same candidate hashes. It explicitly
states `mode=check`, `deployable=false`, with the nondeployable asset contract
`fc38a831f2e6306fffe24e731142567fcc2d5442b76abd8383ef46bfb55b663b`.

| Provider | Check-13 candidate SHA-256 |
| --- | --- |
| Preview | `ac25fc47cf48daba7b98bc41d9d2553ff566ac8d504e5b3ff1d1ea234968d9ba` |
| Units | `6179afd86c70f9a688fcee5d18bf53ec2d314a51060e1e9c7216fdfcbcb5d887` |
| Border Rider Actions | `2e77eb5fa916a232ba2cf728bc55b735ca1d2c958b84269119430f88d092c47c` |
| Icon Bearer Controller | `2a01af0292e608824dde13cbff6c134b3bbf465b0d99abd192123dac0fdefdc5` |
| Team Heraldry | `3141927608af200133771d4e5d733ef4842cf5b22c70d7feeba932bea5e22bfc` |

The final shipping candidate hashes must be checked again after the real mapping
is supplied. Existing check candidates do not authorize deployment.

## Source findings resolved

1. The transaction setup-lock gap is corrected in the current source. All work
   after successful lock acquisition now enters protected `try/finally`, with
   `attempt=None` before acquisition. The inspected regression injects failure
   in creation of the per-attempt path and asserts that the owned lock token is
   released. Final exported source and its regression receipt remain pending.
2. The pre-existing Border material ownership gap has an exact bounded IL fix.
   `MaterialOwnership` requires the captured constructor/hideFlags/local-store
   sequence and registration operands, rejects control-flow/EH targets into the
   moved instructions, and registers the constructed material before setters.
   Check-13 records this allowed change and its negative controls reject loss of
   registration. The adjacent cache expression is separately replaced with
   `PayloadBytes(colour)+PayloadBytes(mask)`; the original trim/LRU/in-use body
   remains preserved. The defect predates DDS and is not attributed to it.
3. Metadata diagnostics now use `dds_bytes` and `upload_attempts` through exact
   allowed string edits. Existing public historical counters remain separate.
   Compressed upload totals are cumulative, and Border cache accounting estimates
   owned payload. Neither measures current driver allocation or process memory.

Actual-entrypoint evidence is
`_work/bc7-dds-20261012/fixtures/entry-run-3/receipt.json`, SHA-256
`3b8ff2872fdf1a805604c134f2ff81fcd50fcc078d305d2c57b950103eb10730`.
All 11 referenced report hashes and all five working fixture source input hashes
match. The five candidate runs report **160 checks** and zero final owned managed
stub resources: Preview 59, Units 57, Border 13, Icon 13, Heraldry 18. Captured Border
material-order RED reports one remaining owned stub material, establishing the
old defect; the corrected candidate is green. Icon's one and Heraldry's three
duplicate destruction requests are not ownership leaks.

These fixtures execute actual transformed IL loader/parser/getter/cleanup bodies
with explicit managed substitutes for Unity art, SE upload and Heraldry type
references. Their corpus has synthetic DDS payloads and metadata, and native
hooks are never called. Host framework resolution is not captured Mono corelib.
They do not prove real Pfim/Unity pixels, GPU upload/lifetime, installed wiring,
full-corpus success, Mono compatibility, startup or gameplay. Shipping tests from
the exact final committed export remain necessary.

## Preview source and frame identities

Reviewed current preview source hashes are:

| Input | SHA-256 |
| --- | --- |
| `preview/contact_sheets.py` | `fe3932001a6ad0b536a28478f69f501fe05df51dbdd313570248c93c05b56074` |
| `preview/checks.py` | `73cf2eb35dab9cf230af897a90be33d08fa1222a4779bf4a4bd24a547d335f66` |
| `preview/contracts.json` | `43fe284a0ed1e724254d1830c5041448dea4c77961346276bc0b538bac72b465` |
| Captured action metadata | `82a5c14852fe76bb5d36d861e10bce019176a4a5a3412130086e129e8d9f037a` |
| `preview/checks-4.json` | `044e465bffc0ee81a9a956e251e0b9fe2da9994e394b6de692ac5cc3efd3f2c5` |
| `preview/selection-5/selection.json` | `d816de2091ae428c7aa0acefd90451936af549068ac7a4e60719aedc6855f759` |

An earlier preview identity defect is corrected. Captured Icon `AttackArt.Frame`
maps `thrust=true` to bank 0 and `thrust=false` to bank 512. `CutPhases=64` and
`ThrustPhases=56` therefore require cut 512..1023 and active thrust 0..447. The
current preview and selection use these exact ranges. The checks now evaluate
only the captured pure arithmetic selector prefix and reject reversed ranges or
changed branch targets. They also reject the legacy Sentinel idle range and
pattern stride instead of accepting the current dense bank under old labels.

Selection-5 contains **478 representative exact frame rows** across all nine
troops, including the active custom Lord. Core standing uses all eight numeric
facings; other documented actions use 0, 3, 6 at a declared middle phase. All
installed shield/beard, Sentinel pattern, Vanguard shield, Varangian loadout,
Cataphract coat/gold and Border coat banks have representatives. Hoplite,
Sentinel and Vanguard ladder routes are present. Missing distinct run/climb
routes are explicitly documented rather than invented.

| Unit | Selected frame rows |
| --- | ---: |
| Border Rider | 33 |
| Cataphract | 39 |
| Fire Siphoner | 21 |
| Hoplite | 83 |
| Icon Bearer | 23 |
| Lord | 19 |
| Sentinel | 59 |
| Vanguard | 183 |
| Varangian | 18 |

Every one of the 111 Heraldry standing pages has a normal and white comparison,
using the same mask and an exact captured standing-facing row: 222 selected
companion rows. The complete registry census checks 111 pairs, 111 pages, 888
facings. This selection is not complete animation coverage.

The renderer requires a complete passing 983-source final mapping, exact frozen
baseline, source/DDS/selected registry hashes, unchanged selected frame tables,
roles, formats, logical/physical dimensions and exact payload lengths. It records
slots, alternates, table hashes, rectangles, pivots, PPU and input/output hashes.
It decodes software DDS, vertically flips, removes physical top/right padding,
and converts bottom-left TSV coordinates to top-down crop coordinates. Full
rectangles retain transparent edges. Plain comparisons have light/dark mattes at
1x plus nearest-neighbor 2x; paginated sheets are bounded to 4096x4096 and never
silently downscale.

Checks-4 reports **40 passing synthetic controls**, including asymmetric BC3
orientation/padding, exact frame cropping, malformed/partial input refusal,
path limits, tall frame full-scale display, alpha composition, nearest-neighbor
scale and output hash/bounds. These controls do not use the final encoded corpus.
The eight-palette rows explicitly label the CPU formula and do not claim actual
TeamColour shader execution, gamma, cutaway, lighting, sorting or appearance
acceptance. Border layer crops likewise remain layer comparisons rather than a
native composite-render claim. Final actual DDS contact sheets and their exact
committed source bindings are pending.

## Unresolved coverage and final gates

The frozen primary quality source computes visible-weighted mask R/G/B/A
metrics, but enforces weighted thresholds on R/G only. B/A are currently reported
without equivalent pass criteria. This was raised as a concrete coverage gap;
the owner is adding a separate source-bound supplemental gate, without weakening
thresholds or altering this already-running encoding batch. Final review must
require weighted B/A limits and raw mask-alpha limits bound to the exact final
map, primary reports, unchanged quality source and all 296,442 + 888 identities.
No unexamined supplemental gate is accepted by this report.

Exported codec controls report real asymmetric orientation/padding, local byte
repeat, exact-identity alias repair and failed-BC3/passing-BC7 controls. Exported
metadata controls report 983 sources, 168 mutable paths, 221 frame banks and 296,442
original frame bounds, with synthetic DDS identities. These are useful controls,
but cannot replace the full encoded-corpus quality/companion reports, native
shader acceptance, strict real asset contract or exact release bundle review.

The final release still needs exact committed source/tool receipts, complete
source-to-DDS/metadata bindings, actual-corpus fixtures, strict scope/ABI checks,
transaction/recovery evidence, protected inventory and official dependency gates.
Per-page preparation timings and theoretical compressed payload reductions do
not establish faster usable-menu time or lower actual process/GPU memory. Whole
metadata read/hash work must be included, because existing startup integrity
audits remain. Live visuals, native behavior and measured startup/memory remain
the author's controlled acceptance gates.
