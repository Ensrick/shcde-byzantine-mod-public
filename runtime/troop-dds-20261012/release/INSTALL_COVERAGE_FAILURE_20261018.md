# DDS candidate coverage refusal — 2026-10-18

PERF-01 / #60 remains OPEN. This is an installer failure, before any DDS game
write or game launch. It does not change the author's previous gameplay verdict.

## Preserved failed baseline

Source `d6bd54ee386c40052f3c46006aa1e838b88b8f68` (Source N), final plan
`02f6e30579447d243cd1c1ddb5d3fa298c667310564b06616225fdbe6626b74c`,
operations `d835b0744ebb7416fa6b76fdcc40d90bde13a9efa426c84810aab48b308da4b2`.
The reviewed normal-copy stage passed its full asset checks in 3919.497 seconds.

The actual install's contained execution ended with exit 1 after 3550.418 seconds,
owned job empty and no cleanup errors. Its first full `check_assets` returned;
candidate artwork coverage then failed at `dds_coverage.py:314` calling
`transaction.check_dds`, with `Unsupported DDS format/dimension/array`.
The failing call precedes acquisition of the shared install lock, backup and all
game writes. No install receipt was created. Failed export, stage, candidate
coverage output, stdout/stderr and execution record are preserved unchanged in
the existing local `bc7-dds-20261012` evidence roots. The fresh preservation audit
at 15:46:20–15:46:37 UTC hashed all 5,007 expected live files (3,473,521,600 bytes):
all matched, with zero missing/different/unstable/unreadable files. Hash/stat
bookends and end-of-audit metadata checks passed. Receipt remained absent and
the shared lock was free. This covers the expected protected paths, not an
extra-file inventory. The audit SHA-256 is
`131f56235cf103fda4954deb779f07b5ba2b4f4c98ef37666e53294600f521f8`.
Original failure stderr is `a4f03a461672d3ff2ea050d31e918a77e045ec036369710c36f97e420e514a76`
(3440 bytes); contained execution is
`1a597bbc38c7ddb4c0d6e0073534f2ec4c8bcc72896a9d4649d94a9970db926c`
(1,934,031 bytes). Both were stable through collection; stdout is empty.

## Required behavior

| Requirement | Acceptance evidence |
|---|---|
| Install the existing 983 accepted DDS pages and five loaders; preserve sprite geometry and team colours | Exact committed plan, all existing native/quality/mask/loader gates, independent review, guarded installation |
| Canonical masks keep the authenticated R/G shader policy and valid DDS opaque alpha metadata | Actual failing header and production caller RED/GREEN; negative cases retain strict refusal |
| Ordinary colour pages and unqualified masks receive no new format permission | Production validator negatives and source review |
| Preserve unrelated installed files, settings, sounds, approvals and other agents' work | Full protected inventory before/after, exact owned operation set, shared lock and whole-install ABI |
| Do not control the desktop | Scripts and existing windowless runner only |
| Measure actual loading and memory after installation | Three sequential comparable S0 runs and S1 first-use evidence, complete restoration |
| Keep visible/gameplay acceptance separate | PERF-01 stays OPEN pending the author's verdict |

## Findings and current limits

**Observed:** candidate coverage refuses a DDS after the complete plan guard has
accepted the same conversion set. No new runtime behavior has been tested.

**Reproducible source defect, high confidence:** `DdsCoverageContext.load_bank`
does not forward the `canonical_mask` capability to `check_dds`. The validator's
default admits alpha modes 0/1; its already existing explicit canonical-mask
branch also admits opaque mode 3 for masks only. The normal asset validation
path qualifies canonical masks through `canonical_mask_reader` and forwards
that capability. The candidate coverage adapter loses it. Independent actual
function-body reproduction passed the base colour then rejected
`Vanguard/body_skirmisher/page0_m.dds`: its 4096×4016 dimensions, BC7 format 98,
Texture2D dimension 3, array size 1 and misc 0 match. Only opaque alpha mode 3 is
refused. The unchanged header and mapping row pass the actual validator with
its existing explicit canonical-mask capability. Recorded JSON/hasher/context
boundaries in this small reproduction do not prove factory issuance or an
installation. No payload compression or image corruption was observed.

**Verification gap:** existing installer fixtures replace the real coverage
factory, so passing install/rollback fixture cases did not exercise this
production adapter. The correction must add a bounded production-path regression
and record the failed source first. It must not change DDS pixels, loader code,
mask policy, art registrations, approval waivers or transaction/rollback gates.

## Candidate correction and review

The production change forwards `canonical_mask` only for mask rows already
qualified by the unchanged real factory and pinned mapping. It also adds the
bank/path/role to a validator refusal while preserving its exception cause.
The validator, factory, policy, transaction, loader inputs and artwork are
unchanged. Coverage source SHA-256 is
`7b6811b9884d1ad7434719cf6af9026df34f5acddcd1618d2f3a2bee58ba421f`;
regression source is
`3d685c7928f124a145b52d91c2af6e07a23ec3bef83d5988d84bbc115c676342`.

The same tiny actual-production-function test fails on the old adapter and
passes 11 candidate controls. It verifies exact frame projection, unchanged
default refusal, invalid mask alpha modes 2/4/5/8, colour opaque-mode refusal,
wrong roles, changed bytes, real gate refusal of an unissued context, and no
context construction after a named full-qualification failure. Synthetic DDS,
constructed rows and explicit guard stubs are nondeployable test boundaries.
The old RED and candidate GREEN receipts are respectively
`65013ec602bf8b16cb7bfba61b54acad70ed6aa69c6dfc805c75014fb2db1896` and
`7d4f220466df4e235532b6fad1729865a120adf7e0cc2bc67cefefa40e4c56c9`.

A bounded actual-corpus projection also passes all 19 Vanguard banks, 42 pairs
and 84 DDS: actual headers, 927,412,368 hashed DDS bytes and original frame
metadata, using the production method and real View/Hasher/parsers. This
constructed context is not factory/native/installation or visual acceptance.
Its receipt is `7a35412af18eb8951d2a09f01d3794541b759141a0af71435fa4bc867206cdb5`.

Root read the full diff. Independent reviewer
`/root/final_plan_independent_review` passed the full source/authority/regression
audit on 2026-10-18; review SHA-256 is
`6a3b80ab62d9ff2e9122acfd31b6c5338e6477422ab6502a1002dddb280b4bbe`.
Only the two named source files change in the fixed exported source cohort.
Unchanged conversion/cache/native proofs and BUILD5 binaries keep their original
receipts; the normal builder must generate a fresh source-bound plan and
aggregate from the new committed export. No historical receipt is relabelled.

Committed-source suite, normal stage/install validation, exact-plan review,
installation and actual after-DDS timings remain pending.
