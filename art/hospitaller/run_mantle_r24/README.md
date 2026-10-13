# R24 Run Mantle Correction

Author2026-10-12: "The mantle is clipping with the shield and the model's
shoulder's clip through the mantle." Clarification: "the run preview, I didn't
look at the alert". This rejects the RUN garment result, not the unreviewed
R23 alert. X-ORDERS-03 remains OPEN.

## Exact Failed Source

R23 commit495a655791, run_a/inspection_frozen.blend SHA256
7838321c98551a4ece7057c37de07abe23226a48cbb1fa9ad73b81df875df5e8.
Downloads Crusader_Sword_Shield_Run_R23.mp4 SHA256
7f1bc21a209725703602bbe86e681b0e1da35baae1a46ea200eaf6ec51e64f0c.
Both remain immutable, as do R21/R22/R23 alert scenes and media.

The R23 run operation changed Head only, deliberately preserving R21's
frozen mantle and cloak. Its drift pass did not certify garment clearance.
The previous final report did not make that action boundary clear enough.
The alert correction is not automatically a valid run correction: the run
must reproduce its own collision eligibility, equipped surfaces and full-cycle
response before promoting any shared recipe.

## Contract

| Requirement | Verification | State |
|---|---|---|
| Run mantle stays outside both shoulders and shield | Actual equipped surface checks over the full stride and complete native multi-angle close-up | Rejected source; reproduce first |
| Current gait, head raise, hands, equipment and approved colours unchanged | Original assets plus fractional world-pose/gear comparisons | Required |
| Cloak retained unless a separate demonstrated dependency requires a new bake | Exact frozen-cloak world samples | Required |
| Front fastening retained | Original sewn membership, weights and attachment driver; any initial fit separately bounded and recorded | Required |
| Deterministic output | Exact native raw samples/absolute keys/clock, final physics disabled | Required |
| No runtime changes | No sprites, install, launch, Steam arguments or desktop | Required |

## Evidence And Limits

Use headless Blender5.2, exact selected source and retained UAL1 Sprint_Loop
provenance. Doctor/sources discovery succeeds; the dated workbench has no
Hospitaller route, so current explicit action records select the source.
Large new artifacts belong on D:/SHCDE_Art_Review/hospitaller-run-mantle-r24-20261012;
C: has approximately1.25GiB free. Do not delete/move other sessions' output.

Observed: author's run review is FAILED. The actual R23 run surfaces reproduce
both upper-arm/shoulder and shield crossings across nine phases121..151. Right
contacts108..295 all belong to inherited collision-excluded triangles; most
left contacts are excluded too. Shield/equipment crossings range48..402 and
the actual closed board also contains mantle vertices. These are independent
run measurements, not the alert's narrow coordinate-window result.

`diagnose.py` selects actual source-weighted Shoulder/Arm triangles on BOTH
sides, checks all visible shield parts, and separately records signed-nearest
board containment. The source is RED before changing it. `build.py` tests the
R23 alert's corrected exclusion, closed source-tracked inputs and bounded seed
fit on the run, with the original run action restored after verified240-frame
settling. This is a hypothesis for this moving loadout, not inherited approval.
The helper's internal R23 mantle names remain explicit in the R24 receipt.

Trial A completes but FAILS the unchanged full241 half-frame regression:
right upper-arm/shoulder contacts0, left peak233, shield/equipment peak199,
and conservative signed-nearest interior indications peak38. Its frozen SHA is
13d35d1c7d2621658aec82f4b0258a57a92905ee452dfc26ff8fdcbe2530a14b.
`input_gap.py` finds contacted skin face samples beyond the old closed-input
outer margins, maximum0.073744 in four inspected poses. Contacted straps are
R6 Strap and R9 Strap0; actual board crossings also remain. Ray-parity checks
show that some negative-nearest indications are external, but actual board
containment at140 is independently reproduced. All raw counts remain recorded.
This is not a passed run and is not published as one.

Trial B tests a local LeftShoulder/LeftArm source-vertex bridge and closed inputs
for those two straps, without enlarging the visible body or shield, changing
motion/wind, widening the initial-fit guard or fitting native output. Full input,
contact and render checks are still required. Trial A and its producer/contact/
gap evidence remain immutable; its adapter code is retained at9ae05de6cd.

B stops BEFORE baking: the bridge's0.065 outer margin requires an initial
mantle shift0.200627, exceeding the unchanged0.2 guard. No candidate scene or
native samples were produced. Preserve seed_failed.json, warmup_check.json and
the explicit failed producer log. This is a failed input-fit trial, not cloth
output. The largest point is911 on the added left bridge; repeated local fitting
still moves57 points when stopped. C tests the same bridge/straps with the
original0.035 body outer margin on that added bridge only. Do not widen the
fit guard or change the original motion, sewing weights, colours or wind.

No installation or game log collection applies to this
source-preview rejection. Numeric/visual review is self-review, not independent
or author acceptance. Whole-bank, other combinations and game work remain open.
