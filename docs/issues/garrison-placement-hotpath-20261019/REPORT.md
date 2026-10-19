# Garrison placement admission and allocation corrections — 2026-10-19

Three bounded source corrections follow the recovered current Garrison implementation:

- `Begin` and `BeginRuin` clear their own admission marker after the existing preconditions and require the current SDK result as well as a fresh matching callback and placement action. A failed retry cannot reuse an earlier success, including a retry of the same ruin index. Existing cleanup and click ownership remain.
- Empty `RuinsPlacementCapture.Update` returns inside the existing lock before allocating a snapshot. Nonempty completion, resolution and expiry behavior remain.
- The private carrier-ground entry becomes an immutable value type. Dictionary keys, sprite/flatten values, clearing, drawing, hooks and update cadence are preserved.

The actual-source managed host ran identical assertions against the unchanged baseline and candidate. The baseline returned 1 with exactly four stale-admission and two allocation failures; the candidate returned 0 with all 19 cases passing. Each warmed loop measured 10,000 actual calls: empty capture updates and bounded carrier overwrites each changed from 320,000 to zero allocated bytes. These are .NET 9 host measurements with declared external boundaries, not an in-game performance benchmark.

The actual production net481 candidate built successfully through the unchanged canonical project with exactly three private source substitutions: 21 manual plus two generated sources, 25 compiler references, 117 imports, no resources or analyzers. DLL `d3aa9dd14df1ccc9d75e1cae760ef010503a675342c310d3cbdf50a9889336e0` is 95,232 bytes. Input bookends, owned-job shutdown and typed handle closes passed. No target or game code ran.

The existing metadata comparison against qualified canonical `a9722351...` remains **raw `FAIL11`, exit 2**. All 11 differences were reviewed: four changed method bodies (`Begin`, `BeginRuin`, `Update`, `HideCarrierTile`), the private entry's layout/base/readonly attribute, two readonly fields, and its removed/added constructor. Root accepted their managed intent in review `b0405742...`; the raw report and its `UNEXPLAINED` flags are unchanged. Both complete 15-section inventories were reviewed: 13 sections match exactly, including all 13 AssemblyRefs, assembly/module attributes, resources, TypeRef kinds and literals. There are 251 identical concrete IL bodies plus eight identical `.nobody` method entries. The same 54 types occur in the explicitly changed compile order; unrelated types retain relative order. No unrelated managed inventory difference was found.

The maintained [managed checks](../../../runtime/garrison/checks/README.md) use relative links to actual production and SDK source. The original [source-provenance snapshot](../../../runtime/garrison/SOURCE_PROVENANCE.json) remains unchanged; this report records the later corrections. Owner assignments, sibling preview drafts and sound quarantine remain unchanged.

This qualifies the bounded managed source changes. Nothing was installed. It does not establish the cause of the reported inactive button or accept editor/Skirmish placement, native callbacks, payment, elevation/flatten, recruitment/rally GUI, rendering, crash/save/load or game timing. G-01 and S-GARRISON retain their native acceptance states; the author reviews the game GUI.
