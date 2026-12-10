# Private source mirror: GitLab and GitHub

Private project: [ensrick7/shcde-byzantine-mod](https://gitlab.com/ensrick7/shcde-byzantine-mod).
Private second copy (since 2026-12-10): [Ensrick/shcde-byzantine-mod](https://github.com/Ensrick/shcde-byzantine-mod),
fed from the same prepared mirror so every commit, tag and provenance ID is identical on both
hosts; see [Two hosts](#two-hosts-from-one-prepared-mirror). If one host is lost, the other holds
the same history and the recovery tool works against either.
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
already authenticated `glab` (and `gh` for the GitHub copy) available. For a
routine update of both hosts use `--refresh` ([Two hosts](#two-hosts-from-one-prepared-mirror)).
A first conversion uses a fresh preparation directory:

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

Nested `.gitattributes` changes (2026-12-10): many review folders pin their
own line endings. Append replays a nested attributes file byte-exact when its
content carries no LFS directive and the converted parent still holds the native
entry at that path; the per-commit audit then rechecks every held pointer.
The root `.gitattributes` and any `.lfsconfig` still refuse.

## Two hosts from one prepared mirror

The private GitHub repository receives exactly the refs and LFS objects GitLab
receives, from the same prepared directory, so commit IDs match. Its remote and
credential helper (`gh auth git-credential`) are configured only inside the
prepared mirror. The shared checkout keeps only its `gitlab` remote, and the
native main branch keeps no upstream.

One command refreshes both hosts:

```powershell
py -3 tools/gitlab_mirror.py --refresh _work/gitlab-mirror/<date>-refresh --baseline _work/gitlab-mirror/<last published directory> --agent "<session>"
```

1. Freezes the committed heads and tags in `<dir>-source.git`, a bare ref-only
   snapshot that borrows the native objects. Other sessions keep committing and
   staging; the append bookends the snapshot, not the live refs and index.
2. Appends onto the baseline (same rules as above), then consolidates: packs
   every converted object the native store lacks into the new mirror and links
   only the native store. Each append used to borrow its baseline, and Git stops
   following alternates nested deeper than five levels; the 2026-11-30 chain had
   reached that depth. A consolidated directory depends only on the native
   object store and the LFS storage named by its `lfs.storage`.
3. For each host in `--hosts` (default `gitlab,github`): private-project check,
   ref preflight, first-parent check, capacity preflight, LFS upload of exactly
   the plan's object IDs (`git lfs push --object-id`; `--all` rescanned all
   history once per ref and took over 20 minutes for 110 refs), ordinary
   fast-forward pushes chunked at 1.5 GiB of uncompressed objects (main first,
   along first-parent history; other heads batched; tags last), then ref readback.
   `--with-content` adds `--verify-content` per host, which downloads every LFS
   object again (GitHub counts that against its monthly LFS bandwidth).

A host refused for capacity is skipped, the others still publish, and the
command exits non-zero naming the host and its numbers. Single steps take
`--host github|gitlab`: `--publish`, `--verify`, `--verify-content`; manual
appends take `--snapshot`, and `--consolidate <dir>` consolidates one directory.
The next baseline is the newest directory that published and verified.

Capacity rules the preflight applies before any upload:

- GitLab Free: 10 GiB per project for repository plus LFS; above it the project
  turns read-only until storage is bought. The preflight adds the uncompressed
  size of every object GitLab lacks (an upper bound of the push) and the new LFS
  bytes to current usage, and refuses above the limit plus spare purchased storage.
- GitHub Free: repository size is not enforced (10 GB recommended on-disk
  maximum); each push is limited to 2 GB; LFS has 10 GiB storage and 10 GiB
  download bandwidth per month for the whole account. Over the LFS quota without
  a payment method, uploads are blocked rather than billed.

Status 2026-12-10 ([receipt](SOURCE_MIRROR_RECEIPT_2026-12-10.json)): GitHub holds
the full converted history of native `51192f1d` (110 refs, converted main
`5911f524`, provenance `2fc6b50e`), all refs equal to the prepared mirror, seven
files byte-exact and all 75 LFS objects (1,743,406,830 bytes, including the
eight former over-100 MiB models) freshly downloaded and hashed. Pushed Git data
measured 9.66 GiB compressed, just under GitHub's 10 GB recommendation and
growing. GitLab is unchanged at the 2026-10-07 snapshot: every GitLab tag is
identical on GitHub and its branch tips are ancestors of GitHub's. Bringing
GitLab current needs about 12.1 GB against its 10 GiB Free limit (5.78 GB used +
5.21 GiB compressed increment + 0.75 GB new LFS), so the capacity preflight
refuses it; a purchased storage pack is the author's decision.

Later on 2026-12-10 ([receipt](SOURCE_MIRROR_RECEIPT_2026-12-10-worktree.json)):
GitHub moved to native `63fc97ca` (5 more commits, including the economy commit
`3fda6358`; converted main `24f143f1`, provenance `2dbeec05`, 110 refs verified)
and received the first `backup/worktree-20261210`.

Current baseline: whatever `_work/gitlab-mirror/LATEST_PREPARED.json` names (every
refresh that published writes it; the nightly run reads it). On 2026-12-10 that
is `2026-12-10-refresh6`, appended from `2026-12-10-append5` and consolidated.
Both need only the native object store and the LFS payloads under
`2026-11-12-e99e1af9-prepare1/mirror.git/lfs`. `append5` was appended from
`2026-12-10-f56cd77e-append3-packed`, a content-identical packed copy of the
verified `2026-11-30-f56cd77e-append3` made because lookups through the six-level
alternates chain timed out (`2026-12-10-append4` keeps that failed attempt).
Older directories stay as recorded above. Frozen `<dir>-source.git` ref
snapshots (refs only, borrowing the native store) are disposable once their run
has finished; the nightly run deletes its own.

For each successful backup, keep a dated receipt with its captured native head,
converted remote head, branch/tag mappings, LFS counts and verification results.
The private repository includes the original source's historical local paths and
author metadata; it is a source backup, not an audited public release package.
New mirror scripts/receipts follow the portable-path rule.

## Uncommitted work: dated worktree branches (2026-12-10)

The author asked that all local changes reach both hosts, committed or not.
`--refresh` therefore also publishes `backup/worktree-YYYYMMDD` (skip it with
`--no-worktree-backup`): one commit on top of converted main holding the
checkout's uncommitted state. It is a backup of other sessions' unreviewed work,
never merged into main. Nothing in the checkout is written: the capture copies
the real index into `_work/gitlab-mirror/worktree-backups.git/capture.index`,
hashes working files into that isolated store (alternates to the native
objects), and reads HEAD; the checkout's index, HEAD, refs, working files and
object store stay as they were (regression-tested).

1. Capture, before the ref freeze: HEAD plus every staged change plus tracked
   working changes and deletions plus the untracked, non-ignored files the
   policy admits. Left out and listed, with size and reason, in
   `.worktree-backup/excluded.jsonl`: renders, Blender scenes, numeric caches
   and compiled binaries (`BACKUP_SKIP_SUFFIXES` in the script), untracked files
   of 25 MiB or more, nested repositories, and changes to the root
   `.gitattributes`, `.lfsconfig` or a nested `.gitattributes` naming LFS. A
   capture above 3 GiB of new bytes is refused whole, never truncated.
2. Conversion replays the native HEAD-to-capture diff over HEAD's converted
   commit, exactly as append replays commits: LFS-held paths keep their pointers
   (a working change there is listed as `lfs-path`), blobs of 100 MiB or more
   are listed, never sent raw, and the attribute audit must pass before the ref
   is created. `.worktree-backup/manifest.json` records counts, bytes, native
   HEAD, converted parent and the policy.
3. Publication goes only to hosts whose `main` already holds that parent (a host
   refused for capacity is skipped, never sent the history), as an ordinary
   create-only push. Then every ref named exactly
   `refs/heads/backup/worktree-YYYYMMDD` beyond the newest seven is deleted on
   that host and locally; no other ref is touched. One capture per date: a
   second run that day republishes the same commit.

The full working tree does not fit either free host: on 2026-12-10 it held
181.9 GB of uncommitted files, 143 GB of them in 502 files of 100 MiB or more
(mostly Varangian review `.blend` scenes, about 69 GiB after removing same-size
duplicates), against at most about 8 GiB of GitHub LFS allowance left and no
GitLab headroom. Those files stay local until the author chooses paid storage
or another backup target.

The nightly run: Scheduled Task "SHCDE Byzantine Source Backup", daily 03:30,
`pyw.exe -3 tools/nightly_source_backup.pyw` (no console; the wrapper starts one
hidden console that every git/gh/glab child inherits). It reads the last
published directory from `_work/gitlab-mirror/LATEST_PREPARED.json` (written by
every refresh that published), checks free space with the storage script, runs
`--refresh <date>-nightly`, writes `nightly-status.json` and keeps 30 logs in
`nightly-logs/`. It deletes only directories whose names contain `-nightly`,
except the current and previous baseline and anything another kept repository
borrows objects from. Pause it with an empty file `_work/gitlab-mirror/NIGHTLY_PAUSE`.
While GitLab stays over its limit every nightly run ends `partial` (GitHub
current, GitLab refused) and says so in the status file.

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
