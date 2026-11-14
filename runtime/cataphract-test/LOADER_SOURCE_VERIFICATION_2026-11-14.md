# Loader source verification — 2026-11-14

State: **SOURCE APPLIED / OFFLINE VERIFIED / NOT INSTALLED**. Existing source approvals and live acceptance states are preserved.

The canonical ArtBank and its existing DDS fixture now contain the exact F1/F7 candidate bytes qualified by the seven-stage managed run and two-target member check. The change moves the immutable row/page-count scan into the resident-array initialization branch and releases newly acquired PNG textures when setup, file reading or decoding fails. A failed mask acquisition also releases its locally owned colour texture. Successful page selection, sprite rectangles/pivots, team materials, timing, DDS selection and retry policy are preserved. Cleanup retains the original acquisition exception. An exception from the older outer Track.Drop path remains outside this correction.

Verification:

- Managed run `de2a7ff1e4048cd5ab16830adc9e7fd3fca7f758d1351398733f5b3da7d5728d`: seven stages returned zero; the controlled fixture completed 304 assertions and nine completion markers, including seven PNG failure/retry cases. Actual source/reference counts were 11/164 (fixture), 12/124 (Base), and 17/124 (Full), with equal compiler pre/post inputs and intermediate/final DLL/PDB pairs.
- Member check `1d94f7e6193a9715d408b448742a7212fa8e8fe229f1d7557bf6db30e2e56017`: both private Base and Full artifacts reported OK, zero broken members, errors or warnings against the installed resolver domain. This is metadata validation; the target assemblies were not executed.
- Managed and member-check worker peaks were 305,016,832 and 122,740,736 committed bytes respectively. These are qualification-worker measurements, not game RAM or FPS results.
- Canonical application `21a9294eb25996725a1ea96d7c06cdda2f0aa5101b3a887c87556ea67d1138cf` retained HEAD/index and all 98 Native16 guarded inputs. Historical failed receipts and fixed-input requests remain unchanged; old replay requests can correctly refuse the now-changed canonical baseline.

The fixture uses controlled Unity boundaries. Native texture release, real camera output, private UnitsBridge reflection/startup, asset-pixel quality, game memory/FPS, complete cosmetic activation and the fresh-unit 45-minute export target remain unverified. No plugin version, installed DLL, game setting, animation, atlas, mask, capture authority or acceptance state changed. Future deployment requires a versioned committed build, rollback, ABI/coexistence checks and silent launch verification under the project rules.

## Action selection allocation correction (F2)

Exact literal selection replaces four concatenations without caching weapon state. The identical existing-project checks preserve all animation traces and refusals: baseline allocated 5,144,576 bytes over 131,072 warmed calls; candidate allocated zero, with equal checksums and 713 checks. Separate timing intervals are retained without an FPS inference. Both actual builds captured 4 sources, 165 references and 183 unchanged pre/post input files, plus matching intermediate/final DLL/PDB pairs. The six-step run took 12.781 seconds and peaked at 150,437,888 committed Job bytes. This is net9.0 offline evidence; a new net481 shipping build and actual Unity/game performance remain pending. No installation, pixel, export-time or acceptance claim is added.

## Camera observation guard correction (F3)

The two camera callbacks retain match/lost counters before the existing visibility and 64-sample guards, and construct observation keys only after those guards. Source inverse diffs preserve eligible keys, Add/log order, the 63-to-64 boundary and camera lifecycle. Both normal net481 variants include the current F1/F7 bank and F2 clock: 12/17 Csc sources,124 references,141/146 stable compiler inputs and exact DLL/PDB joins. Four restore/build stages took10.5s, with168,472,576 peak committed Job bytes. Both member checks report zero broken members/errors/warnings with exact resolver index bookends. Actual IL from the qualified artifacts shows rejection branches skipping the current binding key array/Concat/Add while retaining match/lost stores and post-loop counters. These static observations do not measure Unity callback allocation bytes or FPS. No installation, version bump, capture authority, game/pixel or full-export acceptance changed.

## Clock retention and warm trim entries (F4/F5)

State: SOURCE APPLIED / OFFLINE VERIFIED / NOT INSTALLED. Each Runtime retains integer-only live/stale scratch collections for its callback-free post-draw clock cleanup. Current non-ghost bindings still select live clocks; removal follows key enumeration and retained clocks preserve their instances. Renderer snapshots, nested callback behavior, drawing/restoration, action pinning and the Full Pump frame gate are unchanged. Scratch capacity retains its high-water mark, not Unity bindings or ActionClock references.

ArtBank.Trim now checks the unchanged DDS owner first, sums track bytes with checked Int64 arithmetic, and returns within budget for valid active sets before constructing cold-path delegates or sorting. Null-set and overflow behavior are preserved. FrameCache.Trim likewise keeps its existing budget return ahead of a private cold helper. Both original cold selection/order/drop loops remain intact.

Measured actual compiled net9.0 production methods after warm-up, with allocation and timing in separate equal intervals:

| Path | Calls per allocation interval | Old allocated bytes | New allocated bytes |
| --- | ---: | ---: | ---: |
| ArtBank.Trim below budget | 8,192 | 3,506,176 | 0 |
| FrameCache.Trim empty | 4,096 | 131,072 | 0 |
| FrameCache.Trim resident below budget | 4,096 | 131,072 | 0 |
| FrameCache.Trim resident at budget | 4,096 | 131,072 | 0 |

Clock retention also allocated zero in all five warmed scenarios, including 10,000 seeded clocks; old/new semantic and timing checksums match. Its existing checks completed 10,743 assertions. The DDS candidate completed 313 checks and all ten case markers; the lifecycle candidate completed 148 checks including the original pending-stop flow. Both old fixture builds failed at their specific new allocation assertion after preceding semantic checks; those expected-red runs do not cover later cases skipped by the failure. The lifecycle trim measurement binds its actual private method once and uses metadata-only frames after real fixture workers stop. Controlled Unity boundaries remain explicit.

Normal original-named net481 Base/Full projects compiled with zero warnings/errors: 13/18 actual Csc sources, 124 references each and 142/147 unchanged pre/post input maps, with exact intermediate/final DLL/PDB joins. Both member checks report one exact target, zero broken members/errors/warnings against installed SE2.14.3. Actual production IL and matching linked-fixture IL place the warm return before display-class/delegate/LINQ construction. ArtBank's owner check and checked sum precede that return. The former fixture bodies construct a display class before their guard. Runtime IL retains the post-draw helper cleanup and Full's Pump-only frame gate.

Evidence: F4 actual checks/Csc audit; F5 actual-existing-fixtures-1/compiler audit v2; combined normal compiler audit4b810acf and qualification readback4908ee57; postbuild member/IL records. The original DDS intermediate-path prediction and combined final-output folder prediction were wrong; captured Csc/context paths supply explicit corrected descriptors. Initial failed audits/receipt and original requests remain preserved. No rebuild was needed for these metadata corrections.

The clock, trim, normal-build and postbuild Jobs peaked at149,663,744 /169,775,104 /168,374,272 /166,936,576 committed bytes respectively and closed with strict native readbacks. Their elapsed times were6.468 /55.171 /12.297 /15.188 seconds. Postbuild used13 metadata-only commands and a stable242-DLL resolver inventory. These are qualification-worker figures, not game memory, desktop responsiveness, frame time or FPS measurements.

All98 Native16 selected source inputs remain unchanged. There is no version bump, installation, game/graphics launch, native texture/pixel acceptance, live performance claim, whole-unit completion or fresh-unit/all-cosmetics 45-minute result. Those acceptance boundaries remain open.
