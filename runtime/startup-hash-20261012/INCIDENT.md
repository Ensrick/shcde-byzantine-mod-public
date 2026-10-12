# PERF-01: continued delay after demand loading

State: PROPOSED correction; original issue OPEN / FAILED live review.

The author says “It took a very long time.” Historical source
`0fcff847ebb2017c5f3f4b82a70a41e8440d290b` installed Preview 0.1.11 and Units
0.1.70. Their [captured hashes and logs](../startup-art-20261012/FOLLOWUP_CAPTURE.json)
are retained; receipts are not edited to imply acceptance.

## Behavioral contract and observations

| Requirement | Protected behavior / evidence gap |
|---|---|
| Reduce startup time and memory contention | Latest SE Awake-to-menu-link 56.901s vs177.813s; full launch and physical peak unknown |
| Preserve all required artwork | Same page/frame selection, masks, materials, scale, pivots, aliases and deferred getter behavior |
| Keep integrity validation | Every existing package inventory/digest and frame/coverage check remains; native hash output must match SHA-256 |
| Avoid temporary full-page allocations for dimensions | Header reader requests at most24 bytes; original Size/table validators remain |
| Preserve native and shared integration | Existing call forwarding, hooks, APIs, identity/lifetime, configs and dependencies remain |
| Respect testing preference | No game launch, attachment, input, task termination or support-shell modification |

The latest stable windowed session loaded the corrected versions. The former
art initialization brackets still total40.069s; the log does not assign all
that time to one method. Before the menu, the audited production paths hash
520PNG references totaling2,475,510,410 bytes in adapters plus301PNG references
totaling1,108,059,322 bytes in the Hoplite package verifier. Hoplite preflight
also reads280PNGs totaling1,035,582,826 bytes into temporary arrays solely to
extract dimensions. These are logical code-path totals, not OS IO counters or
measured simultaneous memory.

These totals use the previous installed PNG inventory and the current local
package list matching prior receipts; current installed PNGs were not freshly
rehashed by that audit. The frozen DLL caller paths are exact. The [audit
evidence](AUDIT.json) records that boundary and the separately captured Mono
identities. No inference from this inventory replaces live memory measurement.

The actual captured Unity Mono core library maps SHA256.Create to SHA256Managed.
Its classes named SHA256CryptoServiceProvider and SHA256Cng also delegate to
SHA256Managed. An isolated exact-Mono probe measures about100–104MB/s on16MiB
of memory input. Windows BCrypt hashes the same input with the same digest at
about1,672–1,813MB/s through64KiB chunks. That synthetic comparison supports a
native-provider candidate; it does not establish live startup savings.

## Production path and why the previous tests missed this

Demand loading removed eager PNG decode, Unity textures/materials and bulk
Sprite creation. The original Hoplite package VerifyHashes and Preflight still
run before the demand adapter. The adapter streams every PNG for integrity and
creates stable metadata wrappers. Thus preserving those callers also preserved
their unnecessary full-file dimension reads and managed-hash cost.

The prior actual-CLR fixture verified allocation, selection and validation
using tiny controlled files; it did not profile real-size asset inputs under
the game's Mono hashing implementation. The next regression must use actual
captured module bodies and report byte-read behavior and digest equivalence,
with the failed baseline observed before testing the candidate.

## Proposed correction and remaining gates

Replace only the two PNG ReadAllBytes operands in Hoplite Preflight with the
24-byte reader. Replace only enumerated startup/art SHA256.Create operands with
the tested native-backed factory. Preserve all checks, errors, metadata and
unrelated methods; add only fixed BCrypt declarations to the plugin assembly.
The helper must clean partial native initialization, support ComputeHash's
Initialize/reuse/disposal contract and fail closed after a native update/final
error. Initialization fallback must be bounded and observable.

The source-level regression executes the real helper under the exact captured
Mono/core libraries with real Windows BCrypt. Its final 210 checks include
vectors, chunking, reuse, input offsets, cleanup, native initialization fallback,
late update/final errors and four reset-failure cases. The latter cover
CreateHash/DestroyHash failure both during ComputeHash's automatic post-digest
reset and during explicit reset after partial input; retries do not silently
replay or fall back. The final source-fixture stream median is about 71 MB/s
for the original provider and 1,234 MB/s for the native provider in this run.
These synthetic CPU rates are not a measured game startup prediction.

The production-module fixtures execute actual Preview preflight/package checks
and Units public manifest/hash methods. Preview baseline observes the full-read
failure; candidate reads 48 logical bytes across two PNGs instead of 2,097,399.
Other demand/art factory substitutions have structural proof, not executed
Unity renderer/coexistence proof. The transform preserves 595 Preview and
926 Units original method bodies, changing only eight operands across seven
methods and adding the reviewed helper with seven fixed BCrypt signatures.

The first complete-stage check failed before any production fixture methods
ran: the .NET fixture resolver tried to load the captured Mono mscorlib as its
own platform library. Preserve that failed stage. The fixture must explicitly
use host platform libraries; captured Mono files stay pinned and its exact
runtime is tested separately for the hash helper. This is a fixture setup
correction, not a relaxation of the dependency pins or production checks.

The candidate is not installed. Exact source bindings, deterministic output,
production RED/GREEN, native-crypto vectors/lifecycle/error checks under captured
Mono, mutation controls, independent review, current dependencies, whole/candidate
native ABI, guarded backups/rollback and post-write ABI remain required.

Keep the issue OPEN through the author's actual full-startup/memory and required
rendering verdict. Synthetic throughput and source checks cannot close it.
