# Mameluke art direction — 2026-10-02

## Current author direction

**2026-10-08:** "Ok good what's next?" Approves the R62 diagonal lance placement in native 3D. Preserve it with the approved R58 shooting motion and R60 case fit. Complete unit/export/in-game acceptance remains open.

**2026-10-07, R62 correction:** "That's a bad spot for the lance, diagonally, on the back under the shield". R61 upright placement is rejected. Fit a clear diagonal across the actual shield plane, underneath and close to the body; preserve R60 case, loadout visibility and all original motion/appearance. Border Rider unchanged.

**2026-10-07, R61:** Author restores visible back lance for lance variants only, underneath shield close to body; minor clipping is acceptable, floating outward carry is not. Leave Border Rider unchanged. R60 bow-case placement approved: "Also the bow sheath distance is looking pretty good". Preserve approved bow motion, case placement and original body/horse; R59 blanket hide direction is superseded.

**2026-10-07, after R59:** "Ok, that's good. I think we need the bow sheath to not have such a large gap between itself and the horses flank." R59 shooting/lance visibility is approved. Bring bow case closer to the flank; preserve approved angle, model, motion, team materials and complete shooting hide policy. R60 is a separate native fitting review, no game deployment.

**2026-10-07, bow review:** "The spear can't be visible while shooting. It's just going to clip with everything unless we add some physics, which I don't think is necessary. Other than that, these look good." R58 standing/riding eight-aim motion is approved; hide the complete lance family throughout all shooting phases. Preserve hands, pose, timing, body, shield carry and horse armor. No lance physics for shooting. R59 is a separate visibility-only native review; no sprite/game deployment.

**2026-10-07, saddle coverage:** "The horse armor coverage has a gap between the rear and the saddle likely hidden back when the armor was created on the cataphract. Now we can fix that." Extend coverage only. Keep the restored horse, gait, rear shape, existing cloth bake, equipment and materials. R56 is a separate native-3D candidate, not deployment.

**2026-10-07, after R55 isolation review — restore original motion:** "I see the
problem now, It was never hoe horse armor to begin with. That's just how the
horse moves. Nevermind, then back to how it was originally bubbling up".
Restore the R51j horse-following barding with the R52 tail-trim correction.
The natural haunch rise is accepted; close the request to flatten or suppress it.
Do not use R53/R54 fitted crowns, R54/R55 horse-weight changes, R55 rigid rear,
or its replacement hanging-cloth trials. Those experiments remain archived only.
The original horse, original gait and existing hanging-skirt bake are the working
baseline again. `CURRENT_BARDING.json` records the selected inputs and hashes.
This accepts the natural movement, not every unrelated animation or open seam.

**2026-10-07, after R54 review:** "the armor around the rear has been deformed,
receeded and is still popping up. in a smaller spot." "We may have to scrap the
physics and go back and redo it correctly if we can't fix this. We're burning
through time and usage on this single issue". R54 is rejected despite its sampled
contact checks. Stop surface-pushing, shape fairing and full-scene render cycles.
R55 starts a fast no-physics diagnostic with the original horse and original
standing armor shape, including the R13 upper rear closure. No modified horse
weights, inflated clearance envelope or corrective vertex fitting. A rigid
attachment baseline must be visibly sound before any new hanging-cloth bake.
No candidate has been exported or deployed.

**2026-10-07, after R53 review:** "Now it's just statically ballooned instead
of ballooning. That's just as bad." R53 is rejected. Its stable silhouette and
contact checks did not establish a close natural fit. R54's horse-weight and
supported-panel fitting experiment was subsequently rejected too; retain it
only as diagnostic history. No export or deployment.

**2026-10-07, after R52 review:** "It's still ballooning up when the horse
moves in the back. Fix it!" "The armor resting on the rump should not be
blasting up like a bubble when the horse moves. I'm not 100% but I don't
think that is it resting and following the horses natural body underneath".
R52's trim correction does not resolve this. R53 stabilizes the resting crown
shape in a croup frame, blends into fitted sides, and preserves the existing
hanging cloth/pin paths. Native complete-action author review is pending.

