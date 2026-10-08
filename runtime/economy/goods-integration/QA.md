# Issue58 candidate audit

Reviewer: Codex, October8, 2026. **Self-audit, not independent review.** No
installation or author verdict is implied by this record.

| Finding | Evidence and disposition |
| --- | --- |
| Existing market path lacks a per-map Medium rule | Audited shipped `IsTradeAvailable`; baseline fixture exposes the policy bypass. Candidate guards availability and the actual transaction entry. |
| Existing Medium stock is not a production statistic | Audited worker/batch flow. Candidate observes the registered output route, credits only completed forging, then the actual pickup bonus. Never infer output from market buys or current stock. |
| Trade restrictions must not become equipment restrictions | Native scenario command and separate production API audited. Recruitment remains usable from stored stock when trading is disabled. |
| Duplicate unload may erase final results | Actual SE unload emits Pre/Post and ModSave invokes callbacks for both. Session snapshot is idempotent; regression preserves results through both notifications and clears them before a missing-payload map. |
| Missing archive does not invoke a load callback | Actual ModSave source skips missing payloads. Candidate also handles the map/save lifecycle entry. SE archive reads on both load phases; Pre reset cannot become a permanent clear of Post-restored payload. Native/Unity composition still needs live verification. |
| Observation failure could suppress native behavior | Worker errors propagate; original output callback always runs once. Observation errors are bounded and isolated. Failed/nested worker and detach checks exercise actual production detours with native operations simulated. |
| Private contract and native-array extension risk | Exact shipped hash/signatures/thread-local field checks run before attachment. No native memory hooks/writes or custom native IDs are introduced. Changed contracts refuse attachment. |
| Partial initialization leaves hooks behind | Constructor rolls back on failure; later driver creation failure disposes hooks/subscriptions and unregisters only its own successfully registered save handler. |
| Other GUI extensions might occupy the chosen cell | Candidate checks native slot occupancy and refuses covering another control. Actual Noesis rendering/scaling/coexistence remains pending. |
| Score totals and historical records have different semantics | Candidate adds explicit current-result Medium counters; it does not modify point weights, awards, native counters or historical records. Those audit/implementation gaps remain open. |

Initial candidate compile errors (new SE enum namespace and Noesis float types)
were corrected before staging. The first CLR fixture lacked the shipped Cecil
binding; its explicit isolated test binding now resolves that environment.
These failed trials were not installed. Final source/checks build with all
warnings treated as errors. Retain final committed-export check/ABI/currency
results in the stage plan; passing mock boundaries does not prove native output,
UI placement, archive behavior or in-game acceptance.

The first deployment dry run refused an installer byte mismatch caused solely by
the checkout/export's CRLF/LF difference. No plugin was copied. Source comparison
now hashes normalized UTF-8 line endings while retaining every other character;
the changed installer is committed and staged again. Binary/dependency hashes
remain exact bytes. Preserve the first stage as failure evidence.
