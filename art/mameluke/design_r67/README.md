# R67 — complete lance actions, corrected grip sleeve

User asks for both up/down melee previews and extra useful preparation while
away. Approved saber upswing and R65 descending cut remain separate protected
sources. This round prepares medium and downward lance thrusts; R68 prepares
an independent complete saber upswing for review. No game, atlas or installation.

## Sources and preserved scope

Medium lance: sealed Cataphract R66 / b70ed302. Downward lance: sealed R67 /
37563d96, actual source SHA63578185d86379746a7adc26cd5305ce1e4207d6067937b04d855712f1684004.
Approval records, donor scene hashes and actual201 sampled complete source poses
are in the existing R66 and new R67 inventory. Seventy matching shared rest
bones/native bounds permit source-pose replay, not a new solver. Quaternius UAL1
Punch_Cross (CC0) underlies the local mounted adaptations; these are not mocap.
The author's approval of the Cataphract source does not approve the Mameluke.

Recipient remains original guarded75-bone Mameluke R42 with R19 shield controls,
original fists, materials, body/rest/weights, stowed saber, accepted R60 case and
R56 native saddle coverage. Existing shooting uses a different65-bone rig;
do not overwrite it with these scenes. All frozen source scenes remain untouched.

Only32 lance leather-sleeve vertices move along local Z by683.333mm. The hand
station stays1.333333m (41.67% from butt) on the intact3.2m shaft. `wrap_regression`
records failed/corrected alignment and exact non-sleeve coordinates. No extension,
new seam, finger movement or shaft length change. Materials stay identical.

## Native recipe

Run `inventory.py` once headlessly. Run `melee.py` with `action=overhand,
mode=probe,stroke=medium` and `stroke=downward`; the legacy action argument only
selects the assembly loader. Each stroke has independent201 half/integer checks.
Only after clear checks and inspected probes, run `render.py`, then `bake.py`
with the same stroke argument. Render fixed side/front-quarter/arm views with
native production lighting, and compose via `compose.py --stroke NAME`.
Inspect all decoded frames/timelines, then record `visual_review.json`.

The inherited procedural report has the generic `medium_lance_thrust` action
label even for the downward recipe. Downward identity is bound by `STROKE`,
the sealedR67 source inventory and its copied donor-sample hash; the native
bake receipt correctly identifies `downward_lance_thrust`. Preserve historical
report bytes rather than relabelling them as new execution evidence.

Every complete action lasts2.5s /100 phases at40fps. Actual save/reopen must
verify201 native matrices and201 selected equipped geometry phases. Discrete
native guard/palm/finger/material/mesh/contact tests do not certify continuous
clearance or every possible variant. Current ruddy/gold/plain-lance outfit only;
other shields/coats/finishes/pennons/tassels remain separate coverage. Bow artwork
uses the established native private model substitution for review and is not
embedded in the saved scene.

HistoricalR66 media/failed wrap placement remain frozen. R67 new appearances
and downward action are pending author review even if checks pass.

Actual execution caveat and the preserved source snapshots are documented in
EXECUTION_NOTES.md; medium's original scalar-check receipt remains unchanged.
The independently verified bulk extraction path is only a check optimization,
not an animation change. `reproduce.ps1` should be run with immutable source
entries and dependencies throughout each owned process.