**2026-10-07, R51i/R51j and hand-off:** on R51i (hind fastened, no cloth):
"Ok, when done let me know. Then, prepare a hand-off to ChatGPT Codex ...
Make note the rump is still popping up above the horses legs on those
animations. I can't tell if it's just the horse, but I can see it seems to be
lifting up too much on top of the rump where the horses calf/shoulder meet it".
R51j: tight top plus cloth on the lower hanging part. Hand-off:
`CODEX_HANDOFF_2026-10-07.md`.

**2026-10-06, R51e:** "I see the rear of the horse still has the armor on it's
butt flying upwards. It's not securely attached on the top surface where it
ought to be rigged and taut." The rigid region covers the whole rump top and
rear slope down to the widest line, on both units.

**2026-10-06, R51c decisions:** hind loop seam (~67 mm) "I don't see a
significant issue"; curtain into his boots with legs ignored: "Accept it".
Tail-root dip: "that is a slight issue, this will need to be fixed on the
Cataphract too. If you can. make the armor resting on the surfaces of the top
of the horse rigid (like they're securely fastened/rigged) and then let the
hanging parts hang naturally. We're very close." Rule for both units: barding
resting on the horse's top surfaces is rigid and never inside the body; only
the hanging parts are cloth. R51d applies it to the Mameluke; the Cataphract
follows with the same partition rule.

**2026-10-06, R51 barding review:** "This is strange, we don't get this on the
Cataphract, look into it. The parts of the horse armor fastened to surfaces
tightly don't need physics. The neck part is clipping through the horses
neck. It shouldn't even have physics there on the cataphract or the this one.
The foot is outside the stirrup now too. Probably would've just been better if
the physics ignored his foot." "The horses leg is clipping through the armor
too." "I might need to review the cataphract gallop and get it's animations
closer." "I don't know which of these issues may exist on the cataphract."
Rules: cloth physics only on free-hanging barding; tightly fastened parts and
the neck stay fitted to the horse; feet in the stirrups; zero horse-leg
clipping; barding ignores his feet. A read-only Cataphract audit checks which
issues it shares.

**2026-10-06, R51 barding loop:** the faithful Cataphract gallop bake opens
the front (99-261 mm at the hem) but its front seam drifts 176 mm per cycle
because his right boot rubs the right front panel. Author: "why can't it just
ignore his leg?" Decision: re-bake with the rider's legs out of the barding
collision, then measure any boot penetration before review.

**2026-10-05, R50/R51 shooting carry and gallop barding:** on R49, "Good, if
he's a lance variant, I need to see the lance on his back when he's shooting.
I also need to see his shield on his back while shooting, unlike the border
rider who's small shield fits the arm fine while shooting." Rule: while
shooting, the shield rides on his back (all variants) and the lance variant
slings the lance across his back. Then: "The horse armor part in the front
doesn't open when the horse gallops as well. We'll need the proper armor
physics and form from the Cataphract." R50 previews the back carry; R51 ports
the Cataphract's barding cloth physics and form to a gallop bake.

**2026-10-05, R49 bow animations:** "The border rider bow animations are
finished. Can we use those?" Same rig, horse and bow, so R49 plays the
approved Border Rider forward shot (stationary and riding) on the Mameluke
unchanged. Open: lance carry while shooting, and his grip-held shield (in
the bow hand; hidden in the preview). See `design_r49/`.

**2026-10-05, R48 tassel:** on R47, "Good, can you fan the tassel out a bit
and make each strand a bit more it's own thing so it's less like a thick
noodle or wind chime hanging." R48: 96 thinner strands, individual fan
angle, length, drag and gusts, soft strand repulsion. See `design_r48/`.

**2026-10-05, R47 ornaments:** on R46, "Excellent, I like both. Make them a
bit bigger, especially the tassel one, and they must have cloth physics."
R47 enlarges the swallow-tail (0.36 x 0.80 m) and streamer (0.30 x 1.30 m)
and settles them with position-based cloth (the Cataphract R54 cape method)
against the lance. Then: "Bigger tassel, the pennons are good." The tassel
grows to 0.42 m strands under a 3.2 cm knop, shaped by a pendulum and
strand chains. Physics will run per animation in the action pass.

**2026-10-05, R45 approved; R46 lance ornaments:** "Excellent! I like it. Now
I think we're done with that." R45 fire-gilded (desaturated brassy plates,
shield field in the base finish) is the approved rare gilded finish. Next:
"a team colored ornament or pennons on the spear of some sort that's Arabic,
maybe more than one different kind we can use for variants." R46 previews
three: swallow-tailed pennon, long streamer, silk tassel. See `design_r46/`.

