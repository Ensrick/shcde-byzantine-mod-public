# Owned BC7 block repair, proposed

This tool covers only the captured Vanguard `body_skirmisher/page4_m.png`.
It preserves original pixels, dimensions, packing, frame tables, pivots and PPU.
The source page is 4096 by 4016, containing 2,500 original frames. This is not a
general corpus repair pipeline and is not installed or accepted in game.

`block_codec.py` is a byte-for-byte copy of the reviewed private owned Mode4/5
Python+NumPy encoder, whose original SHA-256 is
`e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f`.
It performs bounded deterministic endpoint searches on one exact 4 by 4 block,
with the row order supplied by its caller. It does not flip pixels, read pages,
run a native encoder or assemble an atlas. The committed-export source hash is
recorded separately; working-tree newline bytes are not an export identity.
Mode4/5 endpoint expansion, interpolation, rotation, index-selection and anchor
packing are checked against independent Pillow decoding for all12 configurations.
The search is not exhaustive. Failure to return a fit proves no impossibility.

The retained original official-only base proof failed ten frame R/G tail gates.
The exact90 owned diagnostic blocks and one existing official same-offset AW4
block subsequently passed a *virtual decoded* 2,500-frame evaluation. These
records remain unchanged and explicitly diagnostic. They are input evidence,
not an assembled DDS or final page proof.

`block_repair.py` consumes a `troop_dds_owned_mask_repair_recipe/1` JSON document:

- `role: mask`, exact source path, source commit, original codec and a147 selector
  hashes; `sourceBindings` pins the actual exported repair and codec files.
- `namedInputs` has exactly the roles declared in `ROLES`. Each record contains
  a portable path relative to the explicit `--root`, SHA-256 and `container: raw`.
  This first recipe does not interpret archives or extract files. The source PNGs,
  table, index, official recipe, selected base/map/proof, exact extraction,
  owned diagnostic rows/report, virtual report/rows, tail evidence and fixed
  colour DDS are bound. The six official DDS/control pairs are verified through
  their pinned official recipe and included separately in the final receipt.
- `dependencyInventorySHA256` pins the actual full Python, NumPy and Pillow
  source/native-binary inventory used by the prior diagnostic. The inventory is
  captured after selector import identifies the actual NumPy and Pillow
  locations, then pinned before any decoding or fitting calls. It is compared
  again after preflight and final proof. Bytecode writes are disabled before
  decoder imports.
- `replacements` contains exactly90 owned rows and one official row, sorted by
  unique `nativeByteOffset`. Each row declares `blockTopDown`, 16-byte
  `payloadHex`/SHA, old block SHA, original native-pixel SHA and paired original
  colour-alpha SHA. Owned rows add `blockId`, mode, rotation and index selector;
  the official row adds the exact `officialId` from the six-source recipe.

All original and physical coordinates are recomputed. The original PNG and
paired colour alpha must equal the extracted native-row pixels. Owned payloads
must match the reviewed best-SSE and virtual records, independently decode with
Pillow and the owned decoder, and strictly improve the exact native-row float32
weighted R/G SSE. The official contribution is only the existing AW4 block at
native byte offset2774708, previously documented for frame539/0. Every base
block is first checked against the original six official payloads using its
unchanged selection map. This includes same-offset membership for unmodified
base blocks; the earlier failed quality verdict is never rewritten as PASS.

Before creating output the tool refuses missing context, path aliases/hardlinks,
symlink or Windows reparse ancestry, source/hash drift, duplicate or unsorted
offsets, wrong orientation, stale decoder dependencies and unsafe output paths.
Only a fresh child of `_work/bc7-dds-20261012/conversion/block-proofs` is allowed.
Inputs, baseline and canonical candidate assets cannot be overwritten.

The assembler replaces intact16-byte blocks only. It checks that all148 header
bytes, payload length and every unlisted block remain identical, and that the
actual changed set is exactly the replacement list. Independent full-page
Pillow decoding must equal the previously bound virtual pixel image before the
unchanged ce5 frame gate is run on all2,500 frames. Supplemental visible blue
and alpha retain MAE3/p99 24; raw mask alpha retains max64/MAE2/p99 24 for both
all pixels and nonzero original pixels. No gate or threshold is relaxed.

The resulting `troop_dds_owned_block_repair_proof/1` receipt has
`DIAGNOSTIC_ONLY:false` and `nativePayloadProof:true`. These mean an actual
software-decoded DDS payload was checked, not native GPU/shader or live game
acceptance. The receipt includes portable `namedInputs`, exported source
bindings, input and dependency before/after identities, source and paired-alpha
identities, exact base/header identity, replacement provenance and tiny retained
replacement payload, complete `frames.jsonl` hash, exact frozen gate settings,
candidate byte/pixel hashes, failure counts and `passed`. A numeric failure
retains its DDS, frame reports and `passed:false` receipt. Unexpected failures
retain available private evidence and exit with the actual error.

Working-source controls may be run against manufactured tiny DDSs. The actual
full-page proof runs only after independent review, scoped source commit and
an exact source export authorized by the root release owner:

```text
python -B block_codec_checks.py --root <isolated-dds-workspace> --selector-source <a147-export/block_select.py> --codec-source <export/block_codec.py> --codec-sha256 <actual-export-sha> --out <fresh-private-controls>
python -B block_repair_checks.py --root <isolated-dds-workspace> --selector-source <a147-export/block_select.py> --out <fresh-private-controls>
python -B block_repair.py --root <isolated-dds-workspace> --recipe <exact-bound-recipe.json> --selector-source <a147-export/block_select.py> --quality-source <ce5-export/quality.py> --source-commit <full-committed-source-id> --out <fresh-private-proof>
```

`--validate-only` performs the complete preflight without assembling a page or
creating output. It does not constitute a final proof. The declared source
commit and byte bindings must additionally be verified against the actual
archive by the outer release pipeline before promotion.

Memory is bounded to this4K page, one official decoded page at a time and91
replacement blocks. No full corpus, concurrent encoders, game entrypoints,
desktop input or installation is performed.
