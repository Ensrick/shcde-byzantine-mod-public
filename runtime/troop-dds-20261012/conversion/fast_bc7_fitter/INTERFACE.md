# Fast owned BC7 block fitter: draft interface

Status: **PROPOSED**, source implementation and independent controls pending. This is a new bounded managed fitter, not a numerical port of NumPy's SVD/lstsq seed choices. The frozen Python codec and all art gates remain unchanged. The fitter returns native 16-byte BC7 candidates; it never creates a page DDS, writes art, changes source pixels or controls the game.

Use a .NET 9 console worker, with no NuGet/native third-party dependencies. A Python wrapper builds from an explicit source directory into a fresh private output, pins source/compiler/runtime/binary/input/output identities before and after, runs independent Pillow/Python decoder checks and records timing. Production use requires committed/exported inputs and a separate reviewed complete-page/corpus repair proof.

## Fit batch

Command: `dotnet FastBc7Fitter.dll fit --input <absolute-jsonl> --output <fresh-absolute-jsonl>`.

Fitting requires `DOTNET_TieredCompilation=0`, which asks the JIT to optimize each method on its first compilation. The wrapper sets it explicitly and the output header records it. This avoids a variable fraction of each short batch executing instrumented tier0 code; JIT time remains included in the worker fitting timer. No silent JIT-policy change is permitted.

The first UTF-8 line is:

```json
{"schema":"troop_dds_fast_bc7_fit_batch/1","pixelOrder":"native-bottom-up-x+4*y","records":1,"configurations":[[4,0,0],[4,0,1],[5,0,0]],"starts":6,"iterations":8}
```

Each following line is one exact source block:

```json
{"id":"stable-source/page/block-id","role":"mask","rgbaHex":"128 lowercase hex characters representing 16 RGBA8 texels","pairedAlphaHex":"32 lowercase hex characters representing original paired colour alpha"}
```

`role` is `colour` or `mask`. RGBA input is exactly 64 bytes, ordered `i=x+4*y` in **native bottom-up rows**. The producer must vertically reverse each canonical top-down 4x4 source crop before submitting it. Paired alpha is exactly 16 original bytes and is mandatory for masks; it must be absent for colour. No source reconstruction, opacity substitution or transformed pixels are accepted.

Budget pairs are exactly `1/1`, `6/8` or `12/8`. Configurations are exactly the three above, or the canonical complete twelve: mode4 rotations0..3/selectors0..1 followed by mode5 rotations0..3/selector0. Escalation is explicit in a new batch; the worker does not silently change budgets or configuration sets.

Each batch contains 1..8192 unique records. IDs contain 1..240 visible ASCII characters. Input lines are capped at 65536 UTF-8 bytes, no blank/trailing records or duplicate/unknown JSON fields, and total input is capped at 64 MiB. Input/output paths must be explicit absolute paths with no raw `..` or reparse/symlink ancestry. Output must be new and cannot alias the input. Errors retain partial private outputs but cannot create a success footer.

Output header schema is `troop_dds_fast_bc7_fit_results/1`, binding exact input SHA-256, worker binary SHA-256, runtime version, count, pixel order, configurations and budget. Each result preserves `id`, hashes the exact source RGBA and paired-alpha bytes, and returns a deterministic list of unique candidates:

```json
{"id":"stable-source/page/block-id","sourceRGBA_SHA256":"...","pairedAlpha_SHA256":"...","candidates":[{"payloadHex":"32 lowercase hex characters","mode":4,"rotation":0,"indexSelector":0,"decodedNativeRGBAHex":"128 lowercase hex characters","objective":0.0,"fitObjective":0.0,"hardAlpha":{"alphaMax":0,"clearPixelsRaisedAbove64":0,"opaquePixelsErased":0,"alpha128ClassificationChanges":0,"passed":true}}]}
```

