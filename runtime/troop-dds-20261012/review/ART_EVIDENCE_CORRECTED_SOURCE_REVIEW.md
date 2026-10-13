# Independent corrected ArtEvidence source review

Result: PASS for the exact corrected helper/check/gate source freeze and declared managed boundaries. The delayed registry defect is reproduced against the preserved original helper and resolved by the corrected candidate. This is not provider integration, proof of a real SE-ready callsite, native pixels/frame output, startup/memory evidence or author acceptance. No helper/provider production source was edited by this review.

## Exact subject and independent replay

| Source | SHA256 |
| --- | --- |
| `ArtEvidence.cs` | `18610af64b03683d9b759b4eec2b2b84bed01ca9811058aa5809f2d4b36478a4` |
| Unchanged `DdsTexture.cs` | `4b7efa155712fb7d0a7fa9803a9e0f57fc0bb5ed1348842802ba8daf35709dc1` |
| Unchanged `Helpers.csproj` | `20d90635e942c5df38ec10896f1bffc319814f3daf8d36eeea09a1af6ae67164` |
| `ART_EVIDENCE.md` | `542d357da27e370571372adbbc5bbbae354a8b2dda16c7ffd22610f414e13633` |
| Actual executed source runner | `afb2d6a7c39c221ccad2e8630c6756de2db827feb311e3b288af62cb2a4b620b` |
| Strict/default and explicit-partial art gate | `5a8c4052f060e76a3a1f678e8ca8af06e3781e3a231b9335ea163638ecc38ec0` |

The implementer freeze receipt is `review/loader/art-evidence-corrected-2/receipt.json`, SHA `4ab8887ecfc1e69b4d282422e02dd007719f852dbc5eeb05879247bf003bb27e`. All 24 recorded source/dependency identities were independently checked against it before replay. The exact requested runner executed with bytecode writes disabled in a fresh private output, froze all 17 source inputs before compilation/import and verified original and copied hashes after execution. All 24 inputs remained equal to the implementer freeze before/end. Six compiled/executed module identities are bound; test reset seams are absent from the actual linked helper.

Independent receipt `review/loader/art-evidence-core-corrected-1/receipt.json` SHA is `277587409bfccb6a39306ac913b2b1cd922fe21b642be408d8784879bf21e262`. It records 59 plugin and 49 library managed controls, 20 full-policy and 16 partial-policy controls per provider, five plugin Summary-policy controls, and 160 captured public-API metadata checks. Actual linked helper SHA is `f3662a3a863260f1d257404cba4155415e06326ca51bba2da8c0ea13433ca151`.

BepInEx/SHCDESE/Unity references are compiled and inspected for captured public signatures only. Clock, logger, configuration, SE/time and texture behavior is executed through explicitly named managed doubles. No captured game assembly or native engine API, Unity upload/GPU, real page allocation, provider body, game process or installed file was executed or changed.

## Preserved original RED and corrected GREEN

The same `DelayedRegistryChecks.cs` source SHA `79650052d6e2be034c9c54b69833d8282c50e348bb57da17305b155aed38e0a0` sets one registered public Info record with no Instance, calls Bootstrap(false), then assigns Instance and calls Bootstrap(true).

- Preserved original helper `fe9638b61ab4afad2460c750384ffe1e78a0848ed2084371ba56c502c24335d0` remains RED, exit 17; actual module SHA `f24beb0a764a6aed5b39d4b14cf82982c2a1e33934f7b6acd6824f5dc7b69679`.
- Corrected helper `18610af6…` is GREEN, exit 0; actual module SHA `98b6ac2060a329e31d6c3b115d8b66c9c2a6e7c1e4e70bd646176fb5d56fc665`.

Both exact source/module identities and the one common control source are captured. Original source and prior independent late-binding review are retained. No failed history or input ordering was corrected after the fact.

## Source conclusions

