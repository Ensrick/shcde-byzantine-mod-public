# Pinned release input contract

`build_plan.py --repo <absolute-repo> --inputs <absolute-json> --out <absolute-fresh-stage>`
prepares files outside the game. Execute the builder from the source commit being
exported. `--hardlink-dds` is optional and requires the constraints in README.md.
It grants no installation or live acceptance.

The JSON schema is `troop_dds_release_inputs/1`. Every binding object has
`path` (absolute regular file, with no symlink/reparse ancestry) and `sha256`
(exact lowercase SHA-256). Paths are explicit inputs, not discovery rules.

| Field | Meaning |
| --- | --- |
| `sourceCommit` | Exact 40-character Git commit containing all required child/release and shared-tool source |
| `baseline` | Absolute canonical completed capture root |
| `baselineIndexSHA256` | Exact immutable capture index hash |
| `installationStackBaseline` | Optional absolute completed current stack-only capture root; requires the matching hash field |
| `installationStackBaselineIndexSHA256` | Optional exact current index hash; requires the matching root field |
| `conversionRoot` | Absolute final conversion root containing mapping.json, art and raw quality reports |
| `transformRoot` | Absolute deployable transform root containing receipt.json and each provider's candidate/scope/recipe |
| `conversion` | Binding to conversionRoot/mapping.json |
| `transform` | Binding to transformRoot/receipt.json |
| `adapter` | Actual source-adapter receipt binding |
| `entrypoints` | Combined actual five-provider receipt binding |
| `corpus` | Combined complete metadata corpus receipt binding |
| `measurement` | Exact offline texture measurement result binding |
| `maskChannels` | Passing supplemental visible A/B and raw mask alpha receipt binding |
| `conversionReports` | Five filename-to-binding entries listed below |
| `immutableConversionArtifactRoot` | Optional explicit root declaration, required for read-only NTFS DDS hardlink preparation |

The conversionReports keys are exactly `frame-quality.jsonl`,
`frame-quality-summary.json`, `paired-alpha-quality.jsonl`,
`standing-frame-quality.jsonl`, and `companion-quality-summary.json`. Their
paths belong to conversionRoot. The summary objects must equal those in the
mapping. Raw records must cover complete captured identities with no duplicate,
missing or failed result. Converter output and all PNG source inputs are retained.

The supplemental mask-channel receipt uses `troop_dds_mask_channels/1`.
Its seven bindings (`map`, `rawFrames`, `rawStanding`, `baselineIndex`,
`frozenQualitySource`, `supplementalSource`, `committedCensus`) must match
packaged report/source and immutable capture bytes exactly. Thresholds equal
the original committed strict limits. Coverage binds all original identities,
table hashes and original/candidate mask page bytes. Its failureEvidence is a
hash-bound empty log. The builder copies that log beside the receipt. Recorded
offline metrics are consumed without shader execution or image changes.

## Actual subordinate schemas

| Receipt | Required schema |
| --- | --- |
| Conversion | `troop_dds_conversion/1` |
| Transform | `troop_dds_transform_release/1` |
| Provider scope | `troop_dds_transform_scope/1` |
| Loader adapter | `troop_dds_loader_checks/1` |
| Combined entrypoints | `troop_dds_actual_entrypoint_checks/1` |
| Detailed entrypoints | `troop_dds_actual_entrypoint_clr_fixture/1` |
| Combined corpus | `troop_dds_metadata_corpus_checks/1` |
| Detailed corpus | `troop_dds_metadata_corpus_run/1` |
| Offline texture measurement | `troop_dds_offline_measurement/1` |
| Mask codec exception controls | `troop_dds_mask_codec_control/1` |
| Supplemental mask channels | `troop_dds_mask_channels/1` |
| Portable codec provenance | `troop_dds_codec_provenance/1` |
| Actual selected mask proof | `troop_dds_mask_block_selection_proof/1` |
| Actual owned mask repair proof | `troop_dds_owned_block_repair_proof/1` |
| Lossless proof DDS archive | `troop_dds_lossless_dds_archive/1` |

The transformer binding must be mode `build`, deployable, and bound to the exact
baseline and conversion mapping. Each provider row binds game-relative target,
beforeSHA256, afterSHA256, helperSHA256, recipeSHA256 and scopeSHA256. Candidate
files are `<transformRoot>/<provider>/candidate/<provider>.dll`; scope files are
`<transformRoot>/<provider>/scope.json`; recipes are
`<transformRoot>/<provider>.recipe.json`. Their token/layout/API/resource/reference,
native-hook/static-initializer and exact injected/reused-source preservation
claims must be true, with exact versions and source pins.

