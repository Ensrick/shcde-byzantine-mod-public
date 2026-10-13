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

The guard owns one shared lock over fresh SE currency, exact consumer/native
ABI, complete baseline/native stack checks, independent candidate copies,
archive/metadata/DLL operations, post-ABI verification, journal and narrow
rollback. Gate outputs and incomplete recovery records remain preserved.
No automatic baseline refresh, extra target discovery, dependency update,
game execution/input, source deletion or public upload is performed.
