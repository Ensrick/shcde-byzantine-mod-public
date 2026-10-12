# Deferred troop artwork

PERF-01 / [GitHub #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60)
tracks approximately three-minute startup and memory contention that blocks other
work. This isolated correction transforms the exact installed Preview 0.1.10 and
Units 0.1.69 assemblies into Preview 0.1.11 and Units 0.1.70. It does not rebuild
the older shared plugin sources.

Both production loaders verify PNG headers, streamed SHA-256 hashes, frame
metadata and existing coverage requirements at startup. Their original FrameArt
wrappers remain in the same arrays. Getters realize a page's two textures, seven
materials and requested Sprite on the owning Unity thread when first needed.
Subsequent frames create only their requested Sprite. No compressed atlas bank
is retained in the descriptors.

Original rectangles, pivots, scale, names, texture settings, chop cutoffs, sparse
coverage, alias identity, pre-merge idle lengths and heraldry context are preserved.
The existing Hoplite cleanup releases realized objects without activating unused
pages. No texture sharing or eviction is introduced. Successfully used pages
keep their existing lifetime; a scenario using every appearance can eventually
approach the former resident allocation. This correction targets eager startup
work and exposes first-use cost through bounded diagnostics.

A page is published only after both textures, all materials and the requested
Sprite succeed. Loading failures are terminal for that page. Original native
draw calls still run before overrides; failed descriptors are skipped on later
draws. Missing files, hash failures, dimensions and coverage fail at startup.
Unity decode/upload failures can now occur at first use and retain the native
rendering fallback; this is a change in failure timing.

## Reproduction and release

`ProbeTool.csproj` transforms and compares actual assemblies with pinned inputs.
`Helpers.csproj` compiles the helper twice against compile-only visibility
references. Those references and helper DLLs are never deployed. The output
assemblies retain their original member visibility and dependencies.

`FixtureHost.cs` exercises the actual production loaders/getters using explicitly
controlled Unity/host boundaries. `tests/CoreChecks.csproj` checks allocation,
ownership and failure contracts with declared stubs. These establish production
logic and call arguments, not live Unity rendering, GPU memory or elapsed game
startup. `tests/promotion_checks.py` exercises narrow recovery boundaries.

Run `release.py --help` for scoped check, committed-export build and install
arguments. A promotable build exports committed source, pins the actual DLL and
native stack, requires an installed baseline RED and candidate GREEN, compares
all protected IL/metadata, checks current official SE currency, and requires
whole-install resolution plus explicit native ABI checks for both candidates.

Run the exported `promote.py` with the plan, game directory and independent exact
candidate PASS review. It holds the shared install lock across dry run, the two
DLL replacements, protected inventory checks, rollback dry run and post-install
native ABI. Independent backups allow narrow recovery even when a generic
installer failure produces no receipt. An unexpected current DLL is never
overwritten during recovery.

No script launches the game, takes desktop input or terminates background tasks.
The author must confirm startup time, first troop appearance/animation behavior
and memory pressure on the corrected installation. #60 stays open until then.