Both fixture receipts bind the complete exported fixtures source inventory and
require `source_and_module_identities_stable:true` from initial/final source and
per-run original/candidate module identity checks.
Build products must be outside that source root. Each run has game-relative
`target`, receipt-relative `report`, `report_sha256`, exact `input_sha256` and
`passed`. The builder copies every declared detailed report. Primary entrypoints
contain exactly captured-original RED and shipping-candidate GREEN for each of
the five changed providers, plus the captured Border material-order RED.
GREEN requires all checks pass and zero live owned resources. Duplicate Destroy
request counts remain disclosed; they do not gate promotion as native double
destruction.

Corpus runs contain exactly Preview and Units original/candidate samples 0–3.
Sample 0 declares `uncontrolled`; samples 1–3 declare `warm-requested`. Coverage
is 123 ordered Preview banks and 34 ordered Units banks. Original/candidate and
repeated bank metadata signatures agree. Detailed reports bind the identical
trace totals, elapsed_us and memory fields shown in the combined receipt.
`file_hash_visits` retain each actual path/method, nonnegative file-read/hash
accounting, BCrypt identity and computed digest. Every real hash accounts for
the full bound file size multiplied by its visit count. Detailed trace API
equivalence controls and combined independent full-file digest checks must
pass. `asset_inputs.original` and
`.candidate` bind exactly the union of visited real paths to SHA-256 and byte
size, matching captured or mapped bytes; the factory's unattributed self-test
buffers are named separately. All art allocations and decodes remain zero.
These reports explicitly retain fixture platform and timing limits.

Measurement binds baseline/map SHA, exact number of pages and source/encoded/
compressed-payload byte totals. Its three measurement source hashes must match
the committed export. The runtime/Pfim/Pillow proxy, cache and memory limits
remain in the actual receipt. `live_acceptance` is `PENDING` and
`game_started_or_controlled` is false.

## Portable codec proof inputs

A mapped `codecException` uses an explicit `kind` discriminator. Existing
`uniform-official` (or the historical absent kind) applies only to BC7 masks
and retains failed/success controls. New kinds are
`official-bc7-block-selection` and `owned-bc7-block-repair`. They bind `reason`
and `proof:{source,sha256,bytes}` to a portable package under `evidence/codec/`.
The package binds `kind`, original `source`/`sourceSHA256`, `role`, exact
`candidateSHA256`, original `baselineIndexSHA256`, `gateSettings` and its digest,
and `dimensions:{logicalWidth,logicalHeight,physicalWidth,physicalHeight}`.

`namedInputs` maps canonical role names to `{basis,source,sha256,bytes}`.
`basis` is `baseline-art`, `baseline-index` (only `index.json`), `source-export`
or `proof-evidence`. Relative paths use forward slashes with no drive, traversal,
reserved component, alternate data stream or reparse ancestry. Proof evidence
stays under `evidence/codec/`; equivalent roles may share one exact artifact,
while conflicting aliases and case collisions refuse. Every declared proof file
is copied, and undeclared/missing codec evidence refuses. Producer receipts keep
their original private context; `producerInputs` explicitly maps each retained
producer input role to its portable input role and unchanged uncompressed hash.
`dependencyInputs` maps each producer/selector/archive receipt role to its complete
original dependency-path to portable input-role correspondence. Every recorded
Python, NumPy, Pillow, decoder/interpreter/native-library and archive-writer runtime
file is retained by exact bytes under shared proof inputs. The private original
path remains provenance context and is never opened by the consumer. Missing,
changed or extra correspondence entries refuse; identical runtime files may share
one physical evidence artifact.
`bindingInputs` separately maps every original path in each actual producer's
`inputs`/`bindingsBefore` inventory to a portable role. This includes prepared
pixels, encoder executable, actual source files, recipes, controls and decoder
dependencies; the key set must be exact. DDS archives compare the original raw
DDS hash, and all archived/raw DDS inputs are independently streamed and verified.

The selection section names `proof`, `producerSource`, `frozenQuality`,
`encoderPin`, `recipe`, `choiceMap`, and six ordered `{id,dds,control}` candidates.
They bind the actual committed selector, quality and encoder pin; original
official GPU commands/settings and prepared source identities; all six complete
official DDSs; and one byte per native block in the choice map. A selected
shipping page needs actual page/frame/raw-alpha PASS. An owned repair may retain
a mechanically verified historical selected base with its failed quality verdict.
It must separately prove the final assembled page against unchanged gates.

