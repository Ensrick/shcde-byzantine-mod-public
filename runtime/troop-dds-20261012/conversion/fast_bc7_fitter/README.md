# Bounded managed BC7 block fitter

Status: **PROPOSED**, independent production review and committed-export proof pending. This owned .NET9 program returns native modes4/5 block candidates. It cannot write page DDSs or modify art/game files. It supplements the unchanged frozen Python codec; its min/max/texel-pair seeds and closed-form solve are a different search, with no claim of NumPy SVD/lstsq candidate equality or exhaustive fitting.

The input/output protocol is in [INTERFACE.md](INTERFACE.md). Source input is exactly native-row RGBA8, with original paired colour alpha for masks. Three configurations are the primary search and twelve an explicit escalation. Only1x1,6x8 and12x8 budgets are accepted. Source alpha64/clear/opaque rules, colour alpha128 ranking and original weighting policy are unchanged; all existing full-frame/corpus preservation gates remain mandatory.

The fitter ranks quantized extrema and active original texel-pair endpoints against exact integer palettes. Each bounded seed gets a weighted2x2 endpoint solve. A well-conditioned determinant is solved directly; single-endpoint systems solve that endpoint; other singular systems retain endpoints. Endpoints are quantized to the nearest expanded legal byte (lower endpoint wins a distance tie), then coordinate refinement tests exact palettes. Best stream endpoints combine, canonical anchors swap endpoint/index direction when needed, and standard rotation/selector packing produces16 bytes. Returned candidates include independently inspectable decoded native bytes, weighted error and hard-alpha/classification counts.

Builds use SDK9.0.311, target net9.0 and run on pinned9.0.13. The build wrapper hashes all source files, SDK compiler/MSBuild inputs, target reference files, host/runtime closure and resulting binaries before/end. It disables ambient Directory.Build.props/targets, has no NuGet dependencies and writes only a fresh private output. Fitting explicitly requires `DOTNET_TieredCompilation=0`; its policy is reported in the header, with first method JIT time included in the fitting timer. The caller must retain the exact build receipt and binary hash.

```text
python -B build.py --source <absolute-exported-source-directory>
  --root <absolute-private-workspace> --out <fresh-private-build-directory>
python -B controls.py --source <same-exported-source-directory>
  --root <absolute-private-workspace> --repo <absolute-original-repository>
  --out <fresh-private-controls> --binary <built-FastBc7Fitter.dll>
  --binary-sha256 <exact-build-receipt-hash>
```

The worker's `fit`, `pack` and `decode` operations refuse malformed/unknown/duplicate fields, wrong role/shape/order, absent or inappropriate paired alpha, unsupported budgets/configurations, duplicate identities, missing/trailing records, paths escaping through raw `..` or reparse ancestry, existing outputs and input/binary churn. The Python wrapper additionally verifies input/output identity order, completion footer, schema/runtime/JIT policy and byte hashes. Failures retain partial private evidence and cannot emit a completed success footer.

Working-source controls have passed104,246 checks against90 actual mask records (2,885 candidate payloads),1,993 actual colour records (19,111 payloads), manufactured twelve configurations/four anchors, payload corruptions, deterministic fresh processes, hard-alpha/weighted-objective metadata, protocol refusals and actual Windows junction/dangling-junction cases. Every legacy and new fitted payload is decoded independently by Pillow and the frozen Python codec. Exact original2,083 tiny blocks were fitted; no page, full frame or native shader was generated or accepted.

Performance is close to the1ms/block target and varies with this shared machine. A final guarded build's2,083-block run measured1.064ms/block; its same-input repeat measured0.918ms/block with byte-identical candidate records. An earlier optimized-first-JIT build measured0.731ms/block. These are sums of worker fitting intervals, including first JIT, excluding build/process startup and JSON IO. They are not game startup/memory measurements and do not guarantee a scheduling-independent1ms bound. Prior prototype/timing/control results are retained under `_work/bc7-dds-20261012/fast-fitter-private`.

Before production: independently review the complete source and protocol, commit exact owned files, export source, rebuild and run controls once against that exact export, pin the actual binary/source/runtime/input/output closures, then run the separately reviewed native block-repair and unchanged complete frame/mask/pair/standing/corpus proofs. A fast block search alone proves neither faithful sprites nor team colours.

## Colour-only adjacent alpha alternatives

The worker preserves every original fitted candidate and uses only remaining slots below its existing budget-derived candidate cap for deterministic adjacent scalar-index alternatives. The cap is min(108, configurationCount * min(starts,3)^2), so the canonical three-config1/1, three-config6/8 and twelve-config12/8 budgets retain their existing3/27/108 bounds. Configuration count and starts are read from the actual request; they are not coupled to a stage label. Only colour, mode4, rotation0 parents participate. Each alternative changes exactly one legal scalar-alpha index by one step at a non-anchor texel whose original alpha is1..254; sourceA0/255 texels, RGB, endpoints and every other texel remain unchanged. Existing sourceA>=224 opaque and clear/hard-alpha rules still apply. Masks, modes5, rotated modes and anchor indices receive no alternatives.

Alternatives are decoded again and must pass the original hard-alpha rules. Original-weight objective, fit penalties and classification facts are recomputed from the actual decoded bytes. Duplicate payloads are removed; the existing hard-alpha/classification/objective/payload ordering selects only spare slots and orders the complete result. A full original108-member pool receives no alternatives, and no original member is truncated. No cached-normal input, pixel transformation or complete-page/pair acceptance is introduced. The six original-white regression inputs and focused controls require actual committed-export execution; source preparation alone proves no quality correction.
