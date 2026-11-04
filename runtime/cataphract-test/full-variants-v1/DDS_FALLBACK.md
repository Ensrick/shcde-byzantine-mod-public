# Full-pool DDS fallback

State: **offline verified source candidate; uninstalled** (2026-11-04).

The previous 0.2 candidate compiled `ArtBank` without `CAT_DDS` and selected
`art` explicitly. That would restore the PNG fallback even when the accepted
first-test DDS bank was installed. Source `5e13185b88f740fe70b4946faaf794c1ca1592ca`
reuses the qualified 0.1.1 loader route:

- `Awake` resolves one typed root and bootstraps the existing DDS evidence owner.
- The same immutable root/format selection reaches `Begin` and the format-pinned
  `ArtBank` constructor. A present corrupt marker or a changed selected format
  fails closed; an unmarked staging directory retains the legacy selection.
- The existing sparse counters include fallback DDS loads and residency.
- The project and committed-source builder include `CatDdsBank` and the five
  unchanged qualified helpers. `ArtBank`, `CatDdsBank` and all five helpers are
  byte-identical to qualified source `23010213592674f1af108d102e726c2bbe78bfef`.

The factorized HDR color/team/depth CLY and shadow CSH component formats,
compositor and full-pool sprite uploads are unchanged. DDS fallback compatibility
does not establish a native compressed format for those full-pool components.

## Verification

Committed gate source `483b5538977b8aaba521896bf093f36eca685521` was exported and
qualified under `_work/cataphract-full-variants-20261028/runtime_checks_5`.
The actual net481 plugin and two managed projects built with zero warnings and
errors. The candidate DLL SHA-256 is
`3f088d02dbbb5bfd98016dfcecc96a65f024f76c9ff66d9f2aef58fe666a1d27`.

The existing loader fixture passed 278 checks across root selection, marker
races, lazy pages, LRU, cleanup and the small DDS byte reader/hash with a
controlled Unity boundary. The compiled 0.2 entrypoint separately passed 294
metadata checks, including eight broken-wiring refusals, alongside 639 existing
clock/metadata checks. The same gate rejects the preserved old full-pool DLL
specifically because its compiled DDS loader is missing. Existing state, codec,
log and release guards also passed.

The fresh official release gate found installed SE 2.14.3 current. Candidate
ABI checked one assembly with zero errors/warnings and located all 370 SE byte
patterns. Qualification and loader checks exited naturally under a 1 GiB Job
and 4 GiB host reserves, with peak Job commit of 253,968,384 and 198,258,688 bytes
respectively. These are Job commit measurements, not working-set benchmarks.
The initial restricted-process-scope refusal is preserved; the guard was kept
and subsequent checks used the reviewed host execution route.

The production-author pin self-audit is
`_work/cataphract-fast-export-20261102/fallback-dds/CLOSED_SELF_AUDIT.json`,
SHA-256 `5962a40472f783217bc616ef303c9ca8c8c5d8e1703eab4028ce13f8b296413a`.
It rehashed all 64 source exports, output files and 243 installed dependency
DLLs. `packed_layer_regression` independently reviewed the production source
and closed results. No installed game files or persistent environment values
changed, and no game, Unity or GPU execution was performed.

## Promotion limits

A complete real bank, full-pool rendering, native startup/graphics and author
acceptance remain pending. This work does not measure game loading time or
establish the fresh-unit 45-minute target.

Before packaging against changed Units bytes, the release route must also
qualify/rebind the selected `art_dds/units.sha256` metadata through the qualified
DDS route. The current full-pool packager only rebinds the legacy `art` metadata.
No package or installation was attempted here.
