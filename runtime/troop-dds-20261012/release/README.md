# Troop DDS capture and transaction

## Direct conversion with the current mask shader

The explicit `troop_dds_native_team_mask_rg/1` route uses the independently
captured current `Unlit/TeamColour` program: mask R controls tint and G controls
cutaway. Its encoder input retains original R/G and derives B=0/A=255. Original
PNG identity, RGBA pixel identity, geometry and transparent padding provenance
remain recorded separately from this derived representation. Colour and white
alpha, matte, coverage, erased/raised pixels and paired-alpha limits are unchanged.

`maskChannels/2` binds the committed policy source, exact shader-comparison bytes,
all original/candidate mask hashes and every captured frame/standing identity.
R/G retains MAE 3 and p99 24. Seven-cutoff CPU alpha measurements are diagnostics;
they do not grant shader, rendering or gameplay acceptance. Mask B/A and raw mask
alpha are diagnostic channels under this explicit policy. The old `/1` receipt
and codec exception rules remain separate; they cannot be relabeled as `/2`.

Only a mask validated against that policy can use DDS OPAQUE alpha mode 3 in the
release consumer. Default colour/white admission remains UNKNOWN/STRAIGHT 0/1;
PREMULTIPLIED 2, CUSTOM 4 and reserved values remain refused. No DDS header or
payload is rewritten to obtain admission. The final installed set still requires
all 983 DDS paths, 168 metadata files, exact aliases/registries, committed loader
evidence, full frame/paired/standing quality and the existing installation gates.

The optional colour cache independently replays 49 completed colour candidates
from the stopped source `8a89e198d9655acf0fa86229eeca3593592445f6`, recipe
`a74b04eeeeb60b26bc195804c83521e16c9bb0d26aca537a78cba7496883c8f2`,
checkpoint 0049. Historical page receipts stay byte-for-byte unchanged. A cache
index and per-row `colourCache` reference carry this separate lineage; no imported
row carries `corpusRepair` acceptance from the aborted run. Existing native block,
fitter build, frame, original-pixel and alias replay checks run again. The new
direct conversion then recomputes complete quality and registry gates against the
new masks. A cache is neither old-prefix nor old-whole-run acceptance, and no
missing producer AFTER/final receipt is manufactured. It performs no fitting.

For a cache-backed release stage, release inputs explicitly pin `colourCacheRoot`
and `colourCache` (absolute index path, SHA-256 and byte length). The mapping binds
the same relative index. The builder includes only its declared portable evidence;
the release transaction independently validates the staged witnesses. Live visual
acceptance and measured game loading/memory remain separate results.

PROPOSED tooling. No DDS files or loader changes have been installed by this
work. The root session owns committed exports, independent review and promotion.

`capture.py` preserves the actual deployed six Byzantine troop provider trees
without executing the game. The current immutable baseline is indexed by SHA-256
`43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064`.
It contains 1,481 non-executable provider files, 344 executable/native dependency
files, 4,965 complete plugin/config fingerprints and the current logs/provenance.
Every copied source before/copy/after hash and stat agreed; complete plugin/config
fingerprints and executable membership/hash were checked again at the end.
An independent final ancestry check covered every copied and live indexed path.

The first attempt refused a destination containment check and remains unchanged
as a named failed capture. The refusal was `Path escapes root: art/BepInEx/plugins/
ByzantineBorderRiderActions/art/death/lower/page0.png`. The same 153-character path
resolved within the canonical root when inspected after the refusal; the precise
transient Windows resolver condition was not captured. The successful attempt
used lexical containment against canonical roots. Explicit symlink/reparse
ancestry checks were added afterwards and independently applied to that capture
before consumers were notified. Current collector source includes those checks.
No staged file from the failed attempt was reused.

Art scope is the deployed eight Byzantine units, their Icon Bearer and Border
Rider supplements and troop heraldry. The existing active custom Lord atlas pair
is included because the shared Preview loader uses it. Portraits, UI icons and
unrelated troop art remain unchanged. Hospitaller, naval and landscape files are
fingerprinted for preservation and are not converted by this scope.

## Exact plan preparation

`build_plan.py` creates a fresh private stage from the committed source and
explicit hash-pinned offline artifacts. Its input contract is documented in
[INPUT_SCHEMA.md](INPUT_SCHEMA.md). It exports the committed archive, copies only the
declared candidate files and reports, builds the aggregate receipt, and validates
the whole scope before writing `plan.json`. Sources use actual Git archive zip
bytes with separate Git-blob and exported-byte hashes; only CRLF/LF normalization
may differ. Report source hashes bind the exact exported bytes. An incomplete stage retains a
failure record and cannot serve as an installation plan.

