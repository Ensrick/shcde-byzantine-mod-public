# Private GitLab source mirror

Private project: [ensrick7/shcde-byzantine-mod](https://gitlab.com/ensrick7/shcde-byzantine-mod).
The source checkout has a `gitlab` remote pointing there. GitHub's public builds
repository remains the home for tester releases and the
[published scope/work-item index](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/5).
Creating this private source backup does not publish a tester release or make
the model sources public.

The [corrected verification receipt](GITLAB_MIRROR_VERIFICATION_2026-10-07.json)
records all 13 captured native source refs, seven exact remote file comparisons,
70 fresh LFS downloads (992,435,332 bytes), and standalone recovery of 29,200
native objects/1,668 main commits, including all seven annotated tag objects.
The [initial receipt](GITLAB_MIRROR_RECEIPT_2026-10-07.json) is retained as
historical evidence; its inferred native-tag coverage and mixed object count
are superseded. See the [preparation incident](GITLAB_MIRROR_PREPARE_INCIDENT_2026-10-07.md).
Receipts describe dated committed snapshots.

## Why the mirror uses an isolated repository

The native history contains model versions above GitLab Free's
[100 MiB file limit](https://docs.gitlab.com/user/free_push_limit/), including
five versions reachable from main. Other sessions actively use native commit
IDs in their approvals and installation receipts. Rewriting this shared checkout
to introduce LFS would change those IDs and interfere with their work.

`gitlab_mirror.py` captures committed branch/tag refs, prepares a bare repository
under ignored `_work/`, and runs LFS migration **only there**. Native source refs,
index and working files stay untouched. Existing native LFS objects are copied
into the isolated cache and verified. The resulting GitLab main branch contains
the full converted history, with large model bytes stored through LFS.

The `mirror-provenance` branch preserves the native commit map, all original
object IDs, a pack of missing original Git metadata, and the mapping from
original model-blob IDs to their exact LFS bytes. This allows recovery of the
original SHA-based history in a separate clone without duplicating the entire
multi-gigabyte repository. The recovery tool verifies the hashes and complete
object inventory and creates only `refs/recovered-source/*`; it does not replace
the clone's branches or working files.

## Update the committed source backup

Run from the source repository root, with `git`, `git lfs`, Python and the
already authenticated `glab` available. Choose a fresh preparation directory:

```powershell
python tools/gitlab_mirror.py --prepare _work/gitlab-mirror/next-backup
python tools/gitlab_mirror.py --publish _work/gitlab-mirror/next-backup
python tools/gitlab_mirror.py --verify _work/gitlab-mirror/next-backup
python tools/gitlab_mirror.py --verify-content _work/gitlab-mirror/next-backup
```

Preparation is local; publishing is an explicit remote write. Do not run LFS
migration in the shared source checkout or push its native main branch directly
to GitLab. The isolated mirror carries the required LFS conversion. Do not set
the native main branch's upstream to the converted main branch.

For later committed changes, append to an already verified prepared prefix
without repeating conversion or copying its LFS cache:

```powershell
python tools/gitlab_mirror.py --append _work/gitlab-mirror/next-backup --baseline _work/gitlab-mirror/verified-backup
```

The append destination must be fresh. It borrows the baseline and native object
stores and references the baseline LFS storage; preserve those dependencies.
The old map, converted commits and annotated tags remain exact. New commit trees
replay their first-parent changes over the corresponding converted tree, retaining
parent order and raw author/message headers. The helper checks effective attributes
for every resulting known pointer and refuses unheld raw content at an LFS path.
This bounded mode refuses branch rewinds, removed old refs, unrelated roots,
changed attribute/LFS policy, new unheld LFS payloads, and new raw blobs at or above
100 MiB. Rewriting signed commits/tags or embedded merge tags also refuses rather
than silently invalidating their authentication. New commit-target tags and refs
are supported within the captured graph.

Append writes a fresh original-object inventory and recovery pack, validates the
source index and both input ref sets, then creates its private refs in one
transaction. It does not touch the source index, refs or working files and performs
no network operation. An error leaves the new owned directory for inspection;
the baseline is not a rollback target and must never be reset. Reused payloads
receive size/existence checks, not a fresh content hash. Append is not a standalone
backup or publication result: storage allowance, publication preflight, fresh
remote content/LFS verification and original-ID recovery remain separate gates.
Use a separately qualified conversion when new payload or attribute policy falls
outside this append scope.

Append keeps a 30-second timeout for ordinary Git commands and native object
inventories; only the converted-object inventory may run for up to 60 seconds.
The inventory format, 100,000-object limit and 16 MiB postcapture output check
are unchanged. Under the maintained resource owner, the 180-second operation
deadline, 1 GiB Job cap, two CPU cores, 4 GiB headroom and 512 MiB owned-output
limit remain separate bounds. A timeout preserves failure evidence; it does not
automatically retry or authorize a longer operation.

The publisher verifies the target is the expected private LFS-enabled project,
uses its own local `glab auth git-credential` helper, and preflights every intended
head, tag and provenance ref against one exact remote-ref snapshot before uploading
LFS. Existing heads must fast-forward; existing tags must retain their exact tag
object IDs, including annotations. Missing remote branch objects refuse without
fetching because preparation captured complete target histories. It then uploads
LFS and sends Git history in bounded fast-forward steps below GitLab's
[5 GiB push-request limit](https://docs.gitlab.com/user/gitlab_com/).
Other source branches/tags and the provenance branch follow. It reads back every
published ref and refuses divergence; it never force-pushes or deletes refs.
Ref preflight is a snapshot, not a lock: a concurrent intended-ref change can
still make an ordinary push refuse after LFS or earlier valid milestones. The
existing milestone algorithm requires the remote main tip on the target
first-parent chain; verify that condition before upload. Ref checks do not prove
conversion-prefix continuity or available storage. See the
[dated regression report](GITLAB_MIRROR_PREFLIGHT_2026-11-12.md).
`--verify-content` reads source/recovery files through GitLab's API and downloads
all mirrored LFS objects into a fresh independent cache, checking their size and
SHA-256. It writes a portable `remote-verification.json` inside the preparation
directory. Preserve a failed verification cache by renaming it before retrying;
the command refuses to reuse cached bytes as evidence of a fresh download.
Rerun the same publish command after an interrupted upload. Commit unfinished
work through its owners before a later backup; the mirror does not sweep up
other sessions' uncommitted or ignored files.

For each successful backup, keep a dated receipt with its captured native head,
converted remote head, branch/tag mappings, LFS counts and verification results.
The private repository includes the original source's historical local paths and
author metadata; it is a source backup, not an audited public release package.
New mirror scripts/receipts follow the portable-path rule.

## Recover native commit IDs

Clone the private project into a **separate** directory with Git LFS available.
Fetch its LFS objects and export `.gitlab-mirror` from `mirror-provenance` to a
metadata directory. The branch includes its own copy of the restoration tool.

```powershell
git clone --no-checkout https://gitlab.com/ensrick7/shcde-byzantine-mod.git _work/source-recovery
git -C _work/source-recovery archive --format=tar --output=../gitlab-metadata.tar origin/mirror-provenance
tar -xf _work/gitlab-metadata.tar -C _work/source-recovery
python tools/restore_gitlab_history.py --repository _work/source-recovery --metadata _work/source-recovery/.gitlab-mirror --fetch-lfs
```

The default remote in that clone is `origin`. The tool checks the recovery pack
SHA-256, checks every model's LFS SHA-256 and native Git blob ID, installs the
missing native object metadata, verifies the complete original-object list and
runs `git fsck`. Native heads/tags are exposed under `refs/recovered-source/`.
Original receipt/approval SHAs can then be read or archived normally. Existing
recovered refs pointing elsewhere cause refusal rather than replacement.

Verification must use a standalone clone with no source-object alternates. First
show that the converted baseline lacks the original objects, then recover them
and verify all original objects and preserved converted branches/tags. A shared
clone borrowing this checkout's objects cannot prove recovery works.

## Historical-prefix compatibility

A fresh conversion can change generated attributes and therefore historical
commit/tag IDs. Refuse publication when the old mapping changes; preserve the
old verified graph. The [dated local repair](GITLAB_MIRROR_PREFIX_2026-11-12.md)
records the exact qualified snapshot, dependency stores and remaining remote
verification. Its alternate-backed prepared store is not a standalone backup.
