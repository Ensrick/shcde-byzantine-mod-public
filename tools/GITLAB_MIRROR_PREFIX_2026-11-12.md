# Private mirror: compatible prefix repair, 2026-11-12

The dated native snapshot `e99e1af9327705efe1cfbbe20f863dd9205b6a42`
is prepared locally with its published prefix preserved. It is **not uploaded**.
Later source commits are deliberately outside this captured snapshot.

## Observed defect and correction

The maintained fresh preparation finished 4,644 commits, 72,779 original Git
objects and 75 LFS objects / 1,743,406,830 bytes, but its outer compatibility
check correctly failed. Of 1,552 historical map entries, 559 changed; none were
missing. The sole tree change in those commits was generated root
.gitattributes: five historical path rules became two. Other root entries and
subtrees were identical; changed parent IDs then cascaded. The historical helper
and recipe matched. The old Git LFS binary/environment was not pinned, so a
specific internal version/traversal cause is not established.

The independently reviewed metadata rebinder reused the complete 1,749-commit
old native closure, including 197 identity commits absent from the old CSV, and
every existing converted tag object. It rebound 2,808 later commit records while
preserving prepared descendant trees and ordered parents. Original author,
committer, message and other raw headers remain unchanged. No conversion or
payload copy was repeated. The exact old tag graph is retained; no force-push or
remote mutation occurred.

Real Git attribute resolution checked 174,872 pointer-path observations in
12,830 trees / 445,657 entries, with 507 distinct effective-attribute queries.
This covers the 75 exact canonical pointer forms in the frozen manifest, not an
arbitrary parser for extension/CRLF pointer representations. The native-object
set comparison found zero newly missing original objects; the existing recovery
pack remains sufficient locally. Fresh standalone recovery remains pending.

## Actual qualification and resources

Eight actual tiny-Git tests passed. They exercised original/identity commits,
ordered merge parents, exact annotations, missing ancestors/objects, tag
conflicts, replacement-ref refusal, real effective attributes, cache mode/blob
identity and provenance/recovery reuse. The original hardlink sandbox refusal
and a later mistaken assertion about this Git binary's symlink-attribute
semantics remain preserved. The final fixture corrected that expectation and
proved independent queries plus genuine changed-blob refusal; the production
core stayed unchanged.

The actual metadata repair took 207.125 seconds with one CPU, BelowNormal,
1 GiB process / 2 GiB Job caps. Peak process commitment was 192,663,552 bytes;
Job commitment 224,436,224 bytes. Physical availability stayed at least
12,609,077,248 bytes. PATH and source/baseline/preparation ref bookends matched.
These are local metadata measurements, not rendering or game-performance results.

- Repaired converted main: `ed314c570c2dd267f3c561fe7b838f042f7aa4a2`.
- Local provenance: `ec6b9a9d34291d6d3c3fcb949a643108e302db51`.
- Actual repair receipt SHA256: `f9fe1aeb8b4bf438f89e9c72c5c09af669e589eaf85d38bb74eb4a546e788b50`.
- Eight-case receipt SHA256: `a22b54728085b87834167e6388aba6b3da20357466d264518f5e1fb456afc8d9`.
- Qualified private core SHA256: `f8b59a8a60bdd8558280678f3023003609a3dde8deef4ef4893b3f301d149cef`.

## Preserve the dependency stores

The repaired local store is
`_work/gitlab-mirror/2026-11-12-e99e1af9-prefix-rebind1`.
It uses Git object alternates and a local LFS storage reference. **Keep all of:**

- `_work/gitlab-mirror/2026-10-07-final` and its original verified records;
- `_work/gitlab-mirror/2026-11-12-e99e1af9-prepare1`, including its LFS cache;
- the native repository's Git object store;
- the repaired store and its plan, maps, provenance and result.

The earlier preparation's failed prefix check does not make its now-reused
payload/object store disposable. No standalone local backup claim follows from
an alternate-backed store. Do not remove dependencies while cleaning previews.

## Remaining publication gates

The remote remains the older verified snapshot. Measure compressed incremental
upload and verify actual project/account capacity first. Preserve exact
all-ref/first-parent checks before any LFS upload, ordinary no-force publication
and ref readback. Then verify fresh remote content/LFS and standalone original-ID
recovery. A separate explicit snapshot must include later committed fixes;
uncommitted work is excluded. The currently qualified private repair is a dated
engineering operation, not a new general-purpose maintained CLI or completion
of remote backup. No billing change, game installation or art acceptance occurs.