**2026-10-05, R44 rejected; armor keeps its finishes; R45 fire-gilded:**
"I don't like it, it's too much. I think we'll keep the colors for armor we
already have, and let the team colors contrast with those as well as varying
the gold and silver when recruiting them too." Team colour stays on cloth
only (R43 cloth tint); armor uses the existing finishes, and recruitment
varies finish and gold/silver trim. New: "a brassy gold variant for
fire-gilded armor that's somewhat rare like we do for cataphracts" (the
Cataphract's gold is one in seven: 8 of its 56-card cycle), "a bit
desaturated so the gold lining still stands out". R45 previews it on the R42
gold-trim scene in all eight palettes. See `design_r45/`.

**2026-10-05, R44 armour tint:** author on R43: "That's good actually, just
make sure the team color gets modified for the armor and is less saturated
and darker." Team cloth keeps R43 (0.76 strength). Armour constants get their
own tint: mask strength 0.50 and red-team luminance 0.70 x the darker ruddy
(`design_r43/team_tint.py` ARMOR_STRENGTH, ARMOR_DEPTH). Standing rule: "I
want to see ALL the team colors as we experiment with this": every team-colour
round shows all eight game palettes. See `design_r44/`.

**2026-10-05, R43 deep team-colour lamellar:** author approved the sheathed
scabbard (no-bow/no-shield review) and asked for the lamellar finish in a
deep, subdued, dark team colour, previewed in all team colours with shield
and helmet, using the game's RGB values. R43 is a render-time preview on the
R42 gold scene: the eleven ruddy armour constants and four team-cloth tints
follow the game's eight `spriteLoader.defaultColours` palettes through the
TeamColour multiply at 0.76 strength, red matched to the darker ruddy depth.
No scene saved; review pending. See `design_r43/`.

**2026-10-05, R42 lance family:** author approves trim-matched R41 and
requests an Arabic-style lance with the sabre placed in its matching case.
Future melee loadout is 50% sabre / 50% lance, independent of armor/horse/
shield variants, using random-first/exhaust-pool selection. Start with static
gold/silver darker-ruddy lance reviews, preserving R41 and original joints/
hands/materials. Native sabre seats in the existing case; original modeled
lance takes the former sword grip. See `design_r42/`. Weapon design review
precedes finish propagation, animation and runtime implementation.

**2026-10-05, R41 trim consistency across all finishes:** author approves
R40 carried kit and requests matching scabbard color and sword hilt metal.
Carry that approved kit into all ten finish scenes; match scabbard/rings,
case lip and hilt metal to each armor trim's actual gold/silver palette.
Keep native wear/physical maps, blade steel and grip leather. Identify hilt
through native disconnected mesh parts, with a nondeforming FACE attribute;
no mesh, hand, joint or placement changes. Exact recipes and verification in
`design_r41/`; no game deployment.

**2026-10-04, R40 bow elevation/scabbard roll:** author approves R39 flank
orientation, requests slightly more upward bow angle and a 90-degree
scabbard correction. Raise bow/case 25 to 35 degrees, with 20 mm outward
clearance to avoid the armored thigh; height and fore-aft origin stay fixed.
roll original scabbard -90 degrees around native length X, preserving mouth,
length and scale, with both suspension rings following. Preserve all body,
rig, material, quiver and held sword details. See `design_r40/` for exact
recipe, independent preservation/contact checks and native review previews.