DLL identity is cached independently of registry completion and is read once. Missing no-argument registry Instance is pending, without publishing a terminal incomplete session. Later registration can complete binding. `BootstrapOwner` can use the explicit public owner Info/Config context before Instance assignment; it checks exact owner assembly, reference identity of the registered Info, GUID/friendly metadata, registered DLL location and any already assigned instance. Wrong/ambiguous Info/location/owner refuses. Successful configuration/library-source binding is reused, and no duplicate plugin logger fallback or consumer-attributed library identity appears.

The preserved real-world Awake/Instance ordering finding is separate startup-source evidence. These managed controls establish helper behavior for that public-input shape; they do not establish that any original provider callsite supplies a valid owner or a true ready context. The public IsLibraryLoaded guard remains insufficient to prove initialization subscriber completion. True readiness must still be justified at the actual original caller. False context touches no GameTimeManagerAPI and produces explicit preinit unknown ticks.

Every art operation stores immutable phase, tick and UTC at its own start, before the measured monotonic interval. Buffered dispatch cannot substitute later readiness/tick/UTC. The same source controls prove preinit operations remain preinit after a later transition. Bootstrap/transition/sample-stop/summary capture their own current stamps. A successful later tick bind emits one explicit art-tick-ready transition. A ready-context tick failure remains unknown/faulted rather than being reclassified as preinit.

Diagnostics continue to own scalar strings/timestamps/counters and bounded scalar records, with no atlas bytes/Texture/page/frame fields, static native/logger bootstrap, event subscriptions, private reflection or art Console fallback. Recursive clock/tick/log paths, sink/config/clock/tick/identity failures, abandoned/out-of-order scopes, overflow and truncation remain counted and invalidate the gate. Earlier art performed without binding remains Unbound after recovery; recovery does not reset incomplete evidence. Terminal counters describe the cumulative state before the summary's own emission; its actual stamp is independently validated by the gate.

Exactly 100 ms is fast and greater than 100 ms slow. CPU upload_call still stops at the SE API return boundary, not GPU completion. Buffered child logs stay outside enclosing elapsed. Summary suppression applies only to fast successful ready detail; it never suppresses preinit, slow, failed or realization records. Full emission/operation/slow/sample/preinit accounting is reconciled by the gate, including retention past 16 and explicit sample-stop controls.

The DdsTexture source is byte-identical to the prior reviewed diagnostic candidate. Its read/hash/upload_call/upload/texture-load boundaries and existing format/dimension/filter/payload/cleanup behavior are unchanged by this correction. Its successes are not full realization claims. Future caller integration must still wrap all original Keep/capture/material/sprite/publication work and account for eager reads/hashes outside this helper.

## Full versus explicit partial policy

Default `full` remains strict: any preinit/unknown tick refuses. There is no automatic downgrade. An explicitly selected `partial-preinit` policy may preserve measured elapsed/UTC and known DLL identity for metadata/read/hash/frame-parse only. Every provider must supply the allowed preinit stages; an allowlist cannot admit upload/material/sprite/realization. Early stages cannot satisfy required ready stages or realization acceptance.

Partial evidence requires exact preinit-record/tick/operation counts, one later ready transition, known-ready terminal summary and unchanged complete diagnostic accounting. Missing/duplicate transitions, unknown ready ticks, stage relabeling, unsupported preinit stages, changed counts and claims of full/observed coverage refuse. Accepted partial output explicitly has `full_art_tick_coverage:false` and partial-preinit state. Its scoped gate PASS is not a full art coverage PASS. Full required phase/realization coverage remains specified by the independently prepared exercise contract.

## Next required evidence

No code changes are requested for this corrected source freeze. Commit/export provenance must be re-established from actual archive bytes before integration. Actual provider callsites, explicit owner arguments, safe SE readiness/phase ordering, original transaction publication and unchanged native forwarding require separate review and actual provider fixtures. Adding a public helper and passing managed doubles does not establish those seams. Current provider recipes/templates have not been integrated by this replay.

Complete corpus/current-stack and guarded release checks, original stat/profile/placement/recruit evidence, process/driver memory, startup timing, actual pixels/team colours and the author's preserved-session acceptance remain pending. No helper source/control result substitutes for them.
