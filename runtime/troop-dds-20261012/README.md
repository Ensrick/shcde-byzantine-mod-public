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

## Current validation — 2026-10-13 UTC

All 983 images are encoded in the isolated candidate. The complete unchanged
quality survey checks 296,442 frame identities, 111 normal/white pairs and 888
standing facings. Pair-alpha checks pass; 358 mask pages and 49 color pages
still require fidelity repair. The mapping remains incomplete and rejected by
the release gate. No DDS release is installed. Preserve these failed outputs
and original pixels while developing exact source-derived BC7 block repairs;
local block feasibility does not establish full-frame or atlas acceptance.

Actual official headers exposed an unused 2D depth mismatch in owned validators.
The narrow 0/1 correction preserves official bytes and volume/array/cube/mip
refusals. All 983 old-RED/new-GREEN checks pass again from committed source
`4caf5d896137948e6f765345181e426d82d4696b`, with applicable helper, transform,
source-provenance and transaction controls. See
[the header incident](review/DDS_2D_HEADER_INCIDENT.md).

Six actual near-4K pages have preliminary parsing measurements with one
uncontrolled first observation and five explicitly preread repeats per format:

| Observation | PNG preparation worker | DDS preparation worker |
|---|---:|---:|
| Warm-requested median preparation per page | 164.84–272.44 ms | 10.48–13.23 ms |
| Peak process working set recorded after preparation | 281.23–289.77 MiB | 55.20–55.86 MiB |
| Peak process commit recorded after preparation | 272.66–281.25 MiB | 38.78–39.63 MiB |
| Separate six-file native hash audit median | 86.57 ms | 151.68 ms |

The workers use different hosts/allocators: Pillow straight-RGBA preparation
versus captured Pfim compressed parsing/check/pinning. Process peaks include
runtime and retained buffers through the post-preparation observation. They
are not Unity, GPU, complete-startup, production first-demand or isolated
texture-memory measurements. Audit reads are separate and must not be added to
preparation to manufacture a production single-read timing. Requested warmth
is not proof of achieved cache state. This incomplete candidate's result SHA-256
is `389882743bad5e09eca52f3100075a74a68c9b00ad5f399cecd1eea49f9c279d`;
final accepted outputs must be remeasured.

Inventory math is 6,364,720,544 compressed base-payload bytes versus
25,458,882,176 padded RGBA bytes, exactly 75% less representation data. DDS
disk files total 6,364,866,028 bytes versus 2,861,153,242 PNG bytes: 2.22458 times
the disk volume. Neither total describes actual residency or startup speed.
The larger verification-read volume remains a measured tradeoff to retain in
the final corpus benchmark. PERF-01 / GitHub #60 stays OPEN.

## Native repair and loader integration checkpoint

Two difficult Vanguard pages now have actual assembled DDS proofs. The repaired
4096 by 4016 mask passes all 2,500 original frame identities, supplemental B/A
and raw-alpha checks. Its DDS SHA is
`bdde626afd3ab3370cc1fccfcbb87dd3ffe01a1fd6fc2a72ee8c2c4fc7cf1b08`;
native receipt SHA is
`992d6286730b45e629a9e331f29716ee0b22324459b2c57c9d5e217c3bdd78a9`.
The repaired diagonal-gold color page passes all 2,506 color frames and exact
compressed-block replay, independently reviewed after assembly; its receipt SHA
is `ad470836e1aecd5a5b1f41755117401bf98e73744ce6d2909c851532d2b6b608`.
That color proof explicitly retains 1,555 failures from its unchanged old mask.
Neither pilot substitutes for the complete corpus gates or author acceptance.

The serial repair producer and managed BC7 fitter are implemented. Independent
final source reviews pass 26 manufactured producer controls and bounded replay
of the actual fitter, including archive line endings and deterministic worker
responses. Full corpus execution, final metadata and all-team visual review
remain pending. The original partial mapping is still rejected by release.

