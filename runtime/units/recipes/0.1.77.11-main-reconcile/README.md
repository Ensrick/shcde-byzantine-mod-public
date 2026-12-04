# Main reconciled with the installed Units, Preview and CataphractTest lineage (2026-12-03)

Lead-directed after framework-stack found that the installed lines existed only on side branches: main's Preview 0.1.19
still detoured 0x3BC0 (the APIShared 0.73.4 speech-hook collision fixed by 0.1.18.1's `ApiSharedVoiceRoute`), and main
lacked every installed fix since Units 0.1.77.1, Preview 0.1.18.1 and CataphractTest 0.1.1.8. Goal: no future build from
main can drop an installed fix.

Merge commit `39b94c59` on main, parents: main (`76bdda92`; prepared on `51edf8de`), Units 0.1.77.10 `a647ec09`, Preview 0.1.18.12
`1de5abb0`, CataphractTest 0.1.1.11 `d86ac3c2` (all three installed 18:07, receipt 20261203-180731). Built with plumbing
only (`git merge-tree` steps with a temporary index, `commit-tree` with the four parents, compare-and-swap `update-ref`);
only the merged paths of the shared working tree and index were refreshed. Git ancestry now records the installed lineage.

## Where each line forked and what was unique on main

| Line | Fork from main | Line-only commits | Unique on main (plugin build inputs) | Outcome on main |
|---|---|---|---|---|
| Units | `b9413082` (10-22) | 16 | 704b442ed (0.1.78, Sol: Vanguard route rows distinguish global ID, native kit, desired/crossbow delay, intent read and assignment; diagnostic only); 159501574 (0.1.79: version numbers only); c112a6c13 (#68, already on the line) | **0.1.77.11** (source candidate) = 0.1.77.10 + 704b442ed; 0.1.79 superseded |
| Preview | `40caa706` (10-22) | 14 | 159501574 (0.1.19: version numbers only; its one code change, the shared `ArtEvidence.cs` clock fields, reached the line byte-identical through Codex's 817459f3b) | **0.1.18.12 exactly**; 0.1.19 superseded |
| CataphractTest | `23010213` (11-03) | 14 | Sol's fa54d4a5a (PNG pair cleanup on a failed read, page capacity), 8ce25c614 (action literals without per-call strings), ec26a1fe0 (capped camera-diagnostic formatting), 0b51fc99c (clock retention without repeated allocation; its warm-trim part is covered by 0.1.1.11's port of 737bf99a7), 6671c9a3d (bounded diagnostic history), 2d892bddc (typed camera sample keys) | **0.1.1.12** (source candidate) = 0.1.1.11 + those six |

Shared roots (`startup-art-20261012`, `troop-dds-20261012/loader`, `shared`, `startup-hash-20261012`,
`fire-siphoner-flame`): no file changed on both sides. The line's build inputs (`DeferredArt`, `FramePhases`,
`FirstUseBudget`, `DdsTexture`, `PreviewLoader`) replace main's older copies; main's check projects and records stay.
Codex's CataphractTest 0.1.1.8 (ffd5f61ca) had copied the Units 0.1.77.6 `DdsTexture.cs` / `FirstUseBudget.cs` and added
a ready-only hand-off (`TryTakePrefetched`, `TryTakeReady`). To keep the shared loader the installed Units/Preview code,
`DdsTexture` and `DdsPrefetch` are now `partial` (no IL change) and the hand-off lives in
`runtime/cataphract-test/src/DdsReadyHandOff.cs` (CAT_DDS only; also linked by dds-checks and full-variants-v1).
CataphractTest uses only `FirstUseBudget`'s constants, `TryConsume`, `Consume` and `MaxWaitFrames`, whose meaning is
unchanged. IconBearerController, HeraldryRuntime and BorderRiderActions also compile `DdsTexture.cs`; their next builds
from main pick up the installed Units/Preview loader (all three compile).

## Resolutions

- Version files: the line's content (Units and CataphractTest renumbered). The Units line had also carried Codex's raw
  Preview half of 0a035b217; every Preview build input was forced to equal 1de5abb0.
- CataphractTest `Plugin.cs`: Sol's `ObservationKey`, `ClockRetention` pruning and `DiagnosticHistory` calls inside Codex's
  deferred-page draw path (pending action, `HasArt` skip); `ArtBank.cs`: 0.1.1.11's allocation-free trim with Sol's PNG
  cleanup; `dds-checks`: both Sol's `TrimEntry` and Codex's `WarmTrimDemand` tests; `full-variants-v1/Variants.csproj`
  (Sol's DDS build of the 0.2.0 candidate) links `FirstUseBudget.cs` and the hand-off file for the merged `CatDdsBank`.
- CHANGELOGs: main's record kept, the line's missing 0.1.18.8 / 0.1.1.8 entries added, 0.1.19 / 0.1.79 marked superseded,
  0.1.78 marked carried, new entries for 0.1.77.11 / 0.1.1.12.

## Checks on the merged tree ([`checks-output.txt`](checks-output.txt))

Builds from the merged tree: ByzantineUnits 0.1.77.11, ByzantinePreview 0.1.18.12, ByzantineCataphractTest 0.1.1.12,
IconBearerController, HeraldryRuntime, BorderRiderActions, full-variants Variants (0 errors). AbiCheck `--native` PASS
for the three plugins (pre-existing warnings only). ParityGate against the installed builds: Preview 1 difference (the
build attribute); Units 704b442ed and the version; CataphractTest Sol's six and the version. CataphractTest
`build_check.py` exit 0 x10 (including Sol's bound/observe lifecycle runs); dds-checks complete (`TrimEntry` and
`WarmTrimDemand` allocate 0); Codex's RuntimeFirstUseChecks 17/17. UnitsChecks `--identities-only` (16 + 5),
`--vanguard-route-logs-only` (18), VanguardRouteContextChecks 21/21; prefetch checks 27/27; engine-read checks 14/14;
first-use checks 43/43 with the merge-built DLLs.

## Landing in the shared checkout (2026-12-03, lead's rules)

No `git merge`, `checkout`, `reset` or `gc`. `land.py` built the tree as `git merge-tree(main, prepared merge)`, made the
four-parent commit with `commit-tree` and advanced main with `update-ref main 39b94c59 76bdda92` (compare and swap).
Only the 71 merged paths were touched: their shared-index entries all equalled main's blob before (nothing staged by
anyone); 70 were rewritten from the merge through `git cat-file --filters` and re-indexed one by one; three of them were
the `\r\r\n`-corrupt Units files (content identical to HEAD) and are now clean. `runtime/units/CHANGELOG.md` held a real
uncommitted edit from 10-22 (deleting a malformed duplicate "##0.1.58 Sentinel R78" block): by the lead's decision it
was merged three-way, so the commit has the merged CHANGELOG and the working copy still shows only that 6-line deletion,
uncommitted. `git status` before and after: 4998 and 4995 lines; the only changes are the three corrupt files becoming
clean; two staged entries of other sessions were untouched. gc and maintenance stay off (plumbing only).

## Built from main: Units 0.1.77.11 and CataphractTest 0.1.1.12 (installed 18:46, receipt 20261203-184655)

| Plugin | Version | Main commit | DLL | Replaces (installed 18:07) |
|---|---|---|---|---|
| ByzantineUnits | 0.1.77.11 | `39b94c59` (the merge) | `6B064B9A...` | 0.1.77.10 `0B9AC789` |
| ByzantineCataphractTest | 0.1.1.12 | `b43f167e` (accepts Units `6b064b9a`) | `3DB60705...` | 0.1.1.11 `32B94A2F` |

ByzantinePreview: main's code equals the installed 0.1.18.12 (ParityGate: the build attribute only), so no row.
Bundle `_work/main-0177-11-20261203/bundle` ([`new-files.json`](new-files.json), `replaces` read from the installed
files). Each DLL built twice, byte-identical; AbiCheck PASS (Units 2 pre-existing warnings, CataphractTest 0);
CataphractTest BindingChecks 26/26 twice (`--new` 0.1.77.11, `--also` the installed 0.1.77.10 and 0.1.77.1); lifecycle
`build_check.py` exit 0 x10 on `b43f167e` ([`cat-lifecycle.txt`](cat-lifecycle.txt)); pin finder: only CataphractTest pins
Units ([`dependency-pins.txt`](dependency-pins.txt)); installer `--dry-run`: every precondition passed.

#42 (read-delay S1 run-20261203-181405, Sentinel frame 121.3 ms) is recorded as decision-8 evidence (lead, option a):
page 21 is already in Sentinel's first-use set; its read was still in flight under the 50 ms per-file stress delay when
the drawn unit needed it. No Sentinel change in 0.1.77.11. See `../0.1.77.9-engine-reads/FOLLOW_UP.md` section 3.

## Preview 0.1.18.13: Codex FrameSpec reuse, built from main (STAGED, not installed)

preserve-codex's manifest (`shcde-framework-plan/evidence/CODEX_PRESERVATION_2026-12-03.md`, 6ac1372) lists Codex's
private FrameSpec branch at `refs/preserve/codex/a20261130/preview-frame-spec-private-135/heads/codex/preview-frame-spec-reuse-20261203`
(99172531 on 9ff2755). The picks reviewed earlier (21078f68: the FrameSpec reuse applied inside 817459f3b's
`RegisterFrames`; 7a5f5841: no default None/EmbeddedResource globbing) went onto main as `9e599300` and `944dd283`
(Codex authorship kept), plus `2bb23873` (version 0.1.18.13 and changelog). Main was advanced with the same plumbing
rules (compare-and-swap, only the five changed paths refreshed, no other path's status changed).

| Plugin | Version | Main commit | DLL | Replaces (installed) |
|---|---|---|---|---|
| ByzantinePreview | 0.1.18.13 | `2bb23873` | `16A82CC4...` | 0.1.18.12 `8DA4C5B2` |

Bundle `_work/main-011813-20261203/bundle` ([`new-files-preview-0.1.18.13.json`](new-files-preview-0.1.18.13.json)). Built
twice, byte-identical; AbiCheck PASS (1 pre-existing warning); ParityGate against the installed 0.1.18.12: only
`DemandLoader.RegisterFrames`' body and the version members; first-use checks 43/43 with the installed Units 0.1.77.11;
no installed file pins the Preview DLL ([`dependency-pins-preview-0.1.18.13.txt`](dependency-pins-preview-0.1.18.13.txt));
installer `--dry-run`: every precondition passed.

Not established: installation of Preview 0.1.18.13, launch, play.
