# R72: ordinary mounted lance death

Author approves the shown R71 horse-arrow saber/shield death: “Excellent! Next”.
The immutable R71 approval record binds its scene and GIF at private47c5089f.
This is the next separate loadout review, not permission to install the unit.

Source ordinary fall: approved Mameluke R70, exact hash in intake.json. Corrected
lance and original stowed saber come from R67 medium's actual saved scene. The
human-authored foundation is the Quaternius CC0 horse Death clip through the
approved Cataphract R72 source; rider fitting and prop dynamics are local
adaptations, not human motion capture.

Allowed changes: expose the existing3.2m Arabic lance at its calibrated1.333333m
palm station; copy only32 corrected grip-sleeve coordinates; stow the intact
saber with its original pelvis mount and existing native blade-filter modifier.
Keep the approved body, original fists, right/left anatomical guard controls,
horse trajectory, shield release, cloth, blood, bow case and material bindings.
The original whole-rider clearance lift remains exactly preserved from R70.

The lance has its own centered native Bullet proxy, actual equipped body/horse
and released-shield collision surfaces, gravity only,40 substeps/100 iterations.
Release is at8, original palm attachment through7 using actual quarter keys;
7..8 is the interpolation into the first free physics sample. Expanded filled glove
envelopes are disabled through19, restored20, like the protected saber-source
recipe; actual visible glove contacts are checked independently. The approved
shield is a passive animated collider here; its motion is not resimulated.
Frames1..193 contain the fall and settle;193..233 give a1-second corpse hold.

The intact stowed sword/scabbard/rings/scabbard strap receive one uniform rigid
support at the ground. Pure Z failed the original35mm bound; the replacement
keeps the stricter30mm Z bound and allows at most6degrees around the original
case support point. Actual chosen rotation peaks3degrees, lift29.944mm. There
is no mesh deformation, body lift, altered relative kit fit, or shader edit.
That first support alone introduced hilt/mitten contact53 and67 onward. A first
50mm worldY shift cleared the glove but introduced contact with the bow case.
Both failed candidates and checks remain. A joint obstacle planner instead
tests all solid kit pieces against the body, hip kit, horse, released shield
and lance at57 half phases45..73. Minimum-travel dynamic programming selects
a planar path with maximum50mm offset and10mm half-phase step, starting at
zero through52 and settling at(+30,+40)mm by66. The final saved scene is checked
again, including every half phase of this transition. Its standing mount and
initial fall remain unchanged. This is bounded corpse
equipment fitting, not a simulated strap or a new hand pose. Inspect it in3D.
The original parent follows are baked into465 half-phase rigid world keys.
Actual source/candidate rigidity, floor and introduced-contact checks follow.
Numerical support is not a claim that cloth, belt tension or floor reaction
was simulated for this attached hip assembly. Review the complete native fall.

Reproduce sequentially from the shared repo with headless run_blender.ps1:
intake.py → build_loadout.py → simulate_lance.py → finalize.py → the explicitly
recorded bounded floor fit → plan_kit_path.py → apply_kit_path.py → check_kit_fit.py →
check_equipped.py → check_render_bow.py → verify_preservation.py → render.py.
Run prepare_recipes.py/prepare_checks.py
with bundled Python to regenerate the scoped derivatives of frozen older
recipes, then retain the explicitly extended render-bow test for all fitted
hip-kit pieces. clear_stowed_hilt.py is a rejected glove-only probe, never
the final recipe. compose.py assembles native pixels; it does not repaint the asset.
Use probe before full verification/render. Every final receipt must match the
actual reopened candidate hash. No empty check selection, skipped body contact,
private bow embedding, sprite export, game launch or installation is allowed.

Checks sample actual geometry and the existing native guards; they cannot
establish continuous containment, natural motion, every palette/ornament
combination or author acceptance. Full three-view 3D review comes first.
Final native review cameras use8.5m fixed orthographic scale, with no action
or model alteration. The initial6.9m inherited saber framing clips the lance
and is retained only as negative evidence. compose.py measures native PNG
boundary alpha for all351 inputs and rejects visible edge contact before
assembling the final GIF. This is a preview check, not continuous visibility.
The real licensed detailed bow is substituted in memory only for rendering and
its separate contact check; it is never saved or included in a review archive.

New large outputs are in the owned C:/Users/danjo/AppData/Local/CodexArt folder.
D: is full; never clean another chat's assets. Preserve any rejected inputs,
recipes, logs and numerical reports before a correction. See INCIDENT.md.