The committed scalar art-evidence helper also passes its actual exported-source
replay. Integration into the five current provider DLLs is underway, preserving
their original non-art code. A separate guarded time adapter is under review;
it must observe an existing constructed time provider without creating one.
An observed initialization attempt never proves subscriber completion. These
offline checks do not demonstrate Unity uploads or native shader behavior.

Private working DDS files were compressed in NTFS storage to recover
3,928,322,048 allocated bytes. All 983 file contents and protected originals
remained identical. This is artifact storage recovery, not a game-memory result.
Final benchmarks and deployment files must use verified uncompressed copies;
working-file decompression must not influence the PNG/DDS comparison.

## Actual repair trial and throughput correction

The first full-size generic color repair stopped at its unchanged 300-second
fit-stage limit. Initial selection failed 114 of 2,506 frames; the run did not
reach post-fit validation or native page assembly. This timeout does not prove
quality infeasibility. Its source/tool closure stayed stable and its failed
artifacts are retained. Result SHA is
`60c7992537d410e2b4952bb61ef9355f6c926264bc2e5e92f18449d900a558dd`.

Preflight took 89.704 seconds, verified copying 111.031 seconds, and repair work
354.515 seconds. Sixty batches handled 3,520 requests and 10,560 candidates:
fitter compute totaled 3.111 seconds while recorded adapter time was 139.831
seconds. That adapter timer excludes the first source/runtime boundary. A
separate read-only probe measured each 3,396-file boundary at about 1.9 seconds.
Grouping up to 256 requests and hashing captured output once per batch are
being checked without removing source, ancestry, decoder or quality gates.
No measured whole-page speed improvement is established yet.

The run retained 6,497,891,966 logical bytes including its complete copied
6,426,949,416-byte input tree. D's exFAT allocation unit is 1 MiB, so many small
trace files consume more physical space. The complete conservative plan at a
65,536-block cap is 2,197,203,437,834 bytes and remains unapproved. A bounded
serial resource contract must account for actual allocation and preserve all
proofs before full-corpus execution.

Fitter-worker peak working set was 43,212,800 bytes; encoder peak was
245,166,080 bytes. Full parent decode/fit peak remains unknown because the
historical failure path omitted its final measurement. A separate tail-aware
measurement correction is under review. These are conversion-worker results,
not game startup, Unity/GPU residency or final accepted-asset measurements.
No DDS release is installed; PERF-01 and GitHub #60 remain open.

## Current-only IL bundle — 2026-10-17

The current IL bundle accepts only the exact reviewed schema-5 preservation
context: stack index `1d3b738b…`, authorization `5cf6b52a…`, official SE
2.14.2 `577f9aab…`, and the captured existing BepInEx bytes. The historical
schema-1–4 code remains as provenance; this bundle refuses those contexts.
Historical bundles retain their historical dependency contracts.

The existing loader path contains the byte-exact reviewed SE-2.14.2 time
capability source. Its gate requires the four genuine `Tool.Metadata.TypeSig`
plus method/body fingerprints from that source, with no generic hash bypass.
The capability still checks the already-created Lazy value and observed
initialization attempt; it never calls the creating Instance getter or claims
subscriber completion. The four plugins declare SE minimum 2.14.2. Original
assembly references remain intact; Heraldry adds its explicitly reviewed
SE-2.14.2 reference. The 23-path loader source domain is unchanged.

Current source changes remain pending independent review, the committed build,
and the targeted historical-identity refusal/current-identity checks. No
runtime, author, release or installation acceptance follows from this source
qualification.

## 2026-11-27 PERF-02 prefetch store (side branches only, not on main)

Claude (startup-perf agent), at the lead's direction: `loader/DdsTexture.cs` gained a bounded background verify
store (`DdsPrefetch`, two below-normal threads, six files, 30 s expiry; `ReadVerified` takes bytes its own
`ReadCore` hashed for the identical path, hash and size) and `loader/prefetch-checks/`, only on branches
`claude/units-01771-perf02-prefetch-20261127` and `claude/preview-01182-perf02-prefetch-20261127` (Units 0.1.77.1,
Preview 0.1.18.2). This folder on main is unchanged. Record: `runtime/units/recipes/0.1.77.1-perf02-prefetch/README.md`.