The current corpus has 983 atlas assets: 547 colour/white BC7 pages and 436 mask
pages. BC3 is the default for the captured masks, which all have fractional
alpha. A mask BC7 exception requires the same captured source, unchanged strict
gates, a failed BC3 control and a successful BC7 control, plus exact settings and
candidate hashes. BC1 cannot discard fractional alpha. BC4/BC5 and sRGB are
refused. Every DDS is a reviewed DX10 2D texture, one mip, one array element,
unknown or straight alpha, and dimensions rounded to four-pixel block boundaries.
Its original logical dimensions and frame geometry are preserved.
For this 2D contract, unused `dwDepth` may be 0 or 1. Official pinned texconv
sets 1 while omitting `DDSD_DEPTH`; volume caps, the depth flag, depth values
above 1 and non-Texture2D DX10 dimensions remain refused. No header or payload
normalization is performed.

Codec provenance is dispatched for every mapped role. `uniform-official` keeps
the existing failed-BC3/successful-BC7 mask controls. The distinct
`official-bc7-block-selection` and `owned-bc7-block-repair` kinds require a portable
`troop_dds_codec_provenance/1` package bound to the exact original, role, layout,
final DDS, immutable original index and unchanged gates. Selected mask blocks
retain all six ordered official encodes, recipes and controls, pinned texconv
and quality source, and the complete native choice map. Each selected 16-byte
block is checked against the same file-relative native offset in its declared
official encode. A failed selected base remains explicitly failed and cannot
authorize a shipping selected page.

An owned mask repair additionally binds the actual committed Python/NumPy
producer and codec, its stable source/dependency inventories, complete page
frame report and original/final paired colour. The captured full original
`frames.tsv` selects the exact source page and binds report identity, order and
count; selected geometry is validated in that table. Report counts cannot
authorize omitted, reordered or duplicated frames. Sorted unique offsets begin at
148, followed by aligned 16-byte BC7 blocks. Replaying the retained patch bytes
must reproduce the final DDS hash, preserve its complete header and every
unlisted block, and match exactly the declared changed set. Owned Mode4/5 blocks
retain their original native pixel and paired-alpha identities; official repair
contributions retain their same-offset ensemble identity. Compiler/build pins
are needed only if an implementation actually uses a compiled producer.

The single-page mask producer does not authorize colour or white pages.
Relabeled mask receipts refuse through the public asset validation path. The
separate `colour_repair.py` contract binds four complete official GPU pages,
tiny official 32-by-32 layouts and reviewed prior/new owned members. Every
native block must equal its declared member, with the original header, exact
changed offsets and contribution counts. Its actual assembled-page receipt
must retain complete original bank geometry, Pillow/full-versus-tiled parity
and every original colour metric. Recorded fixed-mask failures stay failed;
colour-only proof grants no paired-mask or whole-corpus acceptance. A
validation-only receipt refuses. White repair has no reviewed producer and
refuses. Synthetic guard fixtures prove path and byte mechanics only; they
grant no quality acceptance or permission to stage the real corpus.

Large official proof DDSs may be retained in a lossless ZIP outside `bundle/`.
Only one regular member named `payload.dds`, DEFLATED or STORED, is allowed.
The bounded writer in `build_plan.py` retains its raw input and records the
exact writer, Python/zipfile/zlib identities, original/archived DDS hashes,
length, header, CRC and stable before/end inputs. Consumers bind that actual
writer receipt to the committed export and stream at most the exact page length
plus one overflow check, without extraction. No extra members, aliases with
conflicting identity, traversal, reparse ancestry, unsupported compression or
changed bytes/stat are accepted. These archives are proof evidence; the
installed bundle remains exactly 983 DDSs, 168 metadata files and five DLLs.
Producer, selector and archive runtime files are retained as deduplicated named
proof inputs. Exact path-to-role correspondence covers the complete recorded
Python/NumPy/Pillow/decoder and interpreter/native dependency inventory. Private
historical paths are context only; consumers open the bound portable copies.

