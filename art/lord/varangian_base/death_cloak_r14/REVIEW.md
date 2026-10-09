# Lord death cloak R14

Current request: "Good, next!" approves R13 softer idle and advances to the
remaining death cloak. R13 approval is recorded separately without rewriting
its proposal. Required actions and earlier motion approval come from
`../../CODEX_HANDOFF_2026-10-07.md` and `../CHECKLIST.md`.

Source: `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend`,
SHA256 `f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9`.
Approved action `Varangian_Danish_Forward_Fall_R4`, frames0–162 at30fps.
Preserve body motion, native rig, fists, mace, outfit, material graphs, images
and original action datablocks. Only cape and its private simulation change.
Original mantle already dips below z0 in the corpse pose; floor checks on the
new free cape do not certify that unchanged fitted mantle or original body.

Outputs: `C:/CodexArtBackups/lord-varangian/death_cloak_r14`, fresh folders and
hidden headless Blender4.4 jobs, two threads each. No desktop, game or install.

## Native candidate

Use the hash-frozen R12 native sheet recipe with the approved R13 bend/damping
settings. Same original fitted cut, fixed flat rest, neckline-only33 pins and
private copies of actual visible body colliders. Add a hidden z0 floor to the
private collision collection; do not alter displayed source modifiers.
Clock2x to60Hz; two seconds preroll, full5.4-second action, no wind/noise and
no cycle closure. Retain all raw solver samples and editable setup separately
from display replay. Validate saved original assets/body/weapon preservation,
actual displayed cape/body/floor contacts, then connect the mantle seam and
inspect the complete fall/corpse from multiple cameras before author review.

Numeric measurements and authoring-agent still inspection cannot certify
natural fabric or the full Lord; current candidate status is pending.

## Native v1 failure: omitted equipped collider

The copied body collider list did not include `Lord_Mace`, although the broader
contact audit includes all displayed equipment. In the settled corpse sample
the free cloth crosses that mace (e.g.847 triangle pairs at clock370), while
those raw checkpoints report no other visible-body crossing. This is a failed
trial, not a passing review. Preserve its complete inputs/raw/setup/logs and
reopened audit. Both failure guides were read before the correction.

Correction `native_weapon.py`: same parameters, floor, pins, body clock and
source; add a private copy of the actual unchanged mace to the collision list.
Do not hide equipment from the audit or move the approved weapon. Compare the
saved displayed contacts from both cases using identical thresholds. Final
movement/contact/visual approval still requires complete review.

V2 substantially reduces mace crossings but sparse native samples still show
22 pairs at310 and12 at360. Both cases also show17 pairs against the original
shoulder wrap at150. V2 remains rejected; preserve its saved samples/receipts.

