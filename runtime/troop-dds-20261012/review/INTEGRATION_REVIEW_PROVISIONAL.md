# Independent provisional DDS integration review

Reviewer: Sol (ChatGPT Codex), read-only integration review subagent,
2026-10-12. Root claim: `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`.

State: **PROVISIONAL; not promotion approval.** The reviewed check-9 candidates
explicitly use a nondeployable source-only asset contract. The real conversion
mapping, committed export, final candidates, actual entrypoint regression
receipts and exact installation plan must be reviewed separately. No game,
desktop, dependency or production installation operation was performed.

## Examined candidate scope

The check-9 transform receipt SHA-256 was
`e8f4ca85c22198ab1f700f88f49cf04afd295321bd48043f43190dff59fd2df9`.
All five candidate hashes, deterministic repeat hashes, compiled helper hashes,
recipe hashes and scope hashes matched that receipt during review. The reviewer
inspected the transformer and serializer source, templates, scope and negative
control logs, and independently decompiled the candidate demand loaders,
Border Rider ArtBank, Icon Bearer attack bank and Heraldry white route.

| Provider | Approved changed original methods | Preserved methods | Candidate SHA-256 |
| --- | ---: | ---: | --- |
| Preview | 8 | 637 | `571fb4434812a31e9c10d65c8e3da016062db63f22c33e71ee4900a4b2c60a78` |
| Units | 7 | 968 | `f42e96802a21bb425b7e52426d8cb83e4634ea49951b3fc8aba959141758a9b0` |
| Border Rider Actions | 4 | 71 | `cf3658ed2471a8e15ccb9f50f8d5102e4638b247bc86446414cd6f9f4f2fd20f` |
| Icon Bearer Controller | 1 | 107 | `2a01af0292e608824dde13cbff6c134b3bbf465b0d99abd192123dac0fdefdc5` |
| Team Heraldry | 2 | 34 | `3141927608af200133771d4e5d733ef4842cf5b22c70d7feeba932bea5e22bfc` |

The explicit method/operand allowlist and exact baseline hashes refuse unrelated
body changes. Reused FastHash source must match existing metadata and IL exactly.
The verifier compares every expected method/body, original API/type/field layout,
definition tokens, managed/native references, resources, static initialization
and native hook bodies. The serializer restores original definition RIDs rather
than silently accepting Cecil's nested-type reorder. A new SE reference is
expressly allowed only for Heraldry; existing plugin dependencies acquire the
supported SE 2.14.1 minimum. Original assembly identity is retained. The captured
compile-only public copies are nondeployable and are not injected into candidates.
Final ABI checks and production activation remain distinct gates.

Candidate inspection confirms DDS paths, strict physical dimension checks and
full file-hash audit, with unchanged logical frame metadata and seven native
TeamColour material bindings. Actual Border `Get` adds the separate compressed
payload of its color and mask textures; `Trim` keeps its existing budget and
protected in-use/LRU policy. Source buffer lifetime and deferred cleanup remain
as described in `LOADER_REVIEW.md`. The eager Icon and Heraldry routes use the
same compressed factory and retain their original material/sprite/ownership
paths; none is evidence of real native pixel acceptance.

## Findings sent to owners

1. **P1: setup failure can leave the shared installation lock held.** In the
   reviewed `release/transaction.py`, the lock is acquired before creating the
   per-attempt gates directory, but that creation precedes the protected
   `try/finally`. A disk/permission/path failure there skips release. This is a
   concrete source defect, not an observed live incident. Move every operation
   after successful acquisition inside protected cleanup, tolerate an attempt
   directory that does not exist, and add a setup-failure lock-release test.
   Resolution and final exported regression evidence are pending.
2. **P2: existing Border partial-material cleanup gap.** `ArtBank.Get` creates a
   Material, sets textures/cutoff and only then registers it with `Loaded.Objects`.
   A setter exception leaves that just-created material outside outer rollback.
   The ordering predates this migration. Since this candidate changes that
   loader and promises partial-resource cleanup, register the successful
   construction before setters, with an exact IL contract and the actual
   entrypoint failure regression. Do not attribute the original defect to DDS.
   Resolution and final exported regression evidence are pending.
3. **P2 reporting: retained log terminology can misstate the new work.** Metadata
   logs still use `png_bytes` while their sum now measures DDS file bytes;
   `decodes` now counts compressed upload attempts. Relabel the bounded strings
   and keep any preserved public counter API explicitly historical. RGBA
   equivalent estimates and cumulative successful compressed uploads are not
   measured current GPU/driver/private-process memory.
4. **Informational: Icon capture failure may request destruction twice.** The
   template's catch destroys its texture after `Keep` already registered it;
   constructor rollback also visits that list entry. That is cleanup bookkeeping,
   not an ownership leak. No native failure was reproduced and two managed
   destroy requests alone do not establish a promotion blocker. Failure fixtures
   must count live ownership rather than calling the second request a leak.

## Release transaction observations and remaining gates

Apart from the setup-lock finding, the examined primitives use exact operation
sets, canonical owned roots, reparse ancestry refusal, before/after hashes,
candidate staging outside scanning paths, exact backups, Windows exclusive rename
for additions, atomic replacement, preserved withdrawn PNGs, complete protected
inventory and complete executable/native stack checks. Recovery checks known
before/after bytes and every original backup before mutation, preserving unknown
foreign files. Candidate ABI, fresh official dependency currency, whole-install
ABI and exact review bindings are separate gates. Current primitive fixtures
declare their stubbed process/lock/currency/native boundaries; they cannot prove
that the top-level guarded transaction reaches all those gates correctly.

The final mapping must prove complete converted scope, unchanged logical sprite
tables, padded physical dimensions, DDS hash registries and full encoded pixel/
team-color fidelity. Any BC7 mask exception requires an exact-source failed BC3
control, successful BC7 control, unchanged quality gates and candidate binding.
The final bundle/plan must match that complete mapping and every reviewed loader.

Preview/Units metadata and Border construction still stream-hash complete pages
at startup, preserving prior integrity behavior. Compressed GPU data can be
larger on disk than PNG source files. Consequently per-page parser timings and
GPU payload reduction do not by themselves prove faster startup: measure the
complete metadata read/hash workload as well as first-use preparation. Real
GPU/driver memory, usable-menu time, first-use stalls and all visual/gameplay
acceptance remain pending the author's controlled in-game observation.