**2026-10-04, R39 flat rearward bow/case:** author rejects the R38 bow angle.
Broad bow/case plane must lie against the horse's side, with the exposed
limb pointing behind the rider and clear of shield/arm. R39 explicitly maps
native bow normal X to flank normal +X, exposed axis Z rearward +Y at 25
degrees above horizontal. Only four prop frames and two suspension strap
point sets change; all original mesh/rig/material/pose and other kit stays.
Actual source-axis mistake and corrected frame assertions are documented in
`design_r39/README.md`. Static contact checks and native side/rear reviews
are recorded there; no game deployment or complete action fitting.

**2026-10-04, R38 carried archery kit:** author approves the latest darker
ruddy red and requests a matching sabre scabbard, bow, bow case and quiver.
Reuse the Border Rider's native cavalry bow and refined riding quiver.
This supersedes the earlier no-bow ART brief below; it does not yet define
ranged gameplay, stats or actions. R38 is a separate static kit fitting on
R37 gold, with exact original sabre/scabbard scale and no body/hand/pose edits.
Latest candidate, source receipts, preservation/contact checks and actual
multi-angle review are in `art/mameluke/design_r38/`. Other armor finishes
remain preserved; propagate the equipment after placement review.

**2026-10-04, R31 subdued trouser ivory:** darken the white motifs on the pants
and give the trouser fabric the same woven texture as the turban/sash. Use the
existing packed R27 AI bitmap in the 3D trouser shader; preserve patterned gold
and team albedos, exact team mask and all other model details including R30
shield. Identify actual white by its R21 swapped constant, not the stale node
name. Matched close-up, mounted/rear and blue-team static reviews before export.

**2026-10-04, R30 forearm shield rest:** add another 5 degrees inward (20 total
since R28) and center the shield more on the forearm. Use actual elbow/wrist
landmarks, shift toward the forearm midpoint projected in the shield plane,
retain original hand/arm and all cloth. R30 uses 60% centering (131.7 mm shift)
and 12 mm additional seating clearance for zero static crossings. Original
grip handle stays in the fist; forearm strap geometry/action fit not yet added.
Review static front/side/quarter/rear before export.

**2026-10-04, R29 inward shield rest:** author approves the cloth and requests
the shield top lean inward about 15 degrees. Rotate the existing shield rigidly
about the grip on a horizontal axis, keep the original hand/arm and material.
Pure tilt clips the bracer; a minimum auditioned 20 mm seating clearance removes
static intersections. Review actual matched front/side before/after before any
animation/sprite export. Preserve all other accepted model details.

**2026-10-04, R28 correct shield:** author supplied
`Downloads/seljuk-shield-eagle-re-export.zip`, resolving the previously missing
Seljuk eagle round shield. Fit the original mesh and supplied PBR maps to the
existing verified hand grip; keep the R19 natural arm and original fist. No
random substitute shield or wrist/mesh deformation. Preserve the R27 lowered
turban and deeper AI woven team cloth. Static preview first; no deployment.

**2026-10-04, R27 lowered turban and richer woven team cloth:** lower the
turban nearer the forehead, deepen both its and the sash's team color (red
currently appears pink), and use an AI-generated cloth texture map for stronger
woven detail on both. Preserve the accepted helmet size/proportions, head,
covered-scalp mask, cleared sash, all other outfit textures and the rig pose.
Work in the 3D shared material, not by painting sprites. Review actual red/blue
material results and multiple angles before any sprite/deployment work.

