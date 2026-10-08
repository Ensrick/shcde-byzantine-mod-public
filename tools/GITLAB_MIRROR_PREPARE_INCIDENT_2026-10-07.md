# Fresh GitLab mirror preparation regression

Status: VERIFIED; fresh preparation, publication and native-tag recovery passed. This reopens the reusable
update-workflow portion of the source-backup work; the dated initial publication
receipt remains valid. Author's task: "Well fix that gap". No game operation is
part of this incident. Review: self-audit by Sol (ChatGPT Codex), 2026-10-07.

## Observed failures and retained baseline

Failed committed baseline: `4cfaf9a0`. Running the documented `--prepare` entry
point in a fresh ignored directory returned exit 1 before Git initialization:
`ValueError: stdout argument not allowed, it will be overridden.` The helper
already uses `subprocess.check_output`, which reserves stdout. Removing the
redundant `stdout` argument exposed a second exit-1 failure during the first
isolated `update-ref`: Git could not find the alternate object directory. The
Windows text writer had appended CRLF; Git treated CR as part of that path.
Both are reproduced code defects, not authentication failures.

A third P1 finding came from comparing captured native refs with the initial
adopted plan: seven native annotated tag objects had been inferred as peeled
converted commits. Initial source branches/model data remained recoverable,
but that receipt did not prove preservation of native tag annotations. Its
object count mixed native objects and converted early tag histories. Preserve
the initial receipt as historical evidence; a corrected receipt must supersede
its native-tag coverage claim. Fresh preparation captures native refs before
migration. Adoption now refuses to guess refs when that pre-migration capture
is missing.

Failed preparations are preserved under
`_work/gitlab-mirror/2026-10-07-prepare-red` and
`_work/gitlab-mirror/2026-10-07-prepare-green`. These contain the captured source
refs and, for the second attempt, the erroneous alternates file. The failure
outputs are retained in this chat and summarized here without personal paths.
No source refs, upstream, working files or index were mutated by preparation.

The earlier backup had used `--adopt-prepared` with a Git-created shared clone.
That path bypassed these two initialization steps. Its successful publication,
fresh remote LFS download and standalone recovery did not test fresh preparation.

## Narrow correction and acceptance matrix

Remove the redundant stdout argument and write the alternate path as UTF-8 bytes
ending in LF. Git operations remain confined to the isolated bare repository.

| Condition | Required evidence |
|---|---|
| Fresh startup succeeds | Actual `--prepare` produces the complete plan and recovery branch |
| Windows object lookup works | Captured native refs resolve; migration and complete object inventory pass |
| Source refs remain native | Captured native IDs retained in provenance; no primary-history rewrite |
| Annotated tags survive recovery | All seven native tag-object IDs/types and all ten native tag refs match the captured source |
| LFS migration is repeatable | Previously published converted main is ancestor of the new converted main |
| Update works end to end | Ordinary fast-forward publication and exact remote-ref readback |
| Corrected tool is published | GitLab API bytes match the committed tool, guide, receipt and incident |
| Existing data remains recoverable | Initial 70-object fresh-download and standalone recovery evidence retained |

The production-command failures above are the baseline RED, with no mocked Git
or subprocess boundary. The candidate uses the same command, real source refs,
installed Git/LFS and authenticated private remote. Stage diagnostics report
migration start, preparation, publication milestones and verification results.

Fresh preparation has passed using 13 actual native refs, 1,668 main commits,
29,200 native objects and the same 70 LFS objects. Both native and converted
main ancestry checks passed; all converted tag tips remained identical to the
published tips. No force-push or history replacement is required.

Verification: fresh production preparation passed; native/converted main
ancestry passed; ordinary publication updated all expected refs. Seven GitLab
files match exactly and all 70 LFS files were freshly downloaded and hashed.
A standalone clone with no alternates fetched updated objects and recovery
metadata from GitLab. Baseline RED: 4,448 missing native objects. GREEN:
all 29,200 native objects, 1,668 main commits, 13 exact native refs, all seven
annotated tag objects and preserved converted refs. Git fsck passed. A real
adoption call without pre-migration refs was refused before inventing refs.
The corrected receipt supersedes the original native-tag coverage claim.

The final follow-up publishes these records and the corrected committed tool;
its remote bytes/ref IDs are checked before reporting completion. Preserve
failed directories and the baseline commit. No source history rewrite, force
push, game operation, release or account-permission change is required.
