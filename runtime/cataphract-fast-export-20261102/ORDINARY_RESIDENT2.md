# Ordinary resident2 export owner

This maintainer guide covers the bounded Cataphract export pilot. Source adoption supplies an owner and lease while the existing resource-safety HOLD and release criteria remain authoritative. Adopting these files leaves the active HOLD and capture configuration unchanged.

## Scope and integration

[ordinary_resident_owner.py](ordinary_resident_owner.py) owns one explicit `--ordinary-resident2` run. [ordinary_resident_lease.py](ordinary_resident_lease.py) authenticates the parent/controller/renderer relationship. [supervise.py](supervise.py) adds optional keyword `ordinary_guardian=None`, preserving existing default and Raw constructor behavior.

The exact `cat-ordinary-resident2-scope/1` fields are `schema`, `sourceRef`, `selection`, `limits`, `owner`, `paths`, `sourcePins`, `executables` and `committedSourcePaths`. Selection is `lance_walk`, at most two phases, original-facing groups and action readback. Unknown fields, another action/window, changed hashes or different limits refuse. This pilot covers neither a complete action nor all cosmetic variants.

Ordinary descriptors, pulses and acknowledgements use distinct schemas/nonces and one-shot validation/START authorization. Consumed Native16 RawA0 authority, selectors and capture counters remain unchanged. Authenticated-file, retained-census and GPU-query helpers are reused through their existing contracts; their Raw-prefixed filenames grant no Raw capture authority.

## Ownership and lifetime

The independent parent retains the sole anonymous outer Job handle. Controller and renderer remain in that Job, with the renderer also in the existing inner Job. This role requests no inherited/duplicated Job handle or breakaway. Identity binds PID, creation time, interpreter/image evidence, exact loaded source, scope bytes, paths and argv.

Before initial acknowledgement the parent checks the complete retained roster and renderer identity/membership through its original Job. An initial absent pulse is allowed for at most two seconds without progress credit. Observed pulses authenticate and advance monotonically. Final START authorization follows capability/host checks and requires a fresh independent parent host/GPU acknowledgement immediately before publication. Validation and final authorization are one-shot.

STOP, conflict, stale telemetry, lost membership, dead parent, pressure or deadline closes the original outer Job before bounded retirement of retained processes. Existing desktop/game processes are never terminated by this owner. Ordinary conflict classification preserves legacy conflicts and recognizes the collector's SkyrimSE/Spider-Man patterns; exemptions require exact live or retained-terminal ownership proof.

## Resource contract

| Resource | Fixed scope |
|---|---|
| Inner Job / outer per-process cap | 6 GiB |
| Outer Job cap | 7.5 GiB |
| CPU / priority | Exact affinity `0x5000`, two cores, BelowNormal |
| Worker / outer deadline | 300 / 360 seconds, including cleanup |
| Initial physical / commit headroom | At least 9 / 11.75 GiB; enclosing admission can require more |
| Live desktop physical / commit floor | 4 GiB |
| GPU admission / live free VRAM | 8192 / 2048 MiB |
| GPU query and final acknowledgement age | At most one second, measured from real query start |
| Authenticated pulse | At most two seconds |
| Allocated owned output | At most 1 GiB, including metadata and a 2 MiB final-report reserve |

The enclosing owner must budget full peak allocation; for example, `4 + 7.5 + .25` GiB exceeds the pilot's physical minimum. Existing adaptive worker pause/resume remains active. Lower floors or larger caps require a separately qualified scope.

Run, bank and scratch are fresh direct C: leaves in their declared work roots, checked by the path validator. C: retains 100 GiB plus conservative peak output; accounting charges 4 KiB data and metadata allocations. The copied child environment requires `CYCLES_CONCURRENT_STATES_FACTOR=0.25`; a different inherited value refuses. Persistent environment settings remain unchanged.

## Release engineering

1. Commit the exact qualified source and derive a fresh scope from that commit. Keep immutable bindings and default/Raw behavior. The finite-bank committed-source verifier requires its complete requested domain within 32 unique paths / 8 MiB per batch; an old reference cannot certify changed code.
2. Qualify retained native identities, nested membership and terminal cleanup separately from CPU doubles. Then establish resource fit for the intended workload; tiny allocations cannot prove production fit.
3. Satisfy existing scoped criteria through [resource_safety.py](resource_safety.py) and [work_envelope.py](work_envelope.py). The released-HOLD record must bind exact ordinary-owner pins and matching `authoritySource`, `runtimeSourceRef`, `actorSourceRef` and scope commit, plus the resident window and adaptive-policy hashes. Retain the `action_export.py` envelope: 6 GiB budget, 4 GiB resident allowance, 300 seconds, two Blender threads and Cycles allocation logging.
4. Recheck source/executable pins, storage, game/host conflicts and physical/commit/VRAM admission under the retained owner. Successful output still requires normal verification/readback and quality gates. Keep the current HOLD active while any release criterion remains unverified.

The scope source-pin list is bounded to 256 files / 64 MiB and is distinct from the smaller committed-source batch. This guide contains no executable release state. Preserve original assets, frozen recipes and approvals. Visual quality and the full under-45-minute workflow need their own measured acceptance.

## Verification and limits

Source2 passed 41 ordinary checks using production functions/AST entries with explicit Win32, GPU, peer and envelope doubles. Named negative controls cover the old ordinary-parent rejection and legacy Skyrim classification. The broader default/resident/Raw-adjacent suite passed 292 checks in 48.75 seconds on the same three products with existing negative controls. Four corrected fixtures select the nested construction block, accept/assert the ordinary clock's optional authority argument, check observable resident argv/capability, and bind the exact worker independently of registry order while retaining an AOV rejection case.

A separate tiny native experiment passed three cases (normal, inner cancellation and outer cancellation) in 1.375 seconds with 65,884,160-byte peak Job commit. It verified complete unfiltered rosters, designated identities, natural terminal/checked-close/fresh-empty evidence and close-first cancellation retirement. It touched at most 768 KiB and ran no Blender/GPU capture. This qualifies the bounded lifecycle, with no credit for 6/7.5 GiB fit, pixels, animation quality or full export time.

Portable fixtures live beside the product:

- [Lease](test_ordinary_lease.py), [owner](test_ordinary_owner.py), [Supervisor](test_ordinary_supervise.py), [conflicts](test_ordinary_conflicts.py).
- [Construction profile](test_capture_construction_profile.py), [native safety/clock](test_native_safety_qualification.py), [resident activation](test_resident_activation.py), [work envelope](test_work_envelope_integration.py).

After adoption the ordinary fixtures accept `--postimages <runtime/cataphract-fast-export-20261102>` and `--canonical-fast <same-directory>`. Use the project's bounded CPU verification process. Their documented boundary doubles and source-slice limitations remain part of the result.