**2026-10-04, R25–R26 helmet refinement:** tighten the cloth wrap's width,
increase its vertical extent and use team color matching the darker sash.
Also shrink the helmet uniformly by 10% and remove the belt/buckle showing
through the sash. Protect the original head/face, all other outfit materials,
rig poses, boots and patterned trousers. Refit the cloth to the smaller crown
rather than leaving a gap; show a combined multi-angle review before sprites.
Saved R25 increases band height 72→90 mm and reduces radial fullness 36→22 mm;
it shares the exact R23 sash cloth/team shader. R26 additionally scales the
helmet uniformly to 90%, with a 5 mm forward seat to clear the nose. The apparent
buckle is proven to be the upper front mail-slit liner; 9 covered vertices are
masked while original lower mail stays. Actual waist belt is already masked.
Reopened R26 preserves 110 unrelated meshes and all original topology/UV/skin,
127 transforms, rig poses/rests and 87 shader graphs. Nasal/eyes/wrap contact
counts are all zero. Combined static appearance review pending; no deployment.
Rear review also identified exposed scalp after the shrink. Only 158 helmet-
covered rear scalp vertices are masked; original head coordinates/skin, front
face, lateral ears and lower neck are retained. Actual rear review is required.

**2026-10-04, R23 darker sash and R24 helmet wrap:** the author approves R22
boots ("Good, I think that all works good") and requests deeper, less bright
team color on the sash. Change only the active sash shader; retain cloth grain,
folds and every other approved detail. Separately fit the downloaded `turban.zip`
as a cloth wrap around the existing helmet rim. Do not replace the helmet or
alter the head/face. Each correction gets its own review and preservation checks.
R23 adds a 0.68 linear-albedo multiplier only to the active sash material;
before/after red/blue and multi-angle checks are saved. R24 uses the downloaded
folded ring as warm ivory matte cloth on the helmet rim, keeping its crown and
nasal guard. Both saved checkpoints preserve the original assembly and are
pending author appearance review. Packed scenes/backups are on D:; exact paths
and SHA hashes are in the round manifests/receipts. R24 donor source/license
identification is pending for distribution; no sprites or deployment.

**2026-10-04, R22 pointed/upturned boots:** reshape the existing shoe and sole
toe ends with a modest point and upward curl. Preserve ankle/heel/greaves,
stirrup fit, rig and the R21 reversed trouser accents. Saved checks pass;
multi-angle actual-material boot review approved by the author. The new
packed scene is on D: because C: ran short of space; `design_r22/manifest.json`
records its path/hash. Previous scenes and backups are retained.

**2026-10-04, R21 trouser accent reversal:** the author accepts R20's trousers
and asks to exchange their white and gold/yellow regions. Only two copied
shader color constants change; torso accents, team regions, matte weave,
model and R19 arm stay R20. Use the same combined R20 export team mask.
R21 static before/after and red/blue reviews are pending author approval.

**2026-10-04, queued Mameluke horse palette:** only five solid coat colors are
allowed: **white, chestnut, dark brown, black and grey**. No patterned coats.
This is specific to the Arabic Mameluke; do not inherit another unit's coat
palette. Recorded in `horse_palette.json`. Texture variants/render review and
game wiring are still queued; the R20 saved horse has not been recolored.

**2026-10-04, R20 trouser material:** use latest Downloads reference
`arabian-fabrics-001.webp` as the trouser pattern, with fixed ivory/yellow
motifs and remaining colors mapped to shades of team color. R20 wraps only
the two original trouser components in a copied shader; no poses or mesh/UV/
weight changes. Torso R18 and arm R19 remain. Use the combined 3D export mask
`Verified torso and trousers team mask R20`; appearance pending author review.
See `design_r20/README.md` and red/blue/detail reviews.

**2026-10-04, R19 left-elbow review:** the author accepts the R18 ivory/yellow
cloth appearance and requests a natural bend in the left elbow. R19 is a
separate static candidate with a calibrated elbow hinge, distal forearm twist
and preserved original fist. See `design_r19/README.md` and actual multi-angle
reviews. Appearance, right arm, sabre and original bind stay R18. Author review
of the new arm is pending; no new action, sprites or deployment. The current
wooden shield/hold remains rejected while the Seljuk/Turk shield filename or
link is being clarified. Do not revive earlier S2 approval as current selection.

