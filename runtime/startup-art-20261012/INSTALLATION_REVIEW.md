# Independent installation and record review

Result: **PASS**. The installed pair, backup identities, durable records and proposed tracking scope match the reviewed correction. Live acceptance remains pending; PERF-01 and GitHub #60 remain open.

Reviewer: `/root/deferred_art_design`, 2026-10-12. Read-only checks only; no production edit, installation, game/UI action or process control. Evidence is retained in `installed-bindings.json` in this directory.

## Installed bytes and recovery

Reviewed raw receipt `_work/startup-fix-20261012/export-0fcff847eb/install-receipts/20261012-140133.json`, SHA-256 `b6e0243a4049de4252f82c1ac3dc8f53bfe07cb3587bc0f68b2245f8feb610b4`. It names exactly the two providers and source commit `0fcff847ebb2017c5f3f4b82a70a41e8440d290b`.

Independently read the live installed files and both generic archive backups and independent outer-guard backups. All hashes match:

| Provider | Installed SHA-256 | Both baseline backup SHA-256 |
|---|---|---|
| Preview 0.1.11 | `48115a0cdb00157956f0491e84eeaa86b441f3c45c184a0afa51ac49a1d012e0` | `df67047614f6431fef92b5764ec5fcd2ad1f5578dee970dead7d15efa7067754` |
| Units 0.1.70 | `ce2c5759ca85335539785cf9a4177daa69c410572b8ad913c5b32f72f1b49eb1` | `d94b66b9a114a60b6acaba030aad1514bc77b8407fffe28c15dd748185b49734` |

The generic backups are under `BepInEx/plugins_archive/abi-migration-20261012-140133`; independent backups are under the export's `root-rollback`. The recorded rollback dry run reports exact preconditions passing for two files. No restoration was performed by this reviewer.

## Installed ABI and transaction boundary

The raw root post-install ABI JSON and durable `runtime/startup-art-20261012/INSTALLED_ABI.json` are semantically identical. Their summaries report 29 targets, zero broken assemblies, zero errors and eight warnings. All 370 SE hook patterns match the pinned native DLL. Both provider entries contain the independently measured installed candidate hashes. The root post-install log reports `PASS: 29 assemblies link against SE 2.14.1.0; 8 warnings.` The existing warning boundary is preserved; these are structural checks, not proof of live renderer callbacks.

The receipt and durable installation record both report 4,955 other plugin/config/art files preserved at the correction's transaction boundary. A first independent current inventory count matched 4,955. A later read counted 4,956 after another owner acquired the shared lock; subsequent unrelated work is not part of this installation preservation claim. I did not attempt to restore or interfere with that work.

The correction's journal records acquire at 14:00:37, verification at 14:01:55 and release at 14:01:55 local time. Another owner, `hc-support`, acquired a new lock at 14:05:04 for its own self-test. Thus the correction's lock release is verified; current lock absence is deliberately not claimed.

## Durable record consistency

`INSTALL.json` exactly preserves the reviewed plan's file, source-binding, scope and test objects. Its source commit is the reviewed export commit. Its generic-receipt hash matches the raw receipt. Its independent review hashes match both the ignored original review and durable `PROMOTION_REVIEW.md`; the durable review text is unchanged after textual newline decoding. It records post-install ABI, rollback dry-run, 4,955 preserved files and live acceptance PENDING.

The installation state explicitly distinguishes an installed candidate from author startup, memory and artwork acceptance. Coverage text states that fixture Unity/host boundaries are controlled and that live GPU/pixel/renderer/timing/physical-memory behavior is unverified. The report's installed-candidate section makes the same distinction. No claim of measured post-correction startup improvement or author visual acceptance was found.

The durable `GITHUB_INSTALL.json` records exact readback PASS for #60 in OPEN state with its original title and bug label, preserves the previous body/manual notes, identifies the reviewed source and both candidate hashes, and retains explicit author acceptance criteria. Independently checked its recorded body SHA-256. This reviews the recorded readback; it is not a second live server query by this reviewer.

## Proposed tracking scope

Reviewed the latest `_work/startup-fix-20261012/install-spec.json`, including the GitHub readback record. It names exactly five owned whole-file records: INSTALL.json, PROMOTION_REVIEW.md, INSTALLED_ABI.json, GITHUB_INSTALL.json and the PERF-01 report. Shared tracking changes comprise exactly two replacements of this owner's existing WORK_LOG claims, one new installation result row and one new PERF-01 section/row in ISSUES.md. Both old claim strings occur exactly once in HEAD, and HEAD has no existing PERF-01 issue row, so the appended section is appropriate. No unrelated claim, status or row is selected for replacement.

The replacements release the implementation claims while leaving author acceptance OPEN. The result row and issue section identify installation/testing evidence, preserve GitHub OPEN status, qualify RGBA memory as theoretical and keep live first-use/render/startup/memory acceptance pending. Their no-game/no-input/background-task statements describe this correction's own actions; they do not prohibit or take credit for another owner's later work.

No blocking record or tracking finding remains. The already installed scoped correction is verified offline; the author retains the actual game verdict.
