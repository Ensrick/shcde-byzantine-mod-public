# Pre-install pooled-renderer restoration regression, October9

Scope: companion restoration in U-BOR-06. No game installation or observed live
failure. Baseline tests only checked that restored sprites had a stock name.
They missed whether the original painter received the current file/image.

Reproduced with actual Plugin.Awake, persistent Driver.LateUpdate and Runtime:
after clearing the exact saved identity and changing bound Chimp requests to
40/64 and18/8, restoration replayed the cached Horse Archer request instead.
The new final-request assertion failed before the correction. Exact failing
production source/hash and log are in `evidence/pool-restore-baseline/`.
Fake boundaries are BepInEx/Unity lifecycle invocation, texture/material loading,
MonoMod dispatch and native-store records; real installed metadata is checked
separately. No live game log or bytes were changed by these tests.

| Required behavior | Candidate and verification |
|---|---|
| Recycled/map-reset renderer | Look up the current bound Chimp through already-guarded Preview members, then forward its current layer request through the original paint chain. Final file/image assertions exercise both layers. |
| Empty layer | Clear only the owned sprite/material if current file/image is0, avoiding an invalid native request. No unit/native state writes. |
| Other-mod art | Restore only if the renderer still carries this companion's exact owned Sprite object. Existing other-mod retention fixture stays in the suite. |
| Disarmed paired ghosts | Restore both owned ghost layers immediately without needing another native paint; prior Preview ghost release results are retained. |
| Removed binding | Forward the last valid original request only when no current bound Chimp is available. A later native paint remains authoritative; the companion no longer owns/tracks that renderer. Real pooling timing remains author QA. |
| Fatal cleanup | Use the same current-request restoration before detaching the managed hook. Retain assets if restoration/detach fails, as previously designed. |

Severity: visible restoration defect, reproduced root cause with high confidence
in Runtime's invalid-identity branch. The correction uses existing validated
member handles; it adds no private-name contracts, RVA/native-memory changes,
new identity tags or save format. Entire lifecycle/identity/output path reviewed
alongside `REVIEW.md`. Owning-agent self-audit, not independent review. Committed
build, deployment receipt and author verdict remain separate required evidence;
the fixtures do not establish live activation, real rendering or game acceptance.