**Newest requests, 2026-10-04:** add yellow and white to the textile motifs.
R18 retains team-colored fabric ground with woven ivory/yellow accents and
the existing matte finish. Static cloth review pending. The author also
rejects the current wooden shield and its grip, asking for the downloaded
Seljuk/Turk shield. Local searches identify the Seljuk helmet, but the shield
asset has not yet been positively identified; filename/link clarification is
pending. Correct shield and actual palm/strap fit remain required. R18 does
not change the saved equipment; cloth previews hide that rejected shield.

**Current material request, 2026-10-04:** use the latest geometric Arabic textile
on the padded torso fabric, add AI-generated woven detail and a matte roughness
map, and tint its ornament in shades of team color. R17 changes only that
copied 3D fabric branch, preserving R16 equipment/body/poses and original
gold/metal nodes. Actual red/blue and multi-angle static reviews are pending;
no sprite packing or game deployment.

**Preserved checkpoint, 2026-10-04:** R15 gold bindings are accepted for the static
look. R16 corrects the inherited shield hand using the accepted Cataphract R35
fist/carry and fits the earlier downloaded S2 round shield. Preserve R15 armor,
R14 helmet/skin and R10 sabre. This remains static appearance work; no animations
or sprite deployment. Older entries below describe the bounded review history.

**Latest weapon correction:** the scimitar is backwards in the hand. R9 reverses
the complete sabre 180 degrees about its actual longitudinal grip axis, keeping
the hand pose, handle center, native hand parent and all R8 art unchanged. Static
front/side/quarter author review pending. This is direction-only; it does not
complete the earlier inherited-hand repair request.

**Latest material/collar correction:** center the helmet, remove the collar
patch, and make armor match the helmet's nongold metal surface. R8 hides the
separate mail gorget, matches rider/horse plate armor and metal glove/boot
surfaces to sampled dark helmet metal, retaining the original plate normals.
Cloth and helmet gold remain untouched. The helmet keeps its original uniform
proportions and is aligned to measured upper-skull sections. Static review
pending; no sprites or game deployment. This supersedes leather-finish requests.

**Latest helmet correction:** original proportions MUST remain unchanged;
shrink the whole helmet uniformly. R6's nonuniform fit is rejected. `design_r7/`
starts from the original helmet retained in R5, using uniform scale and rigid
placement only. R5 belt removal and R4 sash remain. Static multi-angle author
review pending; no sprites or deployment. Other corrections remain pending.

**Latest belt correction:** remove the belt over the back as well as the
previously requested front strap. `design_r5/` masks the complete diagonal
front/back belt, buttons and buckle on a separate armor copy, retaining the
R4 fitted sash. Static author review pending; no sprite export.

**Queued follow-up corrections, 2026-10-03:** slightly less shiny dark leather;
remove the diagonal shoulder belt and collar patch; correct the inherited fist
and sabre orientation; fit the previously reviewed downloaded S2 plain round
shield; match horse armor to the rider's leather; replace shoulders, gauntlets
and boots with nordwar Fantasy scaled armor parts. Keep the original lamellar
chest. Local hand/posture corrections are now authorized in this private design.
These equipment corrections remain pending; source imports and selections are
preparation, not completed fitting.

**Latest isolated correction:** “Tighten the sash around the waist, make it
thicker on the hips and tighter towards the midriff belt area, and keep it
tighter on his body.” `design_r4/build_sash.py` creates a separate sash-only
review from R3, with a tighter upper waist and fuller hip folds following the
outer armor envelope. Original hands, pose, weapons and other gear are retained
only as checkpoints for this comparison, not certified as correct.

**Latest correction, 2026-10-03:** use the **original Cataphract body armor**, with
its existing lamellar plate pattern and detail, and make it **darker leather but
shiny**. The prior active scalloped scale material is rejected. `design_r3/`
restores the original material pattern/normals, changes the plate fields to dark
polished leather, and retains the R2 sash/sabre. Static author review pending.
This overrides the earlier scale-first draft below for the current review.