Return at most 108 candidates (three vector fits x three scalar fits x twelve configurations), sorted by hard-alpha refusal first, then colour-only alpha128 classification count, weighted squared error, then payload bytes. Candidate timing is excluded from deterministic candidate content. A final `troop_dds_fast_bc7_batch_complete/1` footer binds the repeated input hash, completed count and worker fit timing. Python retains the output file hash and verifies every requested identity exactly once. Results without a footer, mismatching input hashes, unexpected counts or source/runtime drift are refused.

## Algorithm and gates

Seeds are quantized channel min/max and all original active texel endpoint pairs, deduplicated and ranked using actual integer interpolated palettes. The bounded best seeds undergo weighted 2x2 least squares with an explicit singular guard, endpoint quantization and exact-palette coordinate refinement. This algorithm has no SVD seed and makes no promise of equality with the frozen NumPy fitter. Mode4/5 endpoint precision, index selector/rotation, anchor repair and packing follow the existing BC7 specification.

Colour weights are original alpha/255 for RGB and16 for alpha. Mask weights are original paired alpha squared for R/G, .01 for B and .05 for A. Hard alpha constraints remain raw error<=64, no originalA0 decodedA>64, and no originalA>=224 decodedA<160. Colour index ranking also penalizes alpha128 classification changes. Every output discloses those counts. No block result implies the unchanged full-frame mean/p99, alpha coverage, paired-white, standing, team-colour or native display gates have passed.

## Independent inspection controls

`decode` accepts a `troop_dds_fast_bc7_decode_batch/1` header with `records` and per-record `id`/`payloadHex` for modes4/5 only, returning independently inspectable native decoded bytes. `pack` accepts a `troop_dds_fast_bc7_pack_batch/1` header and exact mode/rotation/selector, two vector endpoints, two scalar endpoints and sixteen vector/scalar indices. These bounded diagnostic modes exist to test all twelve configurations and anchors against manufactured expectations, frozen Python and Pillow, including the existing actual90 mask and1993 colour candidate cohorts. They do not fit or assemble pages.

The independent controls include corruption and malformed input refusal, inclusive alpha64/alpha65/opaque/clear/coverage boundaries, all budgets/configurations, deterministic fresh-process repeats, source/binary/input/output closure, real Windows junction/dangling ancestry, and actual cohort decode parity. The throughput target is **<=1ms per block**, measured separately from build/startup/JSON IO and reported honestly if unmet. Full-page/corpus quality and author acceptance remain separate mandatory gates.

### Bounded adjacent alpha candidates

The schemas, roles, source bytes and global108-candidate output cap are unchanged. Each batch also retains its existing budget-derived cap: min(108, configurationCount * min(starts,3)^2). Thus the canonical three-config1/1, three-config6/8 and twelve-config12/8 budgets remain bounded by3/27/108 candidates. Configuration count and starts remain independent parser inputs. After the original fit pool is complete, colour only may add adjacent scalar-alpha-index candidates derived from returned mode4/rotation0 parents, using only spare slots below that batch cap. For non-anchor texels1..15 with original alpha1..254, test each in-range original scalar index minus/plus one. The mode4 selector determines its existing2-bit or3-bit scalar field. No endpoint, RGB index, source pixel, other decoded texel or anchor change is allowed. Modes5, rotations1..3, masks and sourceA0/255 are excluded. Original clear/opaque/hard-alpha gates remain strict; only hard-alpha-passing, newly decoded, unique alternatives are eligible.

All original candidate members retain their original metadata. Reserve all their slots first; rank unique alternatives using the existing hard-alpha/classification/objective/payload order and take only the remaining capacity. Finally apply the same ordering to the whole pool. There is no original-pool truncation or count-cap increase. Alternative objective uses the original colour weights; fitObjective is recomputed weighted decoded error plus the existing per-texel hard-alpha/classification penalties. No cached-normal field or pair-directed objective is accepted, so unchanged full-page/frame/pair gates remain mandatory.
