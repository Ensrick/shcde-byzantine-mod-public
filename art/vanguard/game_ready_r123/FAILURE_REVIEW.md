# Current model missing during normal Vanguard play

Author: "Ok, well last test I didn't see your model in-game. It was the old one."
Follow-up: "I want to see the Vanguard in the game".

State: **FAILED live appearance review**, correction being exported/staged.
Reviewer: Sol, self-review; no independent review claimed. Source approvals are
retained. Installation receipts are historical and have not been rewritten.

## Observed and reproduced

The preserved available session loaded ByzantineUnits 0.1.57 and verified the
R122 Vanguard atlas. It then drew the Vanguard alert/rest frames from the older
native idle banks. The R122 pack intentionally replaced only melee slots
512–767 and appended passing-cut/Cheer slots 3200–3551. Every native movement
and idle row was kept unchanged. This reproduces missing current-model coverage
without claiming which precise session the author meant.

Confirmed cause, high confidence: **incomplete exported state coverage**.
The earlier Script Extender ABI failure is a separate event. Restoring ABI
compatibility cannot replace pixels which were never exported. The previous
407 checks verified preservation/asset validity, not the user's complete visible
current-model requirement; their success did not establish that result.

## Acceptance matrix

| Trigger | Required result | Verification |
|---|---|---|
| Place Vanguard through Byzantine editor entry | Current model in ghost, button and live standing pose | Candidate atlas and thumbnail inspection; author game review pending |
| Rest and alert, with/without native javelin | Current outfit, original approved grips, eight facings, quiet 6.5-second loop | Complete finished sprite inspection and production helper/entry-point checks |
| Move or patrol | Approved R90/R92/R106 gait/current outfit; true half-phase alternate frames | Complete final sprite previews and table/mask/crop audit |
| Melee and Cheer | Preserve installed R122 attacks and complete celebration | Byte-exact preserved rows/pages and compiled checks |
| Ordinary Skirmisher/other Byzantine units | Preserve their graphics, identities, stats, voices, hooks | Exact identity call sites, unrelated compiled methods/layouts and protected-file fingerprints |
| Missing new idle bank | Native/legacy fallback; no unrelated force-idle | Production helper negative cases |
| Another chat installs or dependency changes | Refuse stale deployment | Exact baseline/dependency pins, process backstop, shared lock and assembled-stack gates |
| Dig/climb/throw/death | Previously installed state explicitly retained in this correction | Separate current-model export work remains open; digging blocked |

## Candidate production path

Saved approved scenes are rendered directly without rig migration or source
saves. Team regions come from 3D materials, with the previous camera/lighting
and geometric shadows. Four movement groups have 32 half-phase samples; four
idle groups have 32 phases and all eight directions. Native movement tables
use even samples and `x` alternates use the intervening odd samples. New private
idle banks start at 3552; legacy native idle keys get matching current poses for
the editor cursor and fallback.

Both actual sprite assignment and the existing Vanguard refresh route pass the
simulation tick into the production selector. The current idle is drawn over
260 updates, matching 6.5 seconds at the existing 40Hz visual clock. The old
occasional fidget route cannot overwrite a selected current-model private bank.
Cheer retains priority and hands back to the current idle. None of this changes
native animation counters, damage cadence, movement speed or unit identity.

The first two offline builds stopped at source hash verification: Windows Git
archive expanded committed LF source to CRLF. A direct git-blob/export regression
verified the actual cause, and the exporter now explicitly sets autocrlf=false.
No game files changed. The later fresh currency check found the newly released
SE 2.14.1 and correctly stopped promotion on installed 2.14.0. Its verified
candidate passes the current full-install link/native-site/SDK contract gates;
version-specific author go and a closed game are required before any update.

Visual inspection also found dormant spare-javelin objects in earlier sword
scenes. Preserve those unapproved exports as probes and explicitly exclude the
unused objects from the sword-only render kit. No mesh, finger, pose or source
scene is changed. Preview cell sizing is derived from actual finished bounds so
long held javelins fit without shrinking or cropping the character.

## Evidence and remaining limits

The first atlas pack stopped at an overly strict per-frame team-region count:
24 shield-facing sprint poses have no red channel values above 128, because the
shield occludes the solid sleeve region, but retain nonzero antialiased coverage.
Actual finished masks and those views were inspected. The pack checks nonzero
actual red-channel coverage per frame and a solid region across each complete
group, while retaining alpha, shadow exclusion and exact crop/mask round trips.
The rejected partial pack is preserved separately; no game files changed.

The first assembled-art production run reported 20 missing test fixture checks.
The minimal committed source snapshot omitted editor PNGs, the retired moat
guard evidence and unchanged Cataphract recipe files used by the check runner.
Those exact original snapshot bytes are now frozen in `test_fixtures.json` and
verified/materialized before checks. No check was removed, and no compiled
gameplay source was changed to address a missing fixture.

Heavy failed bytes, latest stable captured log, preserved original source,
renders, rejected visibility probes and build logs live in the separately
chosen export directory. `failed_evidence.json` records their hashes, collection
time and stable-log result. `plan.json` pins each approved source. Committed
`baseline_source_inventory.json` freezes reproducible exact installed source
inputs and records original versus normalized line-ending hashes.

The offline compiled candidate passes 135,122 idle/cadence/fallback/preserved
state cases. It preserves 838 unrelated methods and 175 type layouts, apart
from the allowed visual route and inlined Vanguard atlas limit. Those checks
exercise production selector code and inspect compiled entry points; they do
not execute Unity's live refresh or certify what the author sees. Full-unit
acceptance and the original appearance issue remain open until actual corrected
installation and author review.