Arabian heavy cavalry named **Mameluke**, with saber and lance loadouts in an
even 50/50 pool. Intended role: strong against Bedouin camels and European
crossbowmen, nearly European Knight strength in melee and stronger than the
Cataphract. Exact stats and recruitment costs are not set by this art task.

Latest loose appearance reference:
`C:/Users/danjo/Downloads/06f6e8c59233621b48438a57217ca8c3.jpg`.
Use the illustrated rider's armored chest/shoulder appearance and cloth waist
wrap as guidance. The picture's labels, weapons, bow and full horse equipment
are reference material, not instructions to add every depicted feature.

The author's proposed armor donor is the **Varangian body/shoulder armor**.
Replace the prominent midsection belt appearance with a cloth wrap/sash.
The author wants to bring the Cataphract and Border Rider closer to completion
first, then reuse their finalized mounted body and animations. **Do not begin
new Mameluke animation work until that mounted baseline is identified.**

**Updated author direction, 2026-10-02/03:** keep lamellar and scale armor as
separate variants; develop **scale first**, with a realistically stylized brown
laminated-leather finish rather than shiny steel. Enlarge and fold/texture the
sash, use the actual sabre instead of the mace, replace the oversized eagle
helmet with the other helmet and identify the requested Seljuk shield. The
alternative helmet/shield identities have been asked of the author and remain
unresolved. `design_r2/` contains the partial leather/sash/sabre review; its
old helmet/shield placeholders are explicitly not corrected or approved.

The author now wants to branch the Cataphract and work on the appearance
while Cataphract/Border Rider completion continues. `design_r1/` is an isolated
static prototype in Git branch `art/mameluke-design`, based on a hash-frozen
current Cataphract R26 scene. This permits design/fitting work now; it does not
authorize new animation authoring or replacing the two source units.

## Latest bounded design corrections

R16 (`design_r16/`) transfers only the corrected Cataphract shield-side fist,
left-hand mask/skinning, wrist calibration and forearm roll to matching native
topology/rig. Keep original shoulder/elbow/wrist positions and unrelated poses.
Fit the original four-part S2 shield at 60 cm diameter with original PBR maps;
repair its imported constant transparency on a copy. Multi-angle equipped and
unobstructed hand/arm review pending. This is not complete action validation.

R15 (`design_r15/`) follows the author's acceptance of R14's helmet, skin and
armor appearance: turn the armor's leather edging into gold trim. Copy the
chest/shoulder and limb materials; select original brown bindings/lacing near
plate metal in verified UV fields. Preserve dark plates and padded cloth.
Give five separate horse-armor hem/seam meshes matching gold edging. Source
normal detail, geometry, UVs, weights, transforms, both rig poses and all
unrelated materials survive save/reopen checks. Static appearance accepted
2026-10-04; no new actions, sprite export or deployment.

R14 (`design_r14/`) follows the author's acceptance of the R13 nasal correction:
darken the skin further and lower the helmet a little more. Translate the
unchanged shared helmet mesh 8 mm down the anatomical head axis, retaining
its size and approved guard bend. Replace the existing source-atlas tint with
0.46/0.40/0.36 linear RGB. Static appearance accepted by the author 2026-10-04.
Nose clearance remains 10.89 mm and eyes remain clear at the new seat.
No motion or export validation.

R13 (`design_r13/`) supersedes R12's incomplete nasal correction. The author's
feedback exposed the integrated shell rim omitted from R12's two-piece overlap
check. A complete bounded guard selection now includes that rim; one broad
outward bend is applied from unbent reference coordinates with the top fixed.
557 nose-band ray samples show minimum signed forward clearance changing from
-14.77 mm to +12.53 mm; complete selected-region/head triangle pairs 174 to 0.
Helmet size/seat and all skin, beard, sword and other materials stay unchanged.
Static author review pending; no animation, sprites or deployment.

