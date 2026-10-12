# Residual artwork verification: exact committed export review

Result: **PASS**
Source commit: `a5a3501681da3e504773a023f84a5ac6aa5f96fc`
Plan SHA-256: `96126faae23f029ec7091be79e7a105f5844de9f00fffb78e756324ca2863af7`
Preview SHA-256: `4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73`
Units SHA-256: `178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec`

This approval applies only to `_work/startup-followup-20261012/export-a5a3501681/plan.json` and its exact two-provider bundle. Read-only independent review performed no build, installation, game/UI action or production source edit. Two read-only runs of the frozen verifier wrote only this review directory's independent scope reports. Installation and author live acceptance are separate subsequent steps.

## Exact source and byte binding

Independently enumerated the committed source inventory and verified all 25 bindings: 17 scoped source files plus eight shared build/dependency/deployment sources, including the executed rollback child. Git blob hashes and archived file hashes match the plan; their textual content matches after permitted CRLF/LF conversion. Current shared executable tool sources match the frozen export. The final reviewed implementation is unchanged apart from that permitted source newline conversion. Export FastHash.cs is `f9539bae23156a5e03512438e00b82c37dad8f13bc15b912996dace7e4fe2126`; its normalized text equals the reviewed shipping implementation. Final fixture text equals the corrected `6f6c677a...` resolver snapshot after normalization.

Independently hashed both bundle DLLs, their deterministic duplicate outputs, the preserved .11/.70 inputs, all 139 captured executable stack files and the shared compiled helper. All match the plan. The helper is `0897f53df06917d3163ec64bd7004efcae1ae8333f1c191d835917a5a83189f0`. Bundle inventory is exactly the two DLLs plus new-files.json; that manifest equals the plan's two rows. Both rows bind this full commit and only the existing provider targets, with plugin versions .12/.71. The exact replacement inputs remain Preview `48115a0c...` and Units `ce2c5759...`.

## Scope, integrity and failure behavior

Independent frozen-verifier runs pass and their complete reports equal the plan scopes: Preview changes four original methods/five operands and preserves 595 others; Units changes three original methods/three operands and preserves 926 others. Exactly two Preflight PNG payload reads become HeaderOnly.Read, and six identified artwork SHA256.Create operands become FastHash.Create. All original type/member layouts, tokens, resources, reference/static-initializer metadata, native declarations/render hooks and other method bodies are preserved. Each injected method matches the compiled source. No unrelated voice/audio hash, asset, variant, cache, texture sharing, eviction, first-demand rendering, owner/heraldry context or cleanup change is included.

HeaderOnly preserves the existing Size, table, page/track completeness and package validators while returning at most the first 24 bytes. Full manifest/inventory hashes and first-demand pinned byte rechecks remain full-input hashes. The factory uses separately owned BCrypt provider/hash handles and the fixed seven reviewed Windows imports with independently enforced signatures/conventions/metadata. It falls back only during initialization before caller input; update/final/reset errors throw and latch rather than return a digest or silently replay through another provider. Exact Mono state/HashValue semantics, successful reset reuse, disposal order, partial construction cleanup and failed-close/destroy retention/retry are covered. Diagnostics are bounded and nonthrowing.

## Required export evidence

- Preview baseline: 39 checks, behaviorPassed=true, no exception; its sole expected RED is the payload-sized PNG reads. Candidate: all 39 checks pass, two 24-byte buffers/48 logical bytes and no whole-file read in the valid one-page case; multiple-page case is 96 bytes. These are returned buffers/logical reads, not physical I/O or process RAM.
- Units baseline and candidate: 15 checks each, all pass. The fixtures execute actual Preflight/Size/table/coverage/inventory or public AtlasManifest hash methods with declared real file proxies. Units current DemandLoader/DeferredArt/Flames construction is covered structurally, not executed by this fixture.
- Corrected .NET fixture resolver explicitly uses the host runtime platform inventory, reports requested/selected substitutions and observes no captured platform assembly loaded into its collectible context. Captured Mono/BCL hashes remain pinned. The failed check-1 setup report is retained and excluded from behavioral evidence.
- Exact exported shipping source executes under the pinned game Mono with real Windows BCrypt: 210 checks, all 14 required contracts pass, including failures during automatic post-digest reset and explicit partial-input reset. Known vectors, stream/incremental/reuse/state/HashValue, full real-file digest equality, early fallback, terminal late errors and handle cleanup pass. Only mscorlib and the pure hash fixture are loaded; game DLL bytes are data. The bounded 4096-byte-stream synthetic median ratio is 12.2755 and passes the >=2 gate; it is not a live startup speedup claim.
- Strict transform mutation controls reject 21 Preview and 19 Units corruptions, including source/native crypto ABI and coverage/operand defects. Same frozen inputs yield identical candidate bytes. The 51 offline promotion/recovery controls pass.
- Before and candidate-resolution whole native ABI: 29 assemblies, zero errors and the same eight warning lines. Explicit Preview/Units checks pass with their existing one/two warnings. Fresh official dependency currency is CURRENT for SE 2.14.1 with the pinned installed SHA.

## Promotion boundary and limits

The reviewed frozen outer guard requires this exact labeled source/plan/candidate approval, complete source bindings, exact bundle and manifest, stage outside the game before writes, closed game, no competing installer and the shared lock. It checks the complete captured executable stack before and after transaction boundaries and final ABI. Both independent provider backups and every rollback temporary/retained-output hazard are checked before restoring either file; recovery writes only known candidates to exact known baselines, retains failed candidates, and verifies ABI, the full stack and protected inventory. Rollback dry-run, receipt and final installed hashes remain mandatory during promotion. The running guards/shared children are bound to the export; no broad recovery or background-task termination is authorized.

No blocker found for promoting this exact pair through that guard. The plan correctly records liveAcceptance=PENDING and gameStartedOrControlled=false. The author still owns launch/input-readiness timing, memory, first-demand/renderer/GPU/artwork behavior and the live verdict. The prior .11/.70 author failure remains valid evidence; this export does not close PERF-01 or GitHub #60.