The 168 mutable metadata files are 163 manifests, two inventories and three
Heraldry registries. `standing-frames.tsv` remains byte-identical. Frame quality
coverage binds every captured `frames.tsv`, including private banks without
manifests: 296,442 rectangles, plus 111 normal/white pairs, 888 standing facings
and eight white facings per pair. Identities and counts must match the captured
registries. The five raw quality reports, literal committed gate settings,
official encoder pin, committed asset census and registry audit are required.

The supplemental `troop_dds_mask_channels/1` receipt is required. It binds the
final mapping, original raw reports, exact frozen quality source, committed
checker/census, every captured identity/table and original/candidate mask page.
Visible A/B use the existing weighted MAE 3 and p99 24 limits; each page's raw
alpha uses max 64, MAE 2 and p99 24. Zero failures and empty hash-bound failure
evidence are required. This separate check does not change the production
converter or encoded bytes, recompute recorded pixels, or claim shader execution.

The builder reserves the independent-copy budget plus 1 GiB before it creates
output. Optional DDS hardlinks require explicit immutable conversion-root
declaration, actual read-only input attributes, the same NTFS volume and stable
verified bytes. It never marks a source read-only or changes linked bytes. The
default is independent copies. Installation always copies candidate bytes
independently, even when preparation used hardlinks.

## Offline evidence

The aggregate `troop_dds_loader_release_evidence/1` records each checked claim
and binds the transform, scope, source-adapter, five-provider entrypoint and
metadata corpus receipts. Subordinate reports use their actual schemas; a
generic `PASS` assertion is insufficient. All source inputs must match the
committed export, including FastHash, DeferredArt and the shared guard tools.

Primary CLR fixtures require captured original RED and shipping candidate GREEN
for Preview, Units, Border Rider, Icon Bearer and Heraldry. The additional Border
material-setter original RED must show its live-resource regression witness;
the candidate must clean up the matching fault path. GREEN requires zero live
owned stub resources. Already-dead Destroy requests remain disclosed and are
not treated as evidence of a second native release.

The metadata corpus requires 16 serial fresh-process runs: one uncontrolled and
three warm-requested samples for each original/candidate Preview and Units pair.
It compares 123 Preview banks and 34 Units banks, their order, carrier metadata,
sparse counts and aliases; exact repeated file/hash accounting; the actual
merged BCrypt route; every visited captured/candidate asset hash and byte size;
and zero art allocation/decode/upload calls. Its timing/memory remains a managed
fixture measurement with named file/hash observation and platform boundaries.
It does not establish the live default startup subset or startup improvement.

Offline texture measurement separately binds the exact mapping, complete byte
accounting, measurement source files and its no-game/pending-acceptance boundary.
All-page compressed payload totals are hypothetical residency totals. Worker
process memory and CPU preparation cannot be reported as live Unity/GPU memory.

## Guarded transaction

The original source-art capture remains immutable. When separately reviewed
foreign files change, an explicit current stack-only capture may be supplied
using the root/hash pair described in [STACK_CONTEXT.md](STACK_CONTEXT.md) and
[INPUT_SCHEMA.md](INPUT_SCHEMA.md). The completed current context must prove all
983 PNG, 168 metadata and five before-DLL inputs unchanged, with exactly the
authorized 18 Landscape Animals changes and one unchanged authorized file.
The separately reviewed schema2 authorization additionally binds exactly two
regular UTF8 Icon runtime logs. Their exact copied evidence and companion
inventory are verified before/end with the other context files; no wildcard
log or binary drift is allowed.
The transform binds that same selected stack. Fidelity and conversion continue
using the historical art index; native/protected preservation, fresh dependency
currency, backup and rollback use the current stack. Neither context is refreshed
implicitly. Both hashes remain in the plan and durable recovery receipts.
The context helper is compiled only from one captured byte snapshot whose SHA
matches the exact committed export before execution. Read-time metadata and
final disk identity are checked separately; a later read cannot substitute code.

The conversion mapping has schema `troop_dds_conversion/1`. Its `files` rows bind
each source PNG and target DDS with before/after SHA-256, logical dimensions,
stored dimensions, format, role and payload bytes. Its `metadata` rows bind each
updated manifest/hash table. Loader rows separately bind actual deployed DLLs
to their reviewed candidates and new versions.

The install plan has schema `troop_dds_install_plan/1`, a committed source export,
the immutable baseline index hash, the exact conversion mapping hash, exact
candidate/evidence hashes, and a sorted `operations` array. Each operation has:

| Kind | Target before | Target after | Candidate source |
| --- | --- | --- | --- |
| add | absent | exact DDS hash | bundle-relative file |
| replace | exact deployed DLL/metadata hash | exact candidate hash | bundle-relative file |
| archive | exact replaced PNG hash | absent | none |

All DDS additions must pair exactly with archived source PNGs in the conversion
mapping. Metadata replacements must match that mapping. DLL replacements must
belong to the six provider roots and the captured executable stack. A reviewed
complete target digest binds every file; the installer cannot pick extra files
from a directory or consume an unrelated migration receipt.

The guard requires a fresh official Script Extender gate, all frozen source/tool
bindings, exact live baseline and complete executable/native stack, candidate
whole native ABI and independently reviewed exact plan. A single shared lock
covers dry-run, copy/move, whole-install verification and any restoration.
It checks process closure under the lock and immediately before each operation.
All post-acquisition setup is protected by `finally`, including gate-directory
creation. Canonical absolute root ancestry is checked before resolving paths.
The game path must be the captured installation. Unknown source or target bytes,
traversal, symlinks/reparse ancestry and baseline
churn refuse promotion.

Backup and withdrawn PNGs live under a unique `BepInEx/plugins_archive/troop-dds-`
transaction directory, outside scanning and art manifest paths. Source PNGs are
moved there, never deleted. DDS additions are preserved outside scanning during
rollback; exact previous manifests and loaders are restored with PNGs. Recovery
preflights the complete owned target set and refuses any unexpected foreign file.
Before any live operation, the complete original set is copied and verified,
and a `BACKED_UP` intent receipt is saved privately and in the transaction archive.
The unique gate directory, journal and receipts retain the exact plan/source,
review and owned file hashes. Success changes the intent to `INSTALLED` only
after whole verification. No unreviewed installer discovers its own targets.

Installation budgets original backups, live independent candidate copies,
retained failed replacements, the largest restoration copy and a 1 GiB reserve.
Every copy also checks the remaining space. Whole native ABI and the protected
full-stack inventory must pass after either
installation or restoration. An incomplete recovery stays an error.

Explicit rollback accepts only the same reviewed plan and its `BACKED_UP` or
`INSTALLED` receipt in the reserved archive namespace. A partial rollback may
resume only exact known before/after bytes; unknown owned bytes or changed
unrelated files refuse restoration. If a game opens during writes, recovery
refuses further live changes and records the incomplete state; the durable
intent permits a later guarded rollback with the game closed. Every attempted
live write has a post-write ABI attempt and an honest failure journal.

## Verification boundary

`test_transaction.py` runs retained fake game directories only. It tests actual
file operations, exclusive additions, backup/rollback/resume, every interruption
boundary, hardlink preparation, isolated committed exports, extra file/path/hash
refusals, strict DDS headers, source-quality binding, corpus receipt mutations,
disk reserves and top-level CLI install/recovery/receipt/journal paths. Process
states, real shared lock, Script Extender currency and native ABI are explicit
test stubs; its DDS payloads and reports are nondeployable fixtures. Test receipts
bind the exact three executing source files. No real installation is tested by
these fixtures.

`test_transaction.py --canonical-headers` additionally compares the actual
frozen original and corrected readers against all 983 mapped canonical headers.
It binds their source hashes, the exact partial-map hash, every header hash and
stable file size/mtime before and after. Legacy mappings retain the original
unused-depth RED control. Canonical R/G mappings authenticate the committed
policy plus `--mask-shader-proof`, and count baseline colour PASS and opaque3
mask RED separately before requiring all corrected headers GREEN. This is a
header inventory, not full payload verification or runtime acceptance. The mode
requires `--original-reader`, `--candidate-reader`, `--mapping`, `--art`,
`--map-sha` and a fresh private `--out`; it never modifies canonical art.

The 49-colour cache retains historical source-export identities separately from
its current consumer sources. Exact fitter and encoder-pin bytes travel as
portable evidence sidecars. A failed preparation with no published index may be
reused only with `--reuse-failed-preparation` and a Root-approved closed-failure
binding, using the unchanged original `--spec`. Recovery re-derives the complete
file map, hashes every existing copy, rejects missing or extra files, adds only
new sidecars/evidence, and runs the full native49 replay before publication.
It never accepts the interrupted whole run or a historical prefix.

## Remaining gates