R12 (`design_r12/`) follows the author's face feedback: enlarge the helmet
uniformly 6% relative to R11, adjust its nasal guard for actual nose clearance,
and modestly darken the original face atlas. The guard's identified 612-vertex
region bends forward locally; crown proportions, source UVs, beard, sword,
rig poses and other materials remain. Static nasal/head intersections fall
from 166 triangle pairs to zero. Multi-angle review is pending author approval;
this does not establish motion clearance or authorize sprites/deployment.

R11 (`design_r11/`) restores the original Quaternius Dark skin and brown-eye
atlases on the unchanged base head and adds Quaternius's black-tinted CC0
beard. The formerly blank face used the coif material on head/eyes/brows.
Static front/quarter/side and mounted renders are saved for author review;
R10's sabre roll remains. Source assets, license, recipe and saved scene are
in `Mameluke_Quaternius_Face_Black_Beard_R11_2026-10-03.zip` in Downloads.

R10 (`design_r10/`) adds the requested 90-degree sabre roll to R9, around
the original handle axis and measured grip. The cutting side faces forward;
the mesh, textures, gold hardware and rider pose remain unchanged. Front,
side and quarter renders are saved for author review. The CRC-verified
Downloads backup is `Mameluke_Sabre_Roll_R10_2026-10-03.zip`. This is still a
static art candidate, with inherited hand repair and final shield pending.

## Candidate assets already reviewed

- Seljuk eagle helmet: `seljuk_helmet_review_r3/`, original textures, four views.
  The R1 fitted appearance was rejected as oversized; start with another helmet.
- Other helmet comparisons: `asset_review_r2/`. H3/H5 were rejected; H4 without
  its face mask remains an alternative. H13 is the Kulah Khud candidate.
- S2 plain round shield is acceptable; S1_2/S3 are alternatives. Final shield
  selection, size, finish and rider mount remain to be reviewed.
- `mameluke-saber.zip` is now prepared and fitted in `design_r2/`; original maps
  and source/license records are retained. The inherited mace is hidden.
- Recent `scimitar.zip` and `turban.zip` are present in Downloads but have not
  been evaluated or assigned to this unit.

## Technical starting point and next fitting pass

The Varangian donor is nordwar's **Viking lamellar armor**, recorded as CC BY 4.0
in `art/varangian/gear/_source/prepared/varangian_armour.json` and repository
credits. Its prepared armor and fitting helpers are specific to the Varangian
`Shared_Humanoid_CC0_Rig`, so reuse its meshes/materials deliberately; do not
assume the fitted file can be dropped onto any rider without recalibration.
Relevant loader: `art/varangian/gear/armour.py`.

1. Record the final mounted body, rig, horse and source commit chosen by the
   author. Keep existing units and their clips unchanged.
2. Build a separate Mameluke equipment candidate. Fit donor chest/shoulder
   pieces to that body and preserve its approved fists and limb proportions.
3. Identify the actual waist belt's geometry/material region before replacing
   it with the sash; preserve armor plates and shoulder straps. The wrap is an
   actual garment mesh, not a flat painted stripe. Its drape/tint are not yet
   approved.
4. Fit the lower armor around a seated rider. A split/overlapping lower skirt
   may be needed for thigh and saddle clearance; this is a fitting proposal,
   not an approved shape change to the Varangian armor.
5. Fit chosen helmet and medium round shield, then test rest, attentive idle,
   riding and each weapon action against actual gear/body geometry. Reused
   motion still requires visual review on this equipped unit.
6. Review 3D front/side/back views and clips before sprite rendering or export.

Proposed readability: team color on cloth sleeves and sash, with metallic
plates/mail retained. This color assignment and the horse's barding are not
settled. Static armor/sash/helmet design has begun in `design_r1/`; complete
action fitting, final weapons, animations and game integration have not begun.

Older general design notes mentioning a future Mamluk mounted archer are not
the current art brief. The current working weapon brief is saber/lance; no
bow equipment or ranged animations are added by copying this illustration.
