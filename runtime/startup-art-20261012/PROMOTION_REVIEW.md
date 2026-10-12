# Independent exact-export review

Result: **PASS** for the scoped offline candidate and guarded two-provider promotion. No blocking finding remains. Author live acceptance remains pending.

Reviewer: `/root/deferred_art_design`, 2026-10-12. Reviewed the committed export at `_work/startup-fix-20261012/export-0fcff847eb`, rather than an earlier working-source copy. This reviewer made no production edits, builds, installs, game launches or UI actions. Independent verifier/inspection output and hash evidence were written only into this ignored review directory.

## Exact identities

Source commit: `0fcff847ebb2017c5f3f4b82a70a41e8440d290b`.

Reviewed plan SHA-256: `d4975b5b4671265aaeb7fba4b9e5a6fd1c2ea6b181baf6cb4600cd0490f775f9`.

| Provider | Original plugin attribute | Candidate plugin attribute | Independently measured candidate SHA-256 |
|---|---|---|---|
| ByzantinePreview.dll | 0.1.10 | 0.1.11 | `48115a0cdb00157956f0491e84eeaa86b441f3c45c184a0afa51ac49a1d012e0` |
| ByzantineUnits.dll | 0.1.69 | 0.1.70 | `ce2c5759ca85335539785cf9a4177daa69c410572b8ad913c5b32f72f1b49eb1` |

The preserved inputs remain Preview `df67047614f6431fef92b5764ec5fcd2ad1f5578dee970dead7d15efa7067754` and Units `d94b66b9a114a60b6acaba030aad1514bc77b8407fffe28c15dd748185b49734`. Existing assembly versions, constants and log strings are preserved; the permitted version change is the BepInPlugin attribute.

Independently verified all 25 required committed/export source bindings, including the shared ABI checker, shared migration verifier, installer, lock and dependency gate. Each exported source matches its exact committed blob after the repository's permitted textual line-ending conversion, and both recorded byte hashes match. All 134 captured executable build-stack files match the plan's SHA-256 values. The bundle contains exactly the two candidate DLLs and new-files.json; its manifest exactly matches the plan. Both helper hashes match their bound files: Preview `18a06fce63fc8eb70a2481771c7d47fc318bae1ec1e3ed95e73bfd3c93b2bea9`, Units `44b0a43c6a9baa59bd71610d0fe6ca20457835dae2d11fa11ec590297045b95d`. Independently compared both repeated deterministic outputs byte-for-byte with the candidate bundle.

## Assembly and fault-guard review

Independently ran the frozen verifier against each exact candidate and preserved input, using only the captured stack. Both passed. The reports are `independent-preview-scope.json` and `independent-units-scope.json` in this directory. Also inspected candidate IL recorded in `preview-candidate-IL.txt` and `units-candidate-IL.txt`.

Preview changes exactly five original method bodies: PreviewArtLoader.Load, FrameArt.get_Sprite, FrameArt.get_ChopMaterials, HopliteAppearanceArt.Release and the existing SpriteSwap.SetBodySpriteHook. Its other 558 original method bodies remain protected. Units changes exactly four: UnitArtLoader.Load, the two FrameArt getters and the existing UnitSprites.SetBodySpriteHook; its other 891 original method bodies remain protected. The compiled helper contributes 36/34 method bodies respectively. Original member layout/visibility/tokens, assembly references, native declarations, static initializers, resources and unrelated code match the protected originals. No new hook or deployed helper dependency is added.

The actual candidate getters call GetSprite/GetMaterials with the same FrameArt and original backing field, preserving genuinely eager legacy objects. The existing native delegate call is still the initial forwarding operation, exactly once with the seven original arguments. The IsUsable check follows final frame selection and existing coexistence checks. All incoming branches to the guarded convergence are retargeted to it. A terminal failure leaves to the existing final return from the existing try region, before ghost capture or any deferred custom renderer setter. Thus repeated failed descriptors perform no asset retry or repeated exception dispatch; the original draw route remains available.

Preview Border Rider ghost capture uses that same guarded draw method. ReleaseBorderRiderGhost reads its saved native GhostOriginal.Sprite, not a deferred FrameArt. The unchanged Hoplite/Units ghost releases likewise restore saved native objects. The original Hoplite art cleanup is now a release forwarder; its helper checks the managed deferred registry before the retained legacy getter branch. No unguarded eager traversal was found in the installed call-site inventories.

## Loader, ownership and failure contracts

The frozen adapters preserve streamed PNG/hash/header validation, original frame parsing, manifest counts, sparse slot coverage and every existing private completeness predicate. Original caller package/preflight gates remain unchanged. Stable FrameArt wrappers stay in the original arrays, including Vanguard fallback aliases. VariantArt construction remains before fallback merging, preserving the installed pre-merge idle-length snapshot.