V3 tests actual displayed mantle-triangle attachment targets (the frozen
recipe's opt-in12mm outward barycentric binding) instead of the chest-matrix
attachment, plus10mm outer margin for the mace collider. These are two explicit
fitting changes; this trial alone cannot isolate their contributions. No raw
sample editing, body change, hidden contacts or relaxed acceptance thresholds.

V3 refuses before simulation: the generic optional binding hardcodes the Broad
mantle, but that object is hidden in the approved death source. The active death
mantle is `R2 physical cloak | Shoulder wrap`,1491 vertices. Inventory confirms
the difference. Retain V3 effective recipe/error; do not unhide the duplicate or
drop the failed check. V4 binds to the actual visible R2 mantle instead. A later
seam join must likewise use that active mantle, and its original hidden Broad
duplicate must remain untouched. This finding is action-specific, not permission
to change already approved R13 or attacks.

V4 nearest-surface binding also fails: sampled cape/R2-wrap contacts increase
during the fall (368 raw triangle pairs at180). A nearby face is not a defined
attachment edge; preserve V4 as rejected. V5 replaces those ambiguous nearest
faces with the actual34-vertex rear hem path, resampled to33 pin targets with
12mm outward normals. Each socket references its real adjacent mantle triangle
and edge barycentrics through the unchanged source motion. This is a physical
attachment change before simulation, not post-solve fitting or contact removal.

V5 preflight refuses its borrowed world-Y rear-edge identity assumption. Read-only
`inspect_mantle.py` establishes the same34-vertex rear path, meanY0.215666,
minY0.180735, versus the180-vertex front path meanY-0.002500. The attack
template's minY>0.2 is not a universal attachment identity rule on this smaller
original mantle. V6 identifies the exact34-vertex path and requires its meanY
to exceed the other boundary route by0.15m (actual0.218166m). The later seam must
match this recorded attachment path exactly. Contact, preservation and clearance
gates are unchanged. V5 refusal/error/effective recipe are retained.

V6 also fails displayed cape/shoulder/helmet contacts despite correct boundary
identity. Do not promote an edge socket into physics success. V7 returns to the
better-behaved original chest attachment, tests15mm extra rearward allowance
(60mm total, within the frozen recipe's existing60mm cap) and retains V4's10mm
mace collision margin. All altered native layers remain isolated; no masking,
projection, smoothing or relaxed contact tests. Whole-body motion stays original.

V7 clears sampled floor/mace/body contacts but a left-corner wrap contact
persists at150 (34 raw pairs). V8 adds a35mm lateral cut allowance only on the
left collar corner, fading over6 columns and4 rows, before rest/anchor generation.
It remains a fixed chest-space attachment. This addresses the earlier saved
audit's pin0–3 contact location without moving the hand, mace or original mantle.

V8 textual adapter refuses before simulation because the nested wrapper tries
to locate a marker before the underlying native recipe has been expanded. Its
script and error are preserved. V9 uses a single direct adapter of the same
hash-frozen native recipe with explicit replacement counts and a dry compile
before solver operations. Same proposed V8 physical correction, no extra
physics change. Avoid stacked mutable `code` namespaces in future adapters.

## Structural source-cloak finding

The V3/V4 instruction above to retain the old visible R2 mantle was a trial
assumption. The measured source-layer diagnosis below supersedes it for this
death-only cloak repair. Both original layers' data remain preserved.

`inspect_mantle_motion.py` measures the original visible R2 mantle drifting up
to0.475158m in chest coordinates; its own baked shape action is
`R2 preserved Shoulder wrap midsurfaceAction`. In contrast, the original hidden
fitted Broad mantle stays chest-relative within0.000000376m across the same
seven diagnostic poses and has no shape action. This explains why joining a
new chest-bound cape to the old moving mantle can tug/gather badly; a socket on
that failed moving cloth is not a reliable body attachment.

V10 retains V9's native setup/cut and replaces only that old cloak layer's
display/collision with the original fitted Broad mantle already in this exact
source. Original R2 asset data and actions stay intact/archived. Body, fists,
mace and non-cloak equipment remain original. Protected visible-body tests
exclude the replaced R2 cloak, include the original fitted mantle's source
geometry, and retain every other displayed source part. This is an explicit
cloak-display repair, not a claim to preserve the failed old cloth appearance.
Source mantle profiles and their motion diagnostics remain retained.

V10 has only small sampled free-cape/fitted-mantle intersections during the
fall (2–3 raw pairs at190/200/210); standing pins are clear and the fitted mantle
is chest-rigid within0.4µm. V11 increases native solver quality12→24, collision
quality8→12 and that private mantle collider's outer margin4→10mm. Existing
sampling/clearance gates remain unchanged; no rejected sample is painted,
projected, excluded from the body audit or weakened into a pass.

## Connected-seam trial failure

Native V11 clears all649 reopened displayed-cape/body/equipment samples and
the lower-cape floor check. The first straight65-face join fails its additional
thick-shell gate: the connector intersects `Male_Peasant_Body` from265.5 during
the fall (13 triangle pairs at270,5 at275). Original cape and mantle surfaces
are unchanged; the new joining strip is the failed geometry. Sparse diagnosis
localizes the left shoulder end (original mantle686–690 and cape1492–1494).
Both failure guides were reread; input,failed receipt and logs are retained.
Only this chat's two partial `review_v1` render processes were stopped after
their complete command lines were checked. Their incomplete frames remain
archived and must never be presented as a full passed review.

`sew_curved_death.py` instead creates one34-vertex middle row with30mm fixed
outward camber in original chest coordinates. This changes only the new
connector, producing131 faces; it neither moves nor projects raw native cape,
original mantle or body surfaces. No contact-dependent repair is applied.
The same preservation/contact/topology/floor gates remain required; actual
thick-shell face coverage increases from130 to262. This is a geometric joining
strip, not a claim that its middle row has an independent cloth simulation.

The first curved join (`sewn_v2`) also fails sparse diagnosis (17 pairs at270)
and is rejected before a full render. Its new middle row does not resolve the
left endpoint region; a fixed direction alone was not sufficient evidence of
an outward connector. Retain its scene/samples/effective recipe and diagnosis.
`inspect_join_frame.py` resolves the original body location and actual chest
directions before another correction. No contact gate is removed or weakened.

That localization identifies original mantle686–690 touching the original
left upper shoulder (standing body contact vertices near x−0.285,z1.25m).
The join cannot clear a body surface while retaining intersecting attachment
endpoints. `sew_fitted_death.py` creates a30mm left fitting allowance on the
copied displayed mantle, tapering to zero within60mm of vertex688 (50 vertices).
It keeps the original65-face connector and archives the fitted samples/weights.
Original mantle asset/action data, material/UVs and all raw lower-cape/body
samples remain untouched. Its sparse failure-phase diagnosis now clears.
This explicitly supersedes the earlier claim of verbatim displayed mantle
surfaces: only the new cloak display's small shoulder patch changes.
`audit_mantle_fit.py` must independently check the actual changed patch's
Solidify shell against every protected part and the native cape, its floor,
the30mm bound, and unchanged cape/unaffected mantle at all649 sample times.

The static fit (`sewn_v3`) clears the connector but fails the changed-patch
shell/body and cape gate. Its archived original fixed mantle does not deform
with the shoulder; an isolated fixed widening is therefore inadequate. All
receipts are retained; it must not be promoted by dropping the extra patch gate.
The next isolated construction, `native_unified.py`, simulates the existing
connected mantle/seam/cape as one garment with29 actual neckline pins, original
body/equipment colliders and a floor. The rest is the fixed connected fitted
surface; no per-frame geometry fitting or raw projection. Both original cloak
layers, failed join data, original body/actions and prior approvals stay archived.
The complete new garment's2mm shell/body/floor must clear all649 saved samples.

The earlier measured0.475m chest-relative R2 surface movement establishes that
it is not a rigid chest-space layer. It alone does not prove that the original
physics pins were wrong or establish every cause of the author's bunching.
The reproduced static-mantle shoulder intersections and join failures above
are narrower measured defects; do not turn displacement into a universal rule.

Unified trial1 was stopped before review: copying the sewn display mesh also
copies its numeric Solidify vertex weights, even though the new object has no
named vertex groups. Creating a mass group at index0 would silently reuse those
weights over the whole garment. Its input/setup/log are retained. Corrected
`native_unified_weights.py` clears that inherited weight index on the copied
mesh only and verifies the actual positive-weight set equals the29 named
neckline vertices before physics. This check guards actual weights, rather
than trusting a group's label or the intended pin list. Original mesh weights
and approved scenes are untouched. Effective code is retained before the solve.

Correction of that hypothesis: saved `audit_pin_weights.py` on trial1 actually
finds exactly29 mass weights of1.0, so its mass group was already correct.
The clearing adapter trial2 refuses before simulation because another group
still has weights. It is not evidence of excess physical pins; unrelated
stored shell weights do not participate in the selected mass group.
`native_unified_verified.py` retains the original construction and checks only
the actual selected mass-group weight set before simulation. Trial1's early
stop was conservative but unnecessary. Its original setup/receipt and failed
trial2 effective code remain available; the earlier inference is superseded.

Unified trial3 fails actual helmet contacts during the fall (32 at130,82 at140,
136 at150). The29 height-selected front-clasp/upper-fold vertices are unsafe
torso-driven attachment targets when the helmet tips down. This was not a
source body error or excess mass weights. It is stopped/retained as rejected.
`native_unified_rear_pins.py` uses the original33 rear collar points, whose
trajectories are already clear in the complete native V11 saved body/equipment
audit. The front mantle stays physically free to respond to the moving head.
Verify actual mass weights again, then require all full-garment contacts/floor
and connected topology checks. A height threshold alone is not a socket map.

Unified V4 completed all444 native clocks with exit0. Its first saved-body audit
wrapper failed before checking any geometry: `__file__` still pointed into this
round folder, so the original helper looked in `art/lord/tools` and could not
import `gear_kit`. Failed wrapper and `lord_death_r14_audit_unified_v4` logs are
retained; this is an audit routing failure, not a passed or failed cloak result.
`audit_unified_saved.py` executes the exact frozen original helper with its own
file context, changing only the display-object name. It preserves every asset,
body/replay and649-sample actual-shell contact gate. Candidate unchanged.

V4 remains rejected despite successful native completion, floor and structure
checks. The five quarter-view Cycles diagnostic poses show free front mantle
corners raised into spikes at120/160, then strongly crumpled cloth during the
fall and corpse hold. These are observed appearance defects, not body damage
or evidence that every contact check failed. Preserve candidate/raw/setup,
receipts and `phases_unified_v4`; do not make a PROPOSED movie from this cloth.
Investigate the actual existing chest clasp supports rather than another
height-selected pin set. Additional supports are a hypothesis until tested.

Read-only `inspect_clasp_support.py` establishes one connected2580-vertex
component. Existing chest clasp centre is near(-.0185,-.0993,1.335)m. Free front
mantle vertices originally beside it move toward/above the rear shoulder by
about0.58m at the standing120 clock. V4's full649 saved shell/body gate also
passes; this does not erase the observed loss of front-clasp attachment.
`preflight_clasp_sockets.py` selects original fabric on either side of that
actual clasp, outside its32mm centre region, and refuses sampled paths with
less than5mm surface margin. It does not move source vertices or project raw
cloth. Pinning these front supports remains an unvalidated new trial.

First clasp-support preflight refuses16 candidates:9 encounter the helmet at
less than the unchanged5mm margin during its approved fall. Original vertices,
paths and all11 close observations are retained in front_socket_preflight_v1.
The revised preflight audits all16 at649 half-native times and can choose only
fixed indices which retain that margin, with at least3 sockets per clasp side.
It never changes positions, ignores the helmet or lowers the distance gate.

The full649-time preflight retains exactly6 front supports:288,337,387 on one
side and1172,1221,1318 on the other. Their minimum nearest-surface margin is
0.006571925m. `unified_clasp_v1` adds them to the33 rear collar pins; the saved
actual mass-group audit verifies39 positive weights, all1.0, exactly that map.
Its early120 raw snapshot is independently rendered from the unchanged body
source in quarter and game/rear views. Self-review finds the large raised front
corners gone and the mantle beside the clasp with a connected hanging cape.
This is a standing diagnostic only: full death physics, saved full-shell gates,
complete325-frame movie and author review are still required. Do not infer a
full action pass from this snapshot or the preliminary contact progress.

Supported trial1 fails actual helmet contact at180 (12 pairs),240 (90),250
(12) and260 (8). Progress/setup/early snapshot are retained; the bounded run
continues to preserve raw failed frames for diagnosis, not for promotion.
Audit hypothesis: original front socket minima6.57-10.02mm are inside the
saved body10mm plus cloth5mm collision padding. Point clearance from the
actual surface alone did not establish compatible pinned constraints.
Blender4.4 collision.cc adds cloth and collider BVH epsilons in its contact
test, with an8/9 factor in response distance. See the primary implementation:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/collision.cc
`audit_pin_envelope.py` measures the saved settings against retained socket
minima plus the1mm display half-shell; its limited scope is explicit. A smaller
physical padding must pass the unchanged full actual-shell/body/floor gates
and visual review; this is not permission to relax collision acceptance.

Actual first supported setup reproduces envelope conflict:16mm conservative
body gap versus6.57-10.02mm retained source front distances; actual front target
keys reach z0.005050831m, inside the original floor9mm padding before shell.
Source Ground and the explicit z0 floor are distinct; nearest source-Ground
distance must not be treated as z0 clearance. `native_clasp_margin.py` changes
only private body/cloth/floor padding to2mm each. The2mm visible shell, same
fixed39 supports, full native body/action, fabric rest, solver quality and
strict actual geometry tests remain. The physical spacing is a new hypothesis
pending same-entry saved envelope regression, full native contacts and visuals.
Raw phase snapshots every10 review clocks are now retained without projection
or simulation changes, so later failures can be examined before the full bake.

Supported V1 reaches its30-minute safety bound at380. It does not save a full
candidate/raw fall; only setup/effective code/progress and the120 snapshot are
available. This evidence gap is explicit, not a claimed archived full failure.
V2's same-entry saved envelope and39-pin checks pass, but actual native helmet
contacts worsen:14 pairs at170,324 at180 and79 at190. Thus compatible padding
is not sufficient to fix this collision; do not present it as a proven root
cause. V2 is stopped by verified owned child/launcher identities after preserving
raw checkpoint geometry and logs. `inspect_failed_helmet.py` now examines the
captured phase, exact collider placement and helmet topology before another fix.

Captured V2 frame180 shows638 actual2mm shell/helmet triangle pairs involving
39 mantle vertices and no lower-cape vertices. The actual collider clone's
world geometry exactly matches the original (0m maximum error), ruling out
that placement hypothesis. The helmet part has990 vertices,1616 triangles,
356 boundary edges and a rigid `Head` bone parent. A closed convex guard is
tested without simulation but fails all-target preflight near the clasp; it
would cover the donor's hollow neck space. Keep that failed guard receipt.
The next preflight tests welded2mm thin walls following the actual donor
surface, with outward collision normals and its neck opening retained. It
cannot alter the rendered helmet or bypass the same39-target clearance gate.

The thin-wall preflight passes649 half-native samples for all39 animated
supports, minimum5.880884mm versus the unchanged5mm requirement. It welds
duplicate donor vertices within1 micrometre and bakes closed2mm surface walls
with outward normals; each edge has exactly2 faces, positive signed volume,
and the neck opening remains. The proxy has1620 vertices/3232 faces, rigidly
parented to Head; rendered source helmet is unchanged. This establishes only
target clearance and wall topology, not successful native cloth or a universal
containment certificate. `native_thin_guard.py` is a separate trial with all
existing body/cape/floor gates unchanged, checkpoint geometry retained every10
review clocks, and the original actual helmet collider still active.

`unified_guard_v1` passes actual saved wall topology/649-target clearance,
selected39 pins and conservative padding checks. Native checkpoints170/180/190
have no displayed-body crossings, unlike supported V2. At200, however, there
are80 body,146 helmet and64 torso crossings;210 also fails. The owned job is
stopped after retaining raw failed phases. The actual2mm shell diagnostic at200
finds278 helmet pairs,35 mantle vertices and no lower-cape vertices; the actual
helmet collider clone still matches source geometry exactly. Both front targets
and raw pinned vertices match within0.124 micrometres. Quarter-view200 shows the
upper mantle rolling over the helmet while the lower cape remains intact.
The thin wall improves earlier phases but is insufficient for a complete fall.
No full candidate/raw action or proposed movie is saved; this trial is rejected.

Further source inspection identifies the real inner neckline topology: two
15-by49 radial shoulder panels, with inner rows0-48 and735-783, plus21 central
collar-bridge vertices1470-1490. It is not a21-by71 grid. The current39-support
trial fixes rear lower-panel sockets and low front-clasp fabric, but not that
actual inner neckline. A read-only anatomical-neckline preflight is needed
before another simulation: compare fixed source points driven by neck_01, Head
and spine_03 against unchanged body/helmet/gear/floor through the full fall.
No finger, joint, body or displayed equipment edits are justified by this finding.

The first anatomical probe includes its own native cloth in the visible-body
collection, making nearest-body distances meaningless; that script-side defect
is found before any simulation and the exact owned probe is stopped. Its code
and partial logs remain, with no valid completed receipt. V2 removes only the
tested cloth from that collection and asserts no cloak/cloth object remains,
keeping every119 source point,3 bindings,649 times and5mm body/floor margin.

Corrected anatomical preflight retains77 original inner-neckline points under
the uniform neck_01 trajectory (Head23, chest41); no per-vertex mixed-bone
selection or source point movement. Unsafe candidates remain free fabric.
`native_anatomical_collar.py` adds those77 to the original33 rear sockets and6
clasp supports,116 total. The former39 retain their chest trajectories. Native
upper/lower fabric, fixed rest,2mm padding/shell, actual body/equipment and
thin-wall guard remain otherwise identical. Both reference transform families
come from the unchanged full body action. Full actual saved116-target clearance
and whole-cloth acceptance remain mandatory; numerical preflight is not a
complete cloth or naturalness pass. Fresh45-minute bounded launcher preserves
the complete solve without the earlier30-minute truncation.

`unified_collar_v1` actual saved116-target audit passes649 times (minimum body
distance5.691031mm, target z5.050778mm, integer binding error0.137 micrometres),
as does the saved wall audit. Native cloth nonetheless crosses the helmet at160
(10 pairs),170 (16),180 (50), and body/armour at190;200/210 worsen. Exact owned
job stopped after retaining raw phases. This remains rejected. A same-entry
pinned-geometry probe shows148 fixed-endpoint edges/39 fully pinned polygons
with no body/equipment crossing at failed160. The previous39-support setup has
34 fixed edges/0 fully pinned polygons and no crossing at failed200. Therefore
the suspected pinned-edge/face incompatibility is not reproduced at those
phases; those probes do not certify the full action or margin clearance.

Blender4.4 collision.cc uses a collider normal for intersecting faces when
normal response is enabled; default vector response can have a different
direction. This motivates a controlled physics test, not a confirmed cause:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/collision.cc
First normal-response builder and audit assume every displayed original already
has CollisionSettings, but some have none. They fail before native simulation;
originals remain unchanged, no setup/full candidate is saved. Versioned adapters
accept None originals as separately owned and preserve them without adding a
modifier. Actual saved audits verify baseline0/27 normal flags versus27/27 in
`unified_normal_v2`, with hidden, separately owned collision settings. Broad
normal response introduces standing120 clasp-disk/inset contacts63/12 and is
rejected; it is not an improvement or evidence of a universal normals fix.
`native_helmet_normal.py` narrows the test to the actual failing helmet collider
only, retaining disabled normal flags elsewhere, unchanged culling, fabric,
timing, margins,116 goals and all actual displayed source data/actions.
# Subsequent helmet and topology diagnostics

The helmet-only normal-response trial is rejected: actual cloth contacts at
150/170 and body/armour190. No full replay or review movie was produced. Both
rendered helmet and approved body/action remain unchanged.

Read-only probes narrow the evidence, without establishing a correction:
original mantle variants both intersect the death body; the convex head probe
used orphan donor-body vertices and its containment interpretation is invalid;
actual head triangles put those witnesses outside. The actual helmet becomes a
closed geometric surface when its UV-seam duplicate coordinates are joined,
with no39/116 target inside at nine sampled poses. Raw UV boundary counts must
not be described as physical openings. The actual2580-vertex fitted cloth rest
has no approximate1micrometre coincident groups, zero-length edges or negligible
faces, so old collar-alias degeneracy is not reproduced.

The controlled trial deactivated only the added guard collision modifier.
The original helmet collider remains, with original response settings and116
targets. The added wall stays archived for geometry comparisons. This tests
redundant nearby collision surfaces; root cause is still unproven. AdapterV1
failed compilation before setup/physics; V2 injects into the edit list outside
string literals. Separate fresh outputs/logs preserve both results. Same-entry
ownership audits confirm two active responses before versus one afterward and
actual helmet/collider geometry error0 at nine poses. Native V2 nevertheless
fails standing120 at the chest clasp56/inset4; it is stopped and rejected.

A read-only shoulder preflight now compares unchanged source points under
actual donor-body triangle barycentrics and original local offsets through649
times. Current116 supports include neck, back seam and clasp but no explicit
shoulder-skin anchors. The first probe fails on an empty polygon BVH; V2 excludes
only surfaces with no actual triangles. No physics improvement is claimed.

The corrected shoulder preflight finishes649 times and finds85 safe candidates.
The four selected original points367/375/1098/1102 remain at their exact fitted
source positions, with minimum15.252163mm body/gear clearance and17.934330mm z0
floor height. Their targets follow actual animated skin-triangle barycentrics
and preserved local offsets, rather than a guessed bone rotation. The new
120-support trial first audits actual generated shape-key targets at all649
sample times, including linear interpolation, against original rendered body,
gear, retained helmet guard and floor. Native physics may start only after that
gate. Full cloth/preservation/visual review is still required; safe targets alone
are not a working garment. The failed original probe and normal/single-helmet
trials remain reproducible and explicitly rejected.

Shoulder V1 actual saved120-target audit passes649 samples, minimum5.691031mm
body/guard distance and0.102 micrometre integer surface-binding error; the saved
120-target guard check also passes. Native standing/clasp is clear, but helmet
contacts140/160/170/180 and body/armour190 remain; stopped and rejected. No full
replay or movie. The skin-neckline preflight yields3 safe candidates with the
6cm skin-proximity condition, so no replacement uniform skin collar is built.
42 points clear distance/floor alone with longer offsets; these are not promoted
as anatomical neck attachments.

Actual rest spacing has72 collar pairs within2mm,12 not directly joined by an
edge. The0/735 seam coordinates differ0.428mm;0/1470 and735/1470 are even closer.
The whole-rest topology audit's absence of exact duplicates did not rule out
this small-scale proximity. Blender4.4 ignores self pairs sharing vertices or
when both triangles are pinned.18 junction pairs remain eligible, with a
distance upper bound below4mm. This is a reproduced eligibility condition, not
proof that it caused the full native failure. Source:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/collision.cc
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/makesrna/intern/rna_cloth.cc

The seam-self trial changes only internal self contact on12 junction vertices,
13 triangles. Body-collision exclusions remain empty; all actual whole-cloth
checks are retained. Every120 target coordinate at444 keys, fixed rest, static
world matrix, mass weights and full linear controller matches a frozen fixture
whose saved targets passed649 times on the same immutable body source. Thus the
pre-solve gate uses exact target equivalence, explicitly recording zero repeated
distance samples; it does not claim to rerun649 distances. Fresh saved target
and full native garment/preservation/visual review remain required before a
proposal. No original body, hands, materials, action or visible gear changes.

The seam-self test still crosses the helmet at130/140 and is rejected/stopped.
Eligible close seam pairs are therefore not established as the cause or fix.

Single-outward V1 was intended to retain120 shoulder supports, remove the added
wall response and enable only actual helmet normals. Its saved-scene audit
instead finds0/27 normals. The multiline loop edit dedented the flag/list append
to global scope; code compiled, but only the final collider was appended/set.
Actual collision collection still contained27 body/gear objects. This is a
reproduced startup-contract defect, caught before any proposal. Its140/150
helmet contacts do not establish the intended setting's performance.

V2 leaves the original collider loop unchanged, sets the canonical private
helmet after creation, and checks full list ownership, actual1/27 normal flags,
inactive extra wall and empty collision-exclusion groups before and throughout
physics. Saved independent read-only flags verify1/27; geometry ownership
inspection verifies one active helmet response and zero original/collider error
at nine poses. Standing120 is clear. Complete fall/body/cloak and all subsequent
saved/visual/transport gates remain required. No new complete candidate yet.

Process lesson: compiling generated text does not verify its scope. Multiline
replacements inside an indented loop must retain indentation on every inserted
line, or use a single helper call. Check actual scene settings before simulation
and on reopen; a post-solve declaration cannot catch incorrect startup cheaply.

## Latest checkpoint: death cloak not ready

Single-outward V2 subsequently fails helmet contact at140 and head/helmet
contact at210 despite its correct startup settings. It was stopped; no complete
replay, full-action movie or proposal exists. A read-only140-phase probe finds
no fully fixed edge/face crossing; that specific hypothesis is not reproduced.
The observed failure does not identify a unique root cause.

`preflight_true_head_core.py` excludes21 unused source vertices and collects
1550 actual used head vertices over649 poses in the real Head-bone frame. The
resulting private diagnostic hull is head-sized, but its own containment check
fails (0.307877 local units) and it reports1407 unsafe target samples. This is
an invalid/unaccepted proxy preflight, not evidence that a conservative physical
head core has been constructed. No core is added to a scene or simulated.
Its script and receipt are retained; executed script bytes are frozen.

R13 softer idle remains author-approved. Original death body, hands, mace,
armour, action, original scenes and prior approved attacks are preserved. All
R14 death-cloak trials remain rejected or diagnostic. U-LORD-02/03 remain open.
No game/desktop, sprites, export or installation. The next repair needs a
validated garment/collision construction; repeating response-flag changes or
calling safe attachment points a full cloth pass would not resolve this failure.
