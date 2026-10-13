# Independent unused 2D depth correction review

Reviewer: Sol (ChatGPT Codex), independent read-only review subagent, 2026-10-13.
Root claim: `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`.

Result: **PASS for the narrow working loader and release predicate corrections
and their source-bound header controls.** The frozen transform production header
correction and repaired source-bound control receipt also pass inspection; the
previous source-stability finding is closed below. The actual committed-export
header reruns also pass at the declared offline boundaries recorded below.
Regenerated provider candidates and final conversion/package fixtures remain
separate evidence. The selector
correction and 86 controls are recorded in `BLOCK_SELECTION_SOURCE_REVIEW.md`.

This reviewer read source, diffs and owner receipts and independently rehashed
the files below. No builds, tests, codecs, native game/plugin entrypoints, DDS
rewrites, canonical asset changes, installation or desktop control were executed.

## Contract and cause

The official pinned DirectXTex mar2026 encoder writes `dwDepth = 1` for 2D DDS.
The old owned strict readers incorrectly required zero for this unused field.
The correct narrow predicate accepts unsigned values 0 or 1 while retaining the
allowed flags without `DDSD_DEPTH`, zero non-texture/volume/cube caps, DX10
Texture2D dimension 3, array size 1, existing mip constraints, format declarations,
physical dimensions, linear size and exact payload length. Values above 1 and
volume layouts remain forbidden. Official header and payload bytes are preserved.

