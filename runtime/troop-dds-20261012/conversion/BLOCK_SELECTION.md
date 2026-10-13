# Mask-only intact BC7 block proof

Vanguard `body_skirmisher/page4_m.png` failed the frozen original gate with
uniform BC3 and GPU BC7 alpha weight32. Lower weights passed frame R/G but
failed the supplemental raw-alpha max64. Extra modes0/2 and a64-block CPU
exhaustive probe did not provide one encoding that passed both contracts.
GPU alpha weight64 supplies alpha-safe blocks, but fails R/G if used wholesale.

`block_select.py` is a separate private proof tool. It invokes no encoder or
game code. Source mask, paired source colour and frames are pinned to the exact
original baseline; every official BC7 input and its encoder control are hash
bound. All inputs must use identical straight-alpha DX10 BC7 headers/layouts.
For2D DDS the unused `dwDepth` may be0 or1. Microsoft DirectXTex's pinned
`mar2026` writer explicitly writes1 for2D; the tool preserves that header
verbatim. DDSD_DEPTH, volume caps, DX10 dimension4, arrays, mip chains and
depth2 remain refused. The first d784507562 private proof stopped before
creating output because its strict depth0 check rejected these official bytes.
The actual unchanged candidate header must fail that previous committed source
and pass the corrected source; focused controls also cover malformed volumes.
An explicit recipe order gives deterministic ties. For each physical4x4 block,
the tool refuses candidates with any raw mask-alpha error above64, then picks
the lowest exact integer original-colour-alpha-weighted R/G squared error.
It copies that official16-byte block intact, preserving endpoints, modes,
indices, native bottom-up rows, dimensions, padding, payload length and header.

The output is decoded independently. Every pixel must equal its selected
official source block. Every actual target-page frame runs the unchanged
original colour/mask gate plus weighted B/A MAE3,p9924; mask-page all/nonzero
alpha MAE2,p9924,max64 also remain mandatory. A failed proof retains output
and reports `passed:false`; it cannot authorize promotion. Numeric success
does not establish native shader, live appearance, startup or GPU timing.

Recipe schema `troop_dds_official_bc7_candidates/1` fields: `source`,
`sourceSHA256`, `colourSource`, `colourSourceSHA256`, `colourDdsSHA256`,
`preparedPixelSHA256`, `expectedPageFrames`, and ordered `encodes` rows with
`id`, recipe-contained `path`, `sha256`, `alphaWeight`,
`control:{source,sha256}`, and `bindingNames` mapping `encoder`, `sourceMask`,
`sourceColour`, `frozenQuality`, `preparedInput` to the exact preserved control
binding keys. The recipe additionally pins `preparedFileSHA256`. Control schema is the original
`troop_dds_mask_codec_control/1`, with exact source/output/gate identities,
official encoder/source/quality bindings and actual GPU BC7 `-bc x` settings.
The tool verifies the actual complete encoder command and exact padded input
file/pixels. No new decoder or imported quality code is accepted without hash
bindings. Pillow DDS plugin, imaging binary, NumPy package source/binaries,
associated library directories and Python executable/runtime are inventoried
before image/quality operations and rechecked after the proof. Bytecode writes
are disabled before decoder imports. Lexical symlink/junction/reparse ancestry
is refused before path resolution, including all output ancestors.

Proof receipt schema `troop_dds_mask_block_selection_proof/1` binds source
commit, selector/frozen-quality/encoder/baseline/recipe hashes, every consumed
input, ordered official candidates, policy, dimensions, native choice-map
hash/counts, final DDS/header hashes and every frame result. Binary choice map
is one byte per physical block in native bottom-up order; unresolved255 is
refused. Both input hashes and source bindings are rechecked after the proof.

Run only after the selector's committed export and independent review. Keep
`--out` a fresh child of the original private
`_work/bc7-dds-20261012/conversion/block-proofs` namespace, outside the immutable
baseline and encoder input directory. This initial mask proof supports physical
pages up to4096x4096. It decodes one official candidate at a time, uses tiled
integer scoring, and retains only its chosen pixels and compressed candidate
payloads. The16-input cap is conservative; current proof uses6. This is bounded
allocation design, not an OS/GPU peak-memory measurement.

```text
python block_select_checks.py --quality-source <exact-ce5-export>/conversion/quality.py
python block_select_checks.py --quality-source <exact-ce5-export>/conversion/quality.py --baseline <immutable-baseline> --encodes <official-candidates.json> --colour-dds <fixed-colour.dds> --prepared-input <exact-padded-encoder-input.png> --encoder <pinned-texconv.exe> --previous-selector <exact-d784-export>/conversion/block_select.py
python block_select.py --baseline <immutable-baseline> --quality-source <exact-ce5-export>/conversion/quality.py --encodes <official-candidates.json> --colour-dds <fixed-colour.dds> --prepared-input <exact-padded-encoder-input.png> --encoder <pinned-texconv.exe> --source-commit <full-committed-selector-source> --out <fresh-private-proof>
```

This does not edit the frozen production converter, canonical candidate,
original PNGs, frame metadata, loaders or live game. Reuse, installation and
full-corpus finalization remain separate reviewed operations.