Owned packages additionally name `producerProof`, `producerSource`,
`codecSource`, `producerRecipe`, `frameReport`, `pairedCandidate`, `base` and
`patches`. The actual receipt's sorted unique file-relative offsets and retained
payload hashes/hex must replay the candidate exactly. The complete 148-byte
header and every unlisted native block stay byte-identical. Actual source,
codec, input/dependency before/end inventory, frame results and final paired
colour DDS must match. The current actual `block_repair.py` is mask-only and
single-page; neither colour nor white can reuse or relabel its receipt.
Its `producerInputs.frames` must bind the captured original bank's `frames.tsv`.
The source filename selects `pageN_m.png`; original table geometry, unique
identities and selected-page bounds are validated before requiring every report
`slot`/`alternate`/`page` in exact original order and count. Report geometry is
not invented where the frozen producer does not emit it. A repinned subset,
duplicate, reordered or wrong-page report refuses independently of its claimed
frame count.

For a `colour` row, the same `owned-bc7-block-repair` discriminant dispatches
only to the distinct actual `colour_repair.py` and
`troop_dds_colour_repair/1` receipt. The package's `colour` section names
`recipe`, `bindingsBefore`, `bindingsAfter`, `selectedProvenance`,
`changedOffsets` and `frameReport`; `producerInputs` maps every exact original
recipe role. The receipt binds `troop_dds_portable_inputs/3`, exact producer
and codec export bytes, normalized original codec identity, a nonzero committed
source identity, the recipe's exact role/source/gates/index/dependency digest,
and complete before/end source/runtime snapshots. Validation-only or invented
uniform/mask receipts refuse.

Four whole-page official sources and four tiny 32-by-32 layouts are bound by
the actual producer's explicit option names. The complete native choice grid
and each selected tiny/prior/new-owned member replay every final 16-byte block;
whole-page members use the same native offset. The header, exact changed set,
chosen counts and selected-block provenance must match. The retained original
manifest and all original `frames.tsv` rows bind page hashes, geometry and
unique identities, including page1 context. The actual full-page Pillow decode,
all full-versus-tiled strips and every selected page's original colour metric
are required. Fixed-mask failures remain in the unchanged reports and must
match their declared count. `combinedPairProof`, `fullCorpusProof`,
`releaseProof` and `installed` stay false; final global quality and candidate
fixture gates still decide staging. There is no white repair producer contract.

A DDS input has `storage:raw|zip`, `ddsSHA256`, `ddsBytes`, `headerSHA256`,
`ddsWidth` and `ddsHeight` in
addition to its container hash/bytes. ZIP also has `member:payload.dds`, `crc32`,
`archiveWriter` and `archiveReceipt` role names. The latter bind the exported
`release/build_plan.py` and its actual archive receipt. Only one regular member,
STORED or DEFLATED, exact bounded 4K BC7 page size, no extra/comment/encryption,
correct CRC and unchanged decoded bytes are accepted. The writer exposes
`archive_codec_dds(source,output,receipt,item,game,method)` for explicit fresh
private proof output, keeps the raw source, budgets output plus reserve and
verifies both streams. It is not a game installer or a new quality producer.

## Prepared output and independent review

The builder creates `src/` with exact Git archive zip bytes, `bundle/` containing only
declared DDS/metadata/DLL candidates, mapping.json, all hash-bound evidence,
build-inputs.json, build-state.json and plan.json. Failed stages retain
build-failure.json. `sourceBindings` retain separate `blobSHA256` and
`exportSHA256`. The two sources may differ only in CRLF/LF representation;
archive substitutions beyond that refuse before output creation. All subordinate
receipt hashes must match exact exported bytes. Output does not copy unrelated art or permit extra bundle
files. There is no PNG fallback for migrated active page banks.

`troop_dds_install_plan/1` binds the complete source export, baseline index,
mapping, raw reports, sorted case-unique operations and `operationsSHA256`.
The digest is SHA-256 of JSON with sorted object keys and compact separators.
All adds pair with exact captured PNG archives; metadata replacements equal
the committed mutable registry set; five DLL replacements match final fixtures.
The strict DX10 Texture2D reader permits unused `dwDepth` values 0 and 1 only,
while retaining the existing prohibition of `DDSD_DEPTH`, volume caps and other
resource dimensions. Official encoded headers/payloads are preserved as written.