Generic corpus-native repairs use the separate
[CORPUS_NATIVE_PROVENANCE.md](CORPUS_NATIVE_PROVENANCE.md) contract and retain the
actual final mapping bytes. Their consumer source is captured and hashed before
execution, just like the current-stack helper. Pilot provenance remains a distinct
branch. `test_corpus_native_guard.py` covers manufactured alias/frame/native/ZIP,
retained fitter protocol and resource refusals; it performs no GPU/fitter child,
actual corpus acceptance, game write or install.

The schema3 current-stack consumer also snapshots the exact generated companion
and three approved config/log copies. The independent source review is
[STACK_GENERATED_CONTEXT_REVIEW_20261013.md](STACK_GENERATED_CONTEXT_REVIEW_20261013.md).

The final production mapping, supplemental mask gate, final committed-export
transform/fixtures/measurement, exact independent plan review, fresh SE currency,
candidate and whole-install native ABI, closed-game guarded installation and
author live acceptance are distinct gates. Offline receipts do not claim GPU
pixels, shader execution, live native coexistence or the author's verdict.
Author startup, artwork and gameplay acceptance remains pending until the author
tests the corrected installed release. This tooling does not launch the game or
send game input.
## Offline owning-source candidate validation, 2026-10-19

The explicit nondeployable `/2` source-build profile separates historical PNG
controls, installed DDS preimages and newly compiled DDS candidates. The legacy
`/1` installation context and its default refusal rules remain unchanged. No
candidate context is an installed-stack receipt or permission to update SE.

A post-DDS parent is an explicit five-DLL overlay over the validated historical
parent: exact installed SourceO plan/receipt, then the exact e612 repair
plan/receipt and closed acceptance. All 361 dependency paths remain; five hashes
advance and 356 remain equal before the complete authenticated official package
overlay. The source-bound policy fixes the seven parent authorities and five
package proofs. Physical path/hash/size/stat and authority bookends are required.
The authorization JSON has a `-text` attribute because its exact bytes are pinned.
Installed and candidate SE byte-length roles are separate even when equal.

Classic and owning entry/corpus callers share one offline build helper and the
existing compiler-capture properties. `--preview-trusted-page-contract` explicitly
binds the accepted mapping before entry runs; ambient conflicting values refuse.
`/2` entry and corpus reports require genuine 16-run role matrices and bind every
consumed detail to the final artifact inventory; final validation rehashes that
inventory after callbacks. No PNG/DDS auto-detection, guard retarget or fallback is
introduced. Default metadata CLR checks do not execute the real SE clock guard.

Run the focused maintained regressions with:

```text
python -B runtime/troop-dds-20261012/release/test_transaction.py --source-candidate-metadata --out <fresh-owned-output>
```

The private candidate3 run passed 39 focused controls and one real producer with
its internal validator. That run used private source and policy paths. A fresh
committed-export context must therefore be produced after source admission;
the private JSON cannot be retargeted. Exact-path five-target ABI and genuine
`/2` entry16/corpus16 remain required. Provider binaries and their two real6d5a
compiler records can be reused with explicit currentCompilerInputClosure binding.
Raw PG2 FAIL/798 and prior failed callers remain preserved. No installation,
gameplay, shader/pixel, native coexistence or performance acceptance is granted.
## Fixed owner MSBuild response evidence (2026-10-19)

The opt-in candidate-6d/1 source profile binds the exact reviewed provider/compiler origin and distinguishes historical PNG qualification from the current DDS comparison baseline. A missing command-line informational-version property requires actual generated AssemblyInfo, held inputs, six original Csc sidecars and typed emitted metadata. The legacy f9 and literal-inline routes remain available.

The fixed owner response reader preserves the original literal argv. It verifies one held globals.rsp, the observed property layout, four raw input maps and all three original closed phase commands through the existing Windows parser. Source and output namespaces may differ; Preview generated data remains tied to the frozen source export. The raw comparison and complete source/body/inventory/producer/final-facts checks remain unchanged.

The focused run passed47 unittest methods before a later actual-RSP diagnostic precondition failed on CRLF. Its outer exit1 remains FAIL. A separate corrected actual-only continuation passed five original RSP cases and21 refusals with35 stable inputs; it replayed zero unittest methods. The same-size carrier mutation preserved parsed properties, declared hash/length and all four maps and refused at raw hash validation. These finite controls do not issue full compiler/scope/admission DATA. Historical import gaps require a new fully held cohort; all raw PG2 FAIL/798 reports and live acceptance gates remain preserved.
