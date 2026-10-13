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
| Run mantle stays outside both shoulders and shield | Actual equipped surface checks over the full stride and complete native multi-angle close-up | Source RED; E/H inspection measured separately in manifest, not release-cleared |
| Current gait, head raise, hands, equipment and approved colours unchanged | Original assets plus fractional world-pose/gear comparisons | Required |
| Cloak retained unless a separate demonstrated dependency requires a new bake | Exact frozen-cloak world samples | Required |
| Front fastening retained | Original sewn membership, weights and attachment driver; any initial fit separately bounded and recorded | Required |
| Deterministic output | Exact native raw samples and evaluated integer/half geometry, explicit sample weights, final physics disabled | Required; original absolute playback preserved in failed trials |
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

C also stops before baking: point314 reaches0.206224 with the smaller bridge
margin. The convex bridge is therefore dropped, not made larger or exempted
from the guard. B/C logs, failed seed receipts and source checkpoints remain.

The actual-body topology preflight initially leaves26 open edges after ordinary
hole filling. Global triangle filling closes them but creates4 nonmanifold
edges. Those failed method variants remain reproducible through explicit flags.
Boundary-cycle centroid fans instead close the remaining loops without touching
rendered geometry or adding chords through existing skin edges. The input has
1373 vertices/1353 faces,0 boundary/nonmanifold edges, positive component volumes,
and exact original coordinate/weight/shape seam aliases across481 half poses.
An aggregate volume of an OPEN failed intermediate does not diagnose original
render normals; do not promote that earlier negative-volume observation into
a causal claim.

D tests this actual closed body surface, not a convex silhouette. All original
skin positions remain exact; two cap centroids are derived from their original
boundary support points. Input tracks are captured at half phases, including
the warm-up, and the original pose action is restored before freezing. The
two implicated straps retain closed source-tracked inputs. Actual output,
source-skin coverage/clock, full contacts and complete rendered review still
have to pass. `input_audit.py` distinguishes this exact-surface recipe from
the older padded-hull recipe; no discarded normals, topology or contact counts
are relabelled as passing.

D completes but FAILS: actual raw cloth still penetrates the body, and the
source-input guard stops at4.500151e-6 against unchanged2e-6. Its close-up shows
collapsed/bunched shoulder cloth. This is not an accepted actual-body recipe.

E returns to the simpler closed dominant-source hulls, makes left shoulder/arm
clearance0.065 equal to the right, and adds closed copies of the two implicated
straps. All original150 hard/339 graded fastening weights, wind6/noise0,
quality16/collision12, original body/gear/head/gait/colour/cloak and0.2 initial-fit
guard remain. Full241 equipped integer/half poses have0 selected left/right
shoulder/arm and shield crossings.670 negative nearest-normal indications
remain explicitly recorded as conservative flags; separate ray checks find0
inside the actual board. This does not turn the raw diagnostic False into True.
Residual non-target body and mantle/cloak contacts and collar bunching remain.
Seed fitting is bounded but not converged:13 points still move at iteration59.

E still FAILS input integrity at213:2.735931e-6 exceeds2e-6. The authorized
independent read-only review isolates Blender's absolute key evaluation:
stored Input0213 versus source+padding1.168212e-7, evaluated versus stored
2.622604e-6. Original versus warm-up Cycles source/bones/padding differences
are0 at that phase. ShapeKey.frame is read-only and native retiming changes
nothing. An unsaved relative one-hot test preserves all coordinates and matches
961 integer/half samples within2.384186e-7. A separate actual frozen-native
geometry check also exposes4.291534e-6 playback error in E. The old raw-buffer
and nominal eval_time checks did not detect this evaluated-geometry error.

F tests exact relative one-hot linear weights on hidden collision copies only,
with E's unchanged physical recipe, before a fresh native bake. An initial
G/H diagnostic batch mistakenly used inherited hidden R21 defaults; counts
507/383/1478 were NOT the candidate. Those receipts remain but are INVALID
candidate evidence. The CLI now requires explicit mantle/native identities,
verifies them against the source recipe and requires the display to be visible.
Full241 corrected selected-G checks find left0/right16/all shield0; G is not
selected because those actual right-side contacts remain.
Independent follow-up finds identical E/F initial seed and14 sampled collision
copies at1/121/241/481, but raw output diverges during warm-up. No simple code
defect or demonstrated physical cause is identified. Numeric input readback
does not prove the native solver consumes equivalent trajectories.
The independent reviewer explicitly withdraws the earlier physical-failure
claim based on the wrong-target batch; its corrected three-pose F/G check is0.
The parent full selected-G regression, not that limited check, establishes16.

H instead serializes E's unchanged raw mantle samples with explicit weights.
It is INSPECTION ONLY. Source-input precision and proxy coverage remain FAILED;
the Hips hull has selected skin outside it, maximum0.0645424. The complete
diagnostic now preserves all rows and fails its exit code for coverage/precision,
instead of stopping at the first precision error or returning exit0 with a
coverage False flag. Both old raw failure records remain unchanged. This is
sample playback, not filtering/projection, visible fitting, new wind or a
changed donor or a new physics solve. Original absolute scenes/raw samples remain.
Both stored-key equality and evaluated geometry are checked, including every
half phase. Final scope/contact/input/native/settings/decoded visual evidence
and author status belong to manifest.json, not to this inspection recipe alone.
No release readiness is claimed while those input gates fail. The failed G
serialization helper import-name collision and its successful direct-import
repair are recorded separately from the physical F/G failures.

Process lesson: nominal eval_time equality does not prove Blender evaluated
the intended key geometry. Check stored samples AND evaluated geometry against
the same source; do not widen a tolerance or relabel a failed receipt. Closed
inputs, independent review and collision counts also do not establish visual
acceptance or continuous/global cloth clearance.
Every diagnostic must bind the actual rendered garment role and visibility;
a source SHA alone does not prove the sampled object is the candidate.

H full-resolution self-review is visually INCOMPLETE: loose panels roll toward
the collar and expose upper arms. Target intersection0 does not establish
correct shoulder coverage or fit. Independent review at121/186/241 finds all
150 hard anchors following moving goals within0.73e-6; no hard detachment is
demonstrated. At186,924/936 free vertices rise more than0.05 world-Z units
relative to transformed initial cloth, not a requirement to retain that pose.
This does not justify increasing graded pin stiffness as the main cure.
Cause of free-panel rolling remains unresolved. No further speculative pin,
wind, geometry or solver changes are applied, and no release is cleared.

No installation or game log collection applies to this
source-preview rejection. Numeric/visual review is self-review, not independent
or author acceptance. Whole-bank, other combinations and game work remain open.
