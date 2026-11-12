# Private mirror publication preflight regression

Source correction qualified on 2026-11-12; no remote publication or game change.

The old publisher uploaded LFS before checking main ancestry and left other
head/tag/provenance conflicts to the later push. The production publisher now
checks every intended ref first. Existing branches must fast-forward; annotated
tags must keep the exact tag object, including its annotation. A missing old
branch object refuses without fetch because preparation contains complete target
history. Ordinary pushes preserve unrelated refs and still handle concurrent
changes; this is not a remote lock or an atomic multi-ref transaction.

## Actual qualification

The same seven test bodies called the historical and candidate production
`publish` entry points. They used real tiny local Git commit and annotated-tag
objects. Remote/API snapshots, LFS upload and pushes were explicit doubles;
these tests performed no network operation or upload.

- Historical source SHA256 `24abe47231c89185c3e09be4f3b43b714c5ab1bd9f10ca7327d25d23ee001616`:
  five raw CalledProcessError errors, one assertion failure and one passing
  unrelated-ref preservation case. All six failed cases observed LFS before the
  first remote snapshot; raw failures were retained.
- Candidate working-source SHA256 `a6529e2c22ab6b66033732be909b6aae382ae96059a9a56070b2e5cf57e4b8a8`:
  seven tests passed. Cases covered main/secondary/provenance divergence,
  changed annotation with an equal peeled commit, missing branch objects,
  valid/new/equal refs and idempotence, and a concurrent unrelated ref.
- Root bounded qualification took 29.032 seconds, peak process commitment
  23,011,328 bytes and peak Job commitment 46,665,728 bytes; PATH unchanged.

The first private fixture accidentally shadowed unittest.TestCase.run with a
subprocess shim. It stopped before executing cases. Its failed receipt was
preserved; renaming the shim was the only fixture correction before the above
successful run. No historical outcome was relabelled as a passing candidate.

The maintained regression is [test_gitlab_mirror_preflight.py](test_gitlab_mirror_preflight.py):
`python -I -B tools/test_gitlab_mirror_preflight.py` from the repository root.
Raw RED/GREEN outputs and input hashes are retained in the private engineering
record `mirror-preflight-redgreen-v2-20261112`, not published source assets.

## Remaining publication gates

Ref validation is separate from storage capacity, LFS/content verification and
restoration. Existing main milestone selection assumes a first-parent remote
tip; the admitted publisher must establish that before upload. A later concurrent
intended-ref change can still refuse after an LFS upload or valid milestone.

The fresh e99e1af9 preparation completed with 75 LFS objects but was NOT published:
its historical conversion-prefix check found changed generated .gitattributes
and cascading commit IDs. The failed evidence and old verified remote remain
untouched. This preflight correction does not repair that separate conversion
problem or authorize tag replacement, force-push, paid storage or a public release.