A first demand publishes only after its colour texture, mask texture, seven materials and requested Sprite all succeed. Allocation is tracked before fallible setters/Keep/capture operations; partial failure destroys owned objects and memoizes the page fault. A later Sprite failure is terminal for that descriptor while retaining usable sibling frames. Ready resources are checked for destroyed Unity shells. Public material-array identity remains stable, but a separate ownership snapshot prevents substituted foreign materials from being destroyed.

The exact installed naming, rectangles, UV geometry, pivots, PPU including Fire Siphoner `/0.9f`, RGBA32/no-mipmap/nonreadable/Point/Clamp settings, FullRect/zero extrusion, hide/persistence flags, shader and seven chop cutoffs are retained. Actual CaptureBytes receives the exact verified bytes; SetContext(Path.GetDirectoryName(path)) immediately precedes each colour and mask capture. Page ownership uses descriptor identity; no content sharing combines distinct heraldry contexts.

ReleaseFrames uses managed state and checks owner-thread legality before destruction. Alias deduplication decrements ownership once; untouched pages cause no decode/allocation. Released wrappers retain tombstones and cannot resurrect art. The existing successful Units process lifetime is preserved. Both adapter metadata notices and core notices are bounded and nonthrowing. Core resident RGBA counters are dimension-based estimates, not physical-memory measurements.

## Recorded verification evidence

- Actual production-entry CLR fixtures: Preview 37 and Units 38 candidate checks passed, 75 total. Both baseline fixtures reproduce the eager defect with four textures, fourteen materials, three Sprites and four decodes at load. Their sole RED predicate is zero-startup allocation; behaviorPassed is true and failure is null. Both candidates load with zero Unity art allocations/decodes, then first use creates two textures, seven materials and one Sprite. Cached repeat, same-page frame, second-page identity, exact visual arguments, cleanup, hash drift, malformed table and terminal decode failure checks pass.
- Actual core source against declared Unity/Heraldry stubs: 102 checks per provider alias, 204 total, pass. They include partial allocation, capture/material/Sprite/Keep failures, wrong-thread refusal, destroyed resources, late frame failure, foreign material ownership and bounded diagnostics.
- Deliberate scope/source corruption controls: 18 Preview and 17 Units refusals pass, including draw guard, native forwarding/arguments, helper source binding, original layout/static initializer/native API/resources/references and Preview cleanup. Both deterministic repeated candidate outputs match.
- Narrow recovery: 15 offline checks pass, including full-pair and partial-pair restoration, preserved failed candidates, idempotent recovery, and refusal before either write when the second target or backup is unknown.
- All six frozen compilation logs report zero warnings and zero errors. Whole-install resolution reports 29 assemblies and eight warnings both before and with candidates; independently compared all eight warning lines and found them unchanged. Explicit native ABI checks pass for Preview's seven sites and Units' twenty sites; each finds all 370 SE patterns in the pinned CrusaderDE.dll. Preview retains one existing shared-site warning and Units two.
- The exported dependency currency report at 18:54:41 UTC records installed SE 2.14.1.0 as CURRENT against the official v2.14.1 release. Promotion reruns the gate rather than relying on this timestamp alone.

These are recorded export test results reviewed independently; this reviewer independently reran the scope verifier and hashes, not the author-owned game or fixture runs. Detailed hash evidence is in `export-bindings.json`.

## Guarded promotion review

The frozen outer guard enforces the exact two provider targets, candidate/manifest/source identities, independent exact-candidate review, unchanged baseline DLLs, closed game, no other installer and the shared install lock. Its frozen release.py invocation explicitly passes `--repo` with the real repository root. The inner command requires the complete 25-source inventory, frozen bindings, current shared tool sources matching that export, fresh scope checks, exact captured stack, current SE, resolution and explicit native ABI before delegating writes.

Both independent baseline backups are made and verified before the first provider replacement. Protected plugin/config inventory is checked before and after. The guard requires one matching receipt, independently verifies its provider backups and installed bytes, runs generic rollback dry-run and whole-install native ABI, and retains the lock throughout. If promotion fails, recovery validates both targets and both independent backups before restoring either; it refuses foreign bytes, retains known failed candidates, rechecks process guards before each atomic replacement and verifies protected inventory/native ABI afterward. The final receipt path is emitted safely for an outside-repository stage. No script starts the game or terminates background tasks.

## Acceptance boundary

This PASS permits the scoped guarded promotion; it does not certify live Unity/Mono renderer callbacks, actual pixel output, GPU upload/destruction timing, launch peak physical memory or measured startup improvement. The fixture's tracked Unity and heraldry boundaries are explicit stubs. PNG decode/upload/capture failures now occur at first use, with terminal stock/native fallback. Successfully used pages remain cached, so a scenario using every appearance can eventually approach former residency; no eviction or global memory ceiling is claimed. The author owns the startup timing, first-use/action/appearance and memory-pressure verdict. PERF-01 remains open until that acceptance.