The builder writes `troop_dds_loader_release_evidence/1` after copying actual
receipts. Its sourceCommit, baselineIndexSHA256, conversionMappingSHA256 and
operationsSHA256 match the plan. Claims `exactTransformScopes`,
`loaderAdapterChecks`, `productionFiveProviderEntryPoints` and
`completeMetadataCorpus` are each checked against subordinate results. Its
nativeGameExecution is false and liveAcceptance is `PENDING`. Writing this
aggregate does not establish a new native or live acceptance claim.

Independent review Markdown must have exactly one of each line:

```
Result: **PASS**
Source commit: `<exact full source SHA>`
Plan SHA-256: `<exact plan.json SHA-256>`
Operations SHA-256: `<exact owned operation digest>`
```

The exact review bytes are also pinned during the transaction. Final source
export must retain converter bytes from its accepted source commit even when
later commits add release, corpus, preview or supplemental-check sources.

## Root-operated verification, install and rollback

Run the exported `src/runtime/troop-dds-20261012/release/transaction.py` with
mode `verify`, `install` or `rollback` and explicit absolute `--repo`, `--game`,
`--plan`, `--baseline`, `--review` paths. Install requires a fresh private
`--receipt` path; rollback requires the matching durable receipt. `--dry-run`
runs the relevant gates without live operations. The game must remain closed.

When a plan binds `installationStackBaseline`, pass both explicit
`--installation-stack-baseline <absolute-root>` and
`--installation-stack-hash <exact-index-sha256>`. A current-context plan cannot
fall back to the original stack, and an original-context plan rejects unplanned
current flags. The plan binding is `{indexSHA256,schema,originalArtBaselineIndexSHA256,
reviewedAuthorizationSHA256}`. Its schema is
`troop_dds_installation_stack_baseline/1`; original quality/art bindings stay
unchanged. The exact exported `capture_stack.py` validates completed state, the
current native copies, companion hashes, all 983 original PNGs, 168 metadata and
five before-DLL identities, and the exact reviewed 18 foreign changes plus one
authorized no-op. The reviewed schema2 authorization permits exactly two
hash/size-bound regular UTF8 runtime logs as separate additions, with a
`runtime-log-evidence.json` companion and exact `runtime-log-evidence/<target>`
copies. Those files join the consumer's before/end snapshot; the actual
collector checks their exact authorization, source/copy stability and absence
of extra copied logs. No wildcard additions or extra binary drift are permitted.
The actual transform receipt must bind this same current root,
index and schema. Protected/native preservation and rollback use the selected
current capture. Both baseline bindings are written to durable intent, installed,
rollback and failure receipts. Context/source metadata is checked before and
after consumption and again under the lock, before writes and after recovery.
The helper's exact bytes are captured once with before/after read metadata,
hashed against its exported source binding before execution, and compiled from
that same snapshot. Final file SHA/metadata remain pinned. Hashing a file and
then compiling a separate unbound read is not permitted.
See [STACK_CONTEXT.md](STACK_CONTEXT.md) for the collector's actual schema.

The reviewed schema3 context additionally permits only its exact generated config
transition and existing Naval log replacement. The bound
`generated-protected-evidence.json` companion and three copies (4,824 bytes) join
the consumer's before/end snapshot. Historical Naval text is unavailable and is
never claimed as retained. Its producing DLL and all existing original-art/provider
bindings remain exact; no future runtime/config exclusion is granted.

Actual generic corpus repairs retain the final mapping's original `corpusRepair`
rows. The optional explicit `corpusNative:{path,sha256}` release input binds a
separate exact aggregate index; it is required if any mapped row has that field.
See [CORPUS_NATIVE_PROVENANCE.md](CORPUS_NATIVE_PROVENANCE.md) for its discriminated
schema, portable input correspondence and complete finalizer gates. A limited
page trial cannot substitute for the complete corpus proof.

The guard owns one shared lock over fresh SE currency, exact consumer/native
ABI, complete baseline/native stack checks, independent candidate copies,
archive/metadata/DLL operations, post-ABI verification, journal and narrow
rollback. Gate outputs and incomplete recovery records remain preserved.
No automatic baseline refresh, extra target discovery, dependency update,
game execution/input, source deletion or public upload is performed.
