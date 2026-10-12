# Independent residual startup installation audit — 2026-10-12

Result: **PASS**

Reviewer: `/root/garrison_promotion_20261012`; scoped tracking review by `/root/garrison_promotion_20261012/bindings`. This is a focused read-only installation/record audit. Production builds, behavioral tests, game execution and installers were not repeated.

## Exact committed pair and installation evidence

Source commit: `a5a3501681da3e504773a023f84a5ac6aa5f96fc`.

- ByzantinePreview plugin0.1.12: `4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73`; replaces0.1.11 `48115a0cdb00157956f0491e84eeaa86b441f3c45c184a0afa51ac49a1d012e0`.
- ByzantineUnits plugin0.1.71: `178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec`; replaces0.1.70 `ce2c5759ca85335539785cf9a4177daa69c410572b8ad913c5b32f72f1b49eb1`.
- Plan SHA256: `96126faae23f029ec7091be79e7a105f5844de9f00fffb78e756324ca2863af7`.
- Raw receipt: `_work/startup-followup-20261012/export-a5a3501681/install-receipts/20261012-155910.json`, SHA256 `af6d15edaa1ec428aebd5155b87f8e922074cf0507db31b36132b6a6fb329c4e`.

Both live DLLs and bundle candidates physically match their declared shipping hashes. Each archived installer backup and separate outer-guard backup physically matches its exact replaced baseline. The raw receipt has exactly these two targets, no migration items, the same source/version/hash declarations, post-ABI exit0 and no game-start claim. Its portable durable summary preserves the exact raw receipt hash and all included metadata.

All25 declared source bindings match the exact committed Git blobs, Git archive exports and frozen exported bytes. All139 captured executable-stack files match their declared fingerprints; all137 non-target current live stack files still match. This includes the existing Garrison SDK. The4962 other-file preservation count agrees between raw and durable receipts; that wider plugin/config/art preservation conclusion also relies on the completed installer/outer-guard inventory comparison, rather than a recreated pre-install inventory in this audit.

## ABI, rollback, lock and durable equality

The final ABI report covers the actual installed shipping pair and reports29 assemblies, zero broken/errors, eight warnings,370/370 SE hook patterns located and79 native sites. Its eight warning Kind/Member entries exactly match the immediate pre-install and candidate-resolution warning logs. Preview's existing one native warning and Units' existing two native warnings remain recorded by the explicit native gates. Generic receipt per-file ABI checks and explicit native checks are distinct checks; their respective zero and one/two warnings were preserved correctly.

`runtime/startup-hash-20261012/INSTALLED_ABI.json` exactly equals the raw final JSON after the declared repository-path sanitization. Its portable SHA256 is `e3e2d6c86dc05033749dd378002231c6382f8c4718fef7c95f3fe0514d69a25e`; raw final ABI SHA256 is `d76344a81ab54ba43e3a3ccd7f18c210736ee3510e034834e2839fdaba4bd518`. The final quiet log omits detailed warning lines; the JSON retains them, and was used for the comparison.

All included plan/source/stack/scope/test/dependency fields in `INSTALL.json` equal their plan values after the specified `<repo>` sanitization. The crypto fixture's captured mscorlib location is the expected sanitized difference. No personal repository path remains in the durable install/ABI/review data. The raw receipt's null `seVersion` was not invented or substituted; the fresh promotion currency receipt and ABI establish supported SE2.14.1.0 at the pinned b170f163 hash.

`PROMOTION_REVIEW.md` exactly matches the independent original review at SHA256 `be4c0923c16ed239788823de0077461ed73c7fa1ec3674176849e79b52ecd029`, and pins this source, plan and both candidates. The exact two-file rollback dry run passes without performing restoration. The shared journal records outer acquire, nested two-provider installation, verified final ABI/rollback, and outer release. The install lock is absent at audit time.

## Committed rows and publication receipt

Installation record commit `55cab8fb2e` contains exactly the declared six paths: three durable runtime records, the append to `docs/issues/startup-performance-20261012/REPORT.md`, and owned rows in WORK_LOG/ISSUES. Comparing that commit with its parent confirms exact declared row replacements and insertion; no extra row or path changed. The report is append-only. All four tracking edits match current text exactly once. Garrison rows in ISSUES, WORK_LOG and PROJECT_WORK_ITEMS remain unchanged.

The local `GITHUB_INSTALL.json` publication receipt has a body whose computed SHA256 equals `18cd575feaf59be5b93007b1b3456608cf23e9af6ff25c12f2bccf332c23d8b5`; the body contains the exact intended installed update, preserves the prior failed author verdict, records sourcea5a3501681, #60 OPEN and live acceptance PENDING. It records exact remote readback/preservation and the bug label. This audit checked the saved receipt; it did not issue another remote request.

## Acceptance and limits

PERF-01/#60 remains OPEN. The prior .11/.70 failed live verdict is retained. The installed correction's full launch/usable-menu timing, physical memory, first-demand renderer/GPU/artwork behavior and author acceptance remain pending. The210 exact-Mono hash and production fixture results are preserved evidence; they do not establish live startup improvement. Demand/render callbacks remain outside those offline fixtures.

This audit wrote only ignored review evidence. No production/Garrison edits, commits, build/test reruns, installer/rollback execution, game launch/attachment/input, desktop use or task termination occurred. No discrepancy or blocker found.

Machine-readable supporting checks: `EVIDENCE_REVIEW.json`, `TRACKING_REVIEW.json`, `GITHUB_RECEIPT_REVIEW.json`.

Original independent review SHA-256: `905e2ba5f1bfff0ac6a1e328e3135ecd3c76f989751b4a5f84f0a43d0051de00`. Only repository-path portability substitutions were applied to this saved copy.
