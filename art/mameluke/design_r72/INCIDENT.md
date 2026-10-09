# R72 stowed-blade visibility preflight

The first loadout builder copied MASK flags only. The actual previous drawn-saber
recipe disables a NODES blade-filter modifier instead. No review was published.
The first native scene and initial receipt remain retained; corrected source
copies all named source modifier visibility and asserts the evaluated stowed
saber is under 25cm, matching source-only hilt geometry. Native full-shape,
material and animation preservation plus complete action checks still required.

## Original late release: real contact and stowed-hilt floor failures

The retained raw first scene/probe found607 lance/mitten crossing pairs at15.5;
actual crossing points remained within56mm of the calibrated palm, but moved
past the original70mm grip-station zone. Through20 the pole still passed through
the visible hand. Do not expand the grasp exception or move the original fist.
release_diagnostic.json retains measured original intersections and palm/shaft
positions. The source forearm begins its rapid fall at14. The second simulation
releases at8 so gravity moves the intact shaft away before that arm trajectory.
Original shield action, visible hand/body and solver bounds remain unchanged.
The original15 release script/raw data/scene/recipe/log/check remain retained.

Original stowed hilt reaches below ground,20.657mm in the settled pose and
33.027mm at a transient phase. A pure Z whole-kit fit required37.027mm, exceeding
its35mm hard stop. That attempt aborts before saving and its recipe/log remains.
Do not enlarge the Z gate. Instead, the intact hip assembly receives bounded
rigid ground support around its original case support point: maximum3degrees
actual rotation,29.944mm Z, original relative sword/sheath/ring/strap positions.
The body remains exactly on its approved fall. This is an explicit attachment
adaptation, not a new body or cloth simulation. Native rigidity/contact checks
and user review remain separate requirements.

## Integer release matrices missed native half-phase attachment

Full check rejected3.5 with28.730micrometers of actual palm drift; probe integer
phases alone missed it. Native physics retains integer matrices and interpolates
the prop separately from the parent hand. Keep the original10micrometer gate.
Dense quarter-frame pre-release attachment now evaluates the actual original
hand/mount and re-seats only the unchanged prop. No hand/finger/rig edits and no
physics re-solve after release. The native attachment interval is1..7;7..8 is
the blend into release8, like the original source's14..15 release interval.
All later contact/floor/hold phases are still checked without new exemptions.
The exact first fitted scene, integer finalize/check recipes and failure logs
remain. Complete actual saved checks and three-view review are mandatory.

## Added whole-kit check catches the raised hilt meeting the fallen mitten

The first full released-prop/actor sweep passed, but it only tested the released
props against the hip kit; it did not test the moved hip kit itself against the
body. The separate raw/fitted check rejects65 of99 sampled phases, exclusively
the hilt versus visible mitten. All source hashes and exact failed scene/checks
remain. No exception is added for this new wearable contact. Eight-direction
native intersection probes show+50mm worldY clears all measured worst phases;
+40mm still fails67. The intact kit eases sideways31..49, preserving its first
pose, original shape/materials, relative fit, support rotation and Z, original
body/hand/horse/shield/lance. Full current-source contact/guard/floor/hold and
preservation checks are repeated; the added kit-versus-body gate stays mandatory.
This is a measured attachment correction, not a change to the hand or body.

## Glove-only offset introduced a second obstacle collision

The +50mmY candidate cleared the glove but failed13 of99 actual saved phases,
with scabbard/bow-case crossings39..65. Retain its exact native SHA,
scene_receipt_bowcase_contact_rejected.json, recipe and check. The first local
fit was not a complete solution. No tolerance or collision exception changes.

Joint native obstacle probes show no single fixed offset within60mm clears all
measured phases. plan_kit_path.py therefore tests113 planar10mm grid nodes at
57 half phases45..73 and picks a minimum-travel path with a15mm step bound.
Actual path peaks50mm, steps10mm at most, stays zero through52, and settles at
(+30,+40)mm by66. apply_kit_path.py starts from the no-slide scene, never
compounds the rejected shift. The same intact five-piece kit remains rigid,
with original rotations/scales/raw geometry/materials/relative mount. This is
a local attachment-fit adaptation, not belt physics or human mocap. Final
whole-action reopened kit/body, released-prop, floor, source preservation and
native visual checks are still required before declaring it reviewable.

## Checker loaded a stale receipt during scene finalization

The first planned-path check started before the save process completed and
loaded the prior rejected +50mmY draft. It consequently reported rigidity
errors against the new path schema, rather than evaluating the new candidate.
kit_fit_checks_stale_source.json and mam_r72_stale_source_check.log retain
this orchestration error. Compare every check's scene hash with the final
receipt, and wait for the writer's completed process before starting readers.
The current candidate was not certified by that run; its reopened check is
run sequentially after the completed save. No check threshold changes.

## Native phase review catches long-lance framing loss

The initial6.9m orthographic framing inherited from the saber preview clips the
airborne lance in six game-view poses and the side-view tip from35 onward.
The native model/action checks stay valid, but the media is not complete.
Initial GIF, contact sheets, native side images and edge measurements remain.
Widen the native cameras to8.5m without changing the model, lighting or timing.
compose.py now rejects any native PNG with alpha>16 on its boundary; inspect
the replacement phase sheets as well. This detects visible boundary truncation,
not fully out-of-view objects or continuous projected geometry. No painting.
