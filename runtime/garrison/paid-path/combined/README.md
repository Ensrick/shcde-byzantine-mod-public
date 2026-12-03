# Protected-stock combined source join (Codex garrison-protected-stock-combined-source-2)

This commit replaces runtime/garrison/src with the exact 26 sources Codex joined for its combined
protected Garrison build (DLL 18b49c4b..., built 2026-12-03, installEligible false, native payment not
connected). Every file's SHA-256 and origin folder is in MANIFEST.json; all 26 matched the join's
recorded hashes when copied (main's GarrisonRecruitment.cs taken from a10ee8d2d, the bytes the join
recorded, because main has since moved on).

What the tree is: the editor-only protected identity product. Startup goes through APIShared
`ApiShared.ForMod(...).WhenReady` into ProtectedIdentitySaveCoordinator and
ProtectedGarrisonEditorComposition; paid placement, recruitment, Ruins mutations, arches and marker
adoption are HELD (the plugin logs that at startup). It adds GarrisonEquipmentStrip (stock
availability display), IdentityChunkCodec, ProtectedIdentityState, ProtectedIdentitySaveCoordinator
(which carries the pair-affinity change) and ProtectedGarrisonEditorComposition.

Project: Codex's project was main's plus GarrisonEquipmentStrip.cs, with the other four sources and the
APIShared references injected by an overlay of absolute paths. Here the project lists all 26 sources
and references APIShared through `ApiSharedDir` (default: the installed APIShared_Serp folder).
Codex built against a develop APIShared (41a042d4...), a private ByzantineSdk (9eeeb7ad...) and
SE 2.14.6 (904f735a...); see pinnedReferences in MANIFEST.json. No build was run on this branch.

Before any build from here: merge main's 0.5.5.5 changes (owned-Ruin-click guard in
GarrisonPlacementAction, observer log containment in GarrisonRecruitment, hover-only panel), which this
snapshot predates, and take a version number above 0.5.5.5.