Microsoft documents depth as unused outside volume textures. The pinned writer
explicitly emits 1 in its Texture2D case; its reader independently assigns 1 to
Texture2D metadata and requires volume flags for Texture3D. Captured Pfim and SE
metadata inspection found compressed upload dimensions/payload sizes based on
width and height, without a depth-dependent 2D read. This supports the correction
without treating permissive native parsing as proof of a valid volume contract.
Sources: [Microsoft DDS_HEADER](https://learn.microsoft.com/en-us/windows/win32/direct3ddds/dds-header),
[DirectXTex mar2026 DDS source](https://raw.githubusercontent.com/microsoft/DirectXTex/mar2026/DirectXTex/DirectXTexDDS.cpp).

The prior synthetic DDS fixtures left depth zero. Their passing results did not
establish acceptance of actual encoder output. The private selector preflight
caught this mismatch before creating custom output; its reproduced failure and
new old-reader RED/corrected-reader GREEN controls are preserved separately.

## Loader source and controls

| Working source | SHA-256 |
| --- | --- |
| `loader/DdsHeader.cs` | `23f93c6ae4cd66d79619e8f38b371ab230bdcfe2383c78121e2bb23a5cd86f6e` |
| `loader/tests/depth_header_checks.py` | `d8ca34cbcb3682f520973c95be97ea38f536edeb62ac4e06d3d6de5df023fcd5` |
| `loader/tests/DepthHeaderChecks.cs` | `ac007bc33861bd846107b6abcd5d82001a9e4b3f36f81356dcf7a9d5843adac2` |
| `loader/tests/DepthHeaderChecks.csproj` | `3f20316e5851df9b32ad6732c89ea4299a98bfa63fdbbb79ead0a03bdd336752` |
| `loader/tests/LoaderChecks.cs` | `97c761af9af2097a16bc8c8e382d70cf66796c5467be00b3ba520c1bbd6de9db` |
| `loader/README.md` | `5737ee7fcd34be8eace034f91251927cc461ef9888dc7e8f98f00a28713c93ef` |

The production diff changes `U32(data, 24) != 0` to `U32(data, 24) > 1`
and explanatory comments only. Since the read value is unsigned, this is exactly
the bounded 0/1 predicate. No other guard or uploader behavior changes. Normal
synthetic loader fixtures now explicitly write depth 1 and reject depth 2; new
controls also cover depth 0 and retain DEPTH/volume rejection at both accepted
depth values. These source changes do not themselves constitute a rerun of the
complete loader/source/provider fixture suite.

The new host compiles each actual DdsHeader source against a declared
TextureFormat enum boundary. For the actual corrected corpus it calls Validate,
Size and ReadPrefix, verifies dimensions/exact payload length and exact returned
header bytes. The original host rejects all 983 actual prefixes at the old depth
predicate; corrected accepts all 983. Malformed-layout controls under both readers
use depth zero so the old depth refusal cannot conceal a broken independent
volume/array/mip guard. Corrected controls separately exercise both 0 and 1.
Legacy DXT1/DXT5 and DX10 BC1/BC3/BC7, mip modes, depth 2/uint max, DDSD_DEPTH,
volume/cube/cube-face caps, mip chains, truncated/trailing lengths, 1D/3D dimensions,
DX10 cubes, arrays and premultiplied alpha remain covered.

The exact runner path must match its declared source. It inventories source before
building, checks the old-to-new normalized predicate-only change, binds the
captured census and partial mapping, verifies captured prefix hashes/stat before
and after execution, rechecks compiled hosts and all source identities at the
end. Full payload SHA values are explicitly references to the partial map and
are not recomputed by this test.

Owner receipt:
`_work/bc7-dds-20261012/loader/depth-fix-1/actual-headers/receipt.json`, SHA-256
`c262dd107e077f8b348d88b44d6a52d7512ef9538cba92e2f42d05f84ec57716`.
It records original reader SHA
`e7796fc5d7b1ecdecdf7ed3b7175597e61bea053da42d4d03d88a4f8a4f14607`,
1,075 expected-RED checks, and 5,034 corrected-GREEN checks. It binds census
`fa0a34d930531f57faff1360936b8dbc68268147218d57225777b4bd7849ead9`
and incomplete mapping
`e9482581562ffcdba6cdcec94621ea5df86809f99f272f52a96a920d5246d9f0`.
No actual compressed payload is decoded or rewritten, and no Unity/SE/Pfim/game
methods execute in this declared-enum managed host.

## Release source and controls

| Working input | SHA-256 |
| --- | --- |
| `release/transaction.py` | `6b9e80883a479e4621a0777162933b6fc864f9e0fa4e1f0bd953ef2799201b14` |
| `release/test_transaction.py` | `3ccfff33a5f8da288f3af723456ce079c30227ac39ef36bb399cfe3986705425` |
| Actual header census | `fa0a34d930531f57faff1360936b8dbc68268147218d57225777b4bd7849ead9` |
| 22-group transaction receipt | `b6fb8d06dc4e3f7ee684876d5c70a924a30f155ffa92cda5ca1d1ef123510d38` |

The sole production release diff changes its depth predicate from nonzero refusal
to values outside (0, 1) refusal. Allowed flags, all caps, DX10 dimension/array,
mip, format and payload guards remain identical. The test diff adds explicit
depth 0/1 acceptance and depth 2, DEPTH, volume caps and 3D negative controls.

The canonical census executes the supplied actual original and corrected
transaction sources' check_dds functions, rather than a rewritten stand-in.
It binds both sources, the runner and partial mapping before/end, visits exactly
983 distinct mapped DDS paths through the established secure-path helper, and
checks each captured header/stat before/end. All 547 BC7 and 436 BC3 headers have
depth 1, flags 0xA1007, DX10 dimension 3, array 1 and zero caps2; old rejects and
corrected accepts all 983. Its receipt explicitly reports incomplete mapping,
header/stat-only observation and referenced full DDS hashes, avoiding a false
full-payload or final-quality claim.

Census path:
`_work/bc7-dds-20261012/release/header-depth-20261013-0050/header-census.json`.
Transaction receipt path:
`_work/bc7-dds-20261012/release/tests-depth-20261013-0050/tests.json`.
The latter records 22 groups / 36 fixture cases PASS, with fake game directories,
stub process/shared-lock/currency/ABI boundaries and no real game writes.

## Initial frozen transform source and actual-header controls

**Production source verdict: PASS for the narrow correction.** The extraction
from the original per-file body into `validate_dds_header` preserves every prior
header/layout/format/linear-size/payload comparison except the authorized change
from depth zero to 0 or 1. Production `validate` invokes the helper exactly once
per file, after its unchanged mapping/source/quality/frame/role/dimension/hash
requirements. Its optimized-Python refusal remains. The helper's bounded depth
condition does not bypass the existing allowed flag set, zero volume/cube caps,
DX10 dimension 3 or array 1 checks. The full gate continues refusing the actual
failed incomplete map before any candidate can be accepted.

The only `release.py` change adds `header_controls.py` to its source hash inventory.
No provider transform, loader injection, shader, metadata migration or install
behavior changes in these five frozen paths.

| Frozen transform input | SHA-256 |
| --- | --- |
| `transform/asset_gate.py` | `34053ecdd30a3d7244008f8765a660f001e9615e2e996ce66bba73d5e335a9e0` |
| `transform/header_controls.py` | `c2c0ff5e913b5edbfd1a7062621777257305db668949e0c05c7566923372ca9a` |
| `transform/release.py` | `963cf47bf1d943917d5087906c62f192a61b59fab2c346742b12ead71d6fdaef` |
| `transform/README.md` | `54838f4a30275a67288df7acb7ac0d13ce4eb7e10dacfafb634bda17e97d2496` |
| `transform/HEADER_DEPTH_CHECKS.json` | `7dc5edd9c6538fe2ccc1f35179764c7da649484469b23c7d305e5abfe7c4a39a` |
| Actual-header receipt | `3223175639fb2a1fb7150e7e12550a49fd2060eba70a17d2052b730e23645096` |

All six hashes were independently rechecked. The summary's four source hashes
match these exact working sources, and its evidence pin matches the raw receipt
at `_work/bc7-dds-20261012/transform/header-depth-controls-2/receipt.json`.
The raw receipt contains 983 distinct targets, all with actual depth 1. It reports
983 old-statement RED / corrected-helper GREEN and 983 in-memory depth-zero
positive controls. The frozen original source is pinned to
`8a77502c1de2dbd8b3995214b82a527070e7c6399f6a15d110f0daa06200b19a`;
the original header statements are extracted from that source and executed with
the same file, row and format table, rather than a replacement old validator.
Depth 2, DDSD_DEPTH, volume caps and DX10 dimension 4 mutations are refused.
AST inspection establishes the production gate calls the tested helper. The
actual incomplete/failed mapping is explicitly rejected. Before/end captured
header hashes, size and modification time remain unchanged; full payload hashes
are correctly described as mapped references, not independently recomputed.
No header normalization, conversion-quality pass, installation or live acceptance
is claimed by the receipt.

**Initial control provenance finding, repaired below:**
this runner records the imported asset gate and executing runner source hashes
only after the checks. It does not capture their initial hashes before importing
the tested module or compare both sources again at the end. Thus the reported
source pin does not itself establish that the recorded source bytes stayed
unchanged while the tests ran. This differs from the repaired loader/primary
runners. The reviewer reported this finding to the root and owner. A narrow
source-snapshot/end-comparison rerun can repair it without altering production
header behavior. This limitation does not change the production predicate
source verdict; the existing receipt is not accepted as complete frozen source
stability evidence.

## Repaired transform evidence freeze

**Corrected working source/control verdict: PASS.** The owner repaired the
identified end-only hash problem without changing `asset_gate.py` or
`release.py`. This supersedes the initial control runner/summary/documentation
pins and receipt above; the initial finding is retained as review history.

| Final frozen transform input | SHA-256 |
| --- | --- |
| `transform/asset_gate.py` | `34053ecdd30a3d7244008f8765a660f001e9615e2e996ce66bba73d5e335a9e0` |
| `transform/header_controls.py` | `00ef20f08be40f621a995c4a89ccf0c4e553d3323249de5f0f0264a07f93fbc4` |
| `transform/release.py` | `963cf47bf1d943917d5087906c62f192a61b59fab2c346742b12ead71d6fdaef` |
| `transform/README.md` | `f421b534e8d7b8acd03a842ce04a1598bfa0be1df9b19e9a9f975d620475746b` |
| `transform/HEADER_DEPTH_CHECKS.json` | `1532a81772e57bf54b3289b83ccc7b10391176490cda41a3eb9330da1edad4fa` |
| Corrected actual-header receipt | `c1de6e842826b24965f8ee8d4b92fe1b500af0706c49760ec38ce458630d126c` |

The reviewer independently rehashed all six files, read the complete corrected
runner and inspected the raw receipt at
`_work/bc7-dds-20261012/transform/header-depth-controls-4/receipt.json`.
The checked-in summary's source and evidence pins match those exact files.
The raw receipt still contains 983 distinct actual targets with old RED,
corrected GREEN and in-memory depth-zero positives, all four strict layout
negatives, and actual full-gate refusal of the failed incomplete mapping.

The corrected runner snapshots its own file and the adjacent validator before
executing any production validator code, requires explicit runner/validator SHA
arguments and confirms its executed path. It repeats these source snapshots
within the complete initial input inventory. Validator execution uses
`compile` on the captured exact byte string under its declared module path,
after checking the on-disk snapshot remains equal; it does not import an
unbound cached validator. The original statements and incomplete mapping are
also parsed/executed from captured, pinned bytes. AST inspection uses the same
captured validator bytes. Original-source CRLF newline conversion for extracting
the original statement block is explicitly documented and does not rewrite files.

The initial inventory additionally binds the frozen original, map, baseline
index, census, registry audit and declared file-backed Python dependencies,
executable and runtime DLL. Every final snapshot must equal its initial path,
SHA, byte length and timestamp. The reviewer compared all **27** before/end
records in the raw receipt; they match. This is an inventory of the declared
dependency file boundaries, not a claim to inventory every interpreter resource.

Stale runner and validator SHA controls are refused. Mid-run source changes
exercise the same equality guard on fresh private runner/validator copies, with
the validator copy first executing its captured bytes. The mutations do not
touch canonical or frozen sources. All four provenance controls are recorded as
refused; final evidence records `capturedValidatorBytesExecuted = true` and
`sourceAndInputsUnchanged = true`. Bytecode remains disabled before validator
execution. The prior source-stability finding is closed for these exact working
bytes and this receipt. The reviewer did not rerun the command.

The original header/payload and numeric quality boundaries remain unchanged.
An exact committed-export rerun still must bind the exported source hashes;
working-tree receipt hashes cannot be silently reused as CRLF archive hashes.
No full payload rehash, codec/pixel quality, complete map, provider build, native
ABI/upload, game, install or live-appearance acceptance is supplied by this test.

## Actual committed-export header integration

**PASS for the narrow header/source/provenance regression from commit
`4caf5d896137948e6f765345181e426d82d4696b`.** This closes the above requirement
to rerun applicable header controls from exact committed-export bytes. It does
not approve the incomplete conversion, transformed shipping providers or release.

The reviewer independently rehashed the archive and export receipt, matched all
**84** extracted files to its bindings, and independently hashed all **84** ZIP
file entries against the same bindings. There were no extra files or mismatches.
Ten relevant exported implementation/runner files compare exactly with previously
reviewed working source after only CRLF-to-LF newline conversion. This comparison
establishes unchanged source meaning; the separately verified actual archive
hashes below establish which byte representation the owner reran. Working hashes
have not been substituted for exported hashes.

| Archive binding | SHA-256 |
| --- | --- |
| `_work/bc7-dds-20261012/source-4caf5d8961.zip` | `c090b3fb153290f28c72430b94850aee953cc3f32d5554f5e00beefedd4414ea` |
| `_work/bc7-dds-20261012/source-export-4caf5d8961.json` | `66aebb0e44ddce0aee4f92040ddde0ef4b07912ec3ce7a1da0818b2cbd381d70` |

The export root is `_work/bc7-dds-20261012/source-4caf5d8961`. All 84 individual
bindings are retained in that exact receipt. Selected actual exported hashes:

| Exported source, under `runtime/troop-dds-20261012/` | SHA-256 |
| --- | --- |
| `loader/DdsHeader.cs` | `a19bb8bdac2027fd994e646b2d86cd012a7bf8122e17c735ea06cc5b5cc7334c` |
| `loader/tests/depth_header_checks.py` | `2c07e1941779305db59b6a22e74be1e835cca14b4777e153ce89edac3fe9c3c2` |
| `loader/tests/DepthHeaderChecks.cs` | `fd678f80d97f216b62c2d7451d7d9bbf395ab61d1bbd803fe9240e30986b0efa` |
| `loader/tests/LoaderChecks.cs` | `4429a122e405af48162add7e6235ae61bd8a8627b2e1174fb41c89bbafb62e6e` |
| `loader/tests/loader_checks.py` | `3e3f5170fdf808a61795b488cffc12a04f8bc30fdf52f11b5d6e5fd422834039` |
| `transform/asset_gate.py` | `3078ecdbf1c37f91eda867e3dd925937a5ba2b3d381e35a886de4a7a32172bdf` |
| `transform/header_controls.py` | `f625ef525f3e3e5a2e20560a34aeb2429aa59badab805c7d61de355471efc12a` |
| `transform/release.py` | `970589dfe5d4dee48c057bb6f9719b02155d5ea5997de6619862d0deb1ca1b72` |
| `release/transaction.py` | `c61e5a65478a7f23dd49a9c3575a3a9cd7fcce6eb73a9f5acd7df9cb84f7fad1` |
| `release/test_transaction.py` | `68b6e5f83bfcc8a7c07f2907979342313002fee1803c6efbb3af70981caf4af4` |

The reviewer independently rehashed each output receipt below and inspected its
source bindings, counts and boundaries. Paths are relative to
`_work/bc7-dds-20261012/`:

| Actual export rerun receipt | SHA-256 |
| --- | --- |
| `loader/export-depth-4caf5d8961/actual-headers/receipt.json` | `4e154ed03febbbd8ddd2ea4b0e34c8b87b0a35c91f71913c9247d32bb5795a2c` |
| `loader/export-depth-4caf5d8961/loader-checks/receipt.json` | `85e7413a7f56945798556f765c57d8971e817e4617c4a5fb1ea00ee6e1aee81f` |
| `release/export-depth-4caf5d8961/receipt.json` | `0ed87567cce88e30e2ae72ac9bf5bb76bb95d3837ccb4c985df3051f6accc037` |
| `release/export-depth-4caf5d8961/offline/tests.json` | `11c4a449ef49c78bf56a751f37ffc482b79f55d043202978a132a855cf61c0ea` |
| `release/export-depth-4caf5d8961/headers/header-census.json` | `8d81261ce151dc1d7635e40d028aba2cc0e69f7ef8fd7a291c82e705e2a69ce0` |
| `transform/export-depth-4caf5d8961/receipt.json` | `bfe2318c92d194c1b0b0031e74ea66fe6af4d75c3d51e10c6b01e4d88fa73d68` |
| `transform/export-depth-4caf5d8961-audit/receipt.json` | `e6d701ce985278ddc587c1005530ba7210c30b0e26c9709388d28b86412ff4da` |

The compiled loader header rerun binds the actual exported reader and test host
source; original archived reader rejects all 983, corrected accepts all 983, and
5,034 corrected checks pass. The bound captured-header inventory SHA remains
`2b36017ed8cc8c65149fd91bd4e842febbd9fe8b73838e2e83980c8f76822af0`.
The reviewer independently decoded all 983 captured prefixes in that inventory:
every header has flags 0xA1007, depth 1, mip 1, caps 0x1000, caps2 zero, DX10
dimension 3, array 1 and straight alpha 1. Its referenced payload lengths do not
constitute payload decoding or full-file integrity remeasurement.

The exported complete helper/adapter checks pass **146** checks each for Units
and Preview aliases. Their structural managed boundaries cover format/header,
compressed upload buffer preservation, one-mip/nonreadable calls, material
bindings, padding geometry, capability/thread guards, exact cache-byte math,
terminal failures and partial resource ownership. They explicitly do not cover
actual installed provider transformation, Pfim pixel decoding, Unity/GPU upload
or native resource destruction timing.

The exported release suite repeats **22** offline groups / **36** fixture cases
and the actual **983** old/new header census. Its 84 source bindings match the
export receipt, source/external identities are stable, and partial map
`e9482581562ffcdba6cdcec94621ea5df86809f99f272f52a96a920d5246d9f0`
retains its hash and file stat before/end. Process, shared-lock, currency, ABI
and quality seams use retained fake directories/stubs; the actual-header census
reads only prefixes and stats. No real game write or install follows from it.

The exported transform runner repeats **983** old RED/new GREEN and depth-zero
positives, four malformed-layout and four stale/private mid-run source refusal
controls. The reviewer independently compared its **27** initial/end records:
zero mismatches. Captured exact exported validator bytes execute; the failed
incomplete mapping is still refused. Its outer audit binds the ZIP, export
receipt, wrapper and all **84** source records before/end. The reviewer compared
the 84 before/end source records with zero mismatches and independently checked
the current complete export. These are source/header/provenance observations,
not compression, provider build or live renderer acceptance.

The reviewer also read both private export replay wrappers without executing
them. Their source implements the reported initial/end source inventories,
exact exported runner commands and refusal/assertion paths. The transform
wrapper additionally checks every ZIP entry binding and captures its own source,
archive and export receipt before/end. Current wrapper SHA-256 values are
`72af9e199ca92ba0b2a81707dd0a30c6343c63fb8ad42d81dfeb94fbd86a4d68`
for `transform/run-export-depth-4caf5d8961.py` and
`204ac146cecb312f35006605cce9e457c659767212176126e0c1bade70844513`
for `release/run-export-depth-4caf5d8961.py`. They are private replay evidence,
not production installation code or an approved release.

## Current documentation claim check

The reviewer read root's current `README.md` validation section and
`review/DDS_2D_HEADER_INCIDENT.md` for scope consistency. At review time their
working SHA-256 values are respectively
`ac8abafe07ffb222851bb1a51fbb49a1c23026a83fcf6e6fe1fb115461abf427`
and `67bd3aaba659c76c5c566c7f4b4a77a263367a1a8756ae0b21da94768acb3fa7`.
Both distinguish repaired headers from unresolved compression fidelity, keep
the full conversion/mapping incomplete and uninstalled, and retain author native
appearance/startup/memory acceptance. The incident's committed-export header
hashes/counts match the checked receipts. The README expressly limits preliminary
preparation measurements to different worker hosts, requested cache warmth and
post-preparation process peaks; it avoids Unity/GPU/full-startup or single-read
claims and separates disk/payload arithmetic from residency. This claim check
does not independently reproduce the separate image-quality survey or benchmark.

The private selector retry remains a numeric fidelity failure: ten of 2,500
frames fail original mask R/G p99 gates. Header integration PASS here cannot
supersede that RED result or the incomplete full-corpus conversion.

## Remaining release acceptance boundary

No fix-worthy defect was found in these narrow working corrections. The root
must still regenerate and bind every shipping
injected provider candidate using the
corrected shared reader, rerun exact candidate fixtures and verify final mapping,
quality and package evidence. Header acceptance does not prove codec fidelity,
native upload/shader pixels, team colors, live appearance, memory or startup time.
It does not authorize canonical replacement or installation.
