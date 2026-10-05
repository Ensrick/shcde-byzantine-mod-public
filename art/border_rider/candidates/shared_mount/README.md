# Shared cavalry mount review

**Current animation progress:** use
[ANIMATION_CHECKLIST.md](../../ANIMATION_CHECKLIST.md) and `../../CURRENT_ART.json`.
The dated round-one checklist below is historical; later sections and scoped
author approvals supersede its early pending statuses.

Author direction, 2026-09-30: Border Rider and Cataphract use the same horse
model, using the current Cataphract's nicer mount. Start with Border Rider
animations and review one item at a time.

## Contract for round 1

- Baseline horse: `art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend`,
  loaded through the existing `art/cataphract/b3/cat_horse.py::append_horse`.
- Preserve the Border Rider's current warrior outfit, cavalry bow, Chi-Rho
  shield, original hand geometry, spear sling, light saddle and reins.
- Change the horse body only; the Cataphract keeps its own armor and rider.
  Do not put heavy barding on the Border Rider.
- First action: existing mounted idle, all 32 phases. Do not simultaneously
  change the head-lowering timing, gestures, weapon grips or other actions.
- Use Cycles with the sprite lighting, actual team tint, multiple cameras.
  Report measured fit and any faults; numerical coverage is not author approval.
- No production source replacement, sprite export or game installation.

## Review checklist

| Border Rider action | Status on shared horse |
| --- | --- |
| Mounted idle / standing-shot horse loop | R2 rejected for wrist/elbow; R3 restored hold review pending |
| Ride / slower movement | Not reviewed |
| Standing bow shot | Not reviewed |
| Moving bow shot and independent horse/rider facings | Not reviewed |
| Spear melee / building attack | Not reviewed |
| Bow-to-spear entry and return | Not reviewed |
| Ordinary mounted death and held corpse | Not reviewed |
| Arrow death and held corpse | Not reviewed |
| Four horse coats, team tint, shadow, scale | Final checks after action review |

The Horse Archer carrier has no separate native dig, ladder or cheer block;
see `../../ANIMATION_COMPLETION_AUDIT.md`. These are not missing native slots.
Cataphract review follows separately, using this same body but its own kit.

`review.py` writes only ignored `_work/` outputs here. It reads source files
without saving them. It uses the existing light tack; the horse proof's heavy
gear is not appended. `proof` checks every idle phase and renders four views;
`loop` produces the full 32-phase two-view review. `compose.py` assembles the
native 71-entry idle table at 150 ms per entry (40 updates/s, six updates/entry).
This is carrier-table playback; it is not a new live-game trace.

## Round 1 result

32/32 phases checked and rendered from two cameras, plus four turnaround views.
Zero bow/horse triangle crossings; zero shield triangle crossings with the
horse, tack, quiver, case, bow, spear or visible rider. Foot-to-stirrup target
error below 0.001 mm. Left wrist maximum 2.86 degrees, resting right wrist
13.84 degrees under the existing grip diagnostic. Horse geometry reaches
13.1 mm below ground: retained and flagged, not a ground-contact pass.
Source file hashes match before and after the render. No eight-facing full-loop,
continuous collision or independent sprite-layer review yet. No author approval.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/review.py -ScriptArgs proof -Tag border_shared_mount_idle_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/review.py -ScriptArgs loop -Tag border_shared_mount_idle_loop
python art/border_rider/candidates/shared_mount/compose.py
```

Review files are copied to `art/border_rider/review/shared_mount_r1/`.
`border_rider_shared_horse_idle.gif` follows the native 10.65-second table.
`border_rider_shared_horse_all_phases.gif` shows all phases sequentially for
inspection, including 25–32 unused by that table; it is not native playback.
The existing independent four-coat work on this horse remains available for
the final appearance checks. Source attribution stays in the horse's existing
documentation and credits.

## Latest author correction: shield on bow arm

[R2 notes](ARM_SHIELD_R2.md) track the author request to carry the round shield
near the left elbow, hanging clear of the bow hand. The current isolated
candidate uses a smaller shield and an upright bow hold to fit that carry.
See `art/border_rider/review/arm_shield_r2/`; R1 and its saddle-mounted shield
remain unchanged. This is still an idle review, with shooting clearance and
the other actions pending. No game art was replaced.

**R2 rejected by the author:** the wrist and elbow look anatomically wrong.
Its numeric results did not establish a valid pose. [R3 notes](RESTORED_HOLD_R3.md)
restore the prior mounted hold and expose the arm without the shield. Original
rider maps are also missing; source colors were placeholders from the outset.

**Texture intake completed in R4:** [texture recipe](TEXTURED_HOLD_R4.md) applies
the downloaded Warrior maps in an isolated material-only review, with retained
UVs, patterned team-colored cloth and black beard. No production atlas changed.

[R5 quiver correction](QUIVER_R5.md) shortens and lowers the right-hip quiver,
aligning it with the thigh while preserving arrows, textures and the rider pose.
This is a separate review; retrieval, riding and suspension fittings remain pending.

[R6 resting-arm and padded-armor review](IDLE_PADDED_R6.md) keeps the accepted
shorter quiver and hand shape, moves the right arm outward/forward, and replaces
the mail/bracer shaders with matte brown fabric. The helmet is preserved. Review
stills and a two-angle idle loop precede sprite export; no installation yet.

The author accepted R6's right-arm and matte armor appearance, then identified
the left elbow clipping the torso. [R7 left-elbow review](LEFT_ELBOW_R7.md) brings
that elbow clear while turning the hand and bow together to retain the grip,
preserving the R6 right arm, finger poses and all materials.
R7's wrist alignment was rejected by the author: "His wrist is now bent the
opposite way." Its zero straight-wrist calibration diagnostic did not validate
the visible hand. [R8 wrist review](WRIST_R8.md) retains the elbow placement and
checks the actual wrist-to-knuckle alignment instead. Review and deployment
remain separate.

[R9 forearm review](FOREARMS_R9.md) responds to the author's next request for
slightly thicker arms. It expands the existing forearm sleeves locally while
retaining R8's poses, hand grips and materials. Preview/verification only;
author review pending, with no game sprite replacement.

[R10 loadout cleanup](LEFT_CASE_R10.md) removes the legacy left-hip box bow
case while keeping the fitted right-hip arrow quiver and R9 appearance.
Use its cleanup helper for subsequent previews/export so the old kit builder
does not reintroduce the retired placeholder. Review pending; no installation.

[R11 saddle/blanket review](SADDLE_R11.md) replaces the box saddle components
with a curved seat and rounded bows/flaps. The blanket uses the original trouser
pattern maps and fits to the shared horse. Stirrup/strap vertices and seat height
stay fixed. Review pending; no production sprite export or installation.

The author accepted R11's visible saddle/blanket appearance for continuation.
[R12 riding quiver](QUIVER_R12.md) keeps its right-hip mount and length while
giving it a wider oval opening, a tapered lower body and eight gently fanned
tails with shaped feather vanes. Original rider/saddle/horse meshes and textures
stay fixed; 32 sampled idle phases check the new quiver's contacts. Stills await
author review; this does not approve the inherited saddle interfaces or install
new sprites.

[R13 resting review](REST_ALL_ANGLES_R13.md) presents this same assembly through
the complete carrier idle table from eight directions. Camera/output changes
only; separate larger angle clips and a synchronized overview are generated
under `art/border_rider/review/rest_all_angles_r13/`. Review remains separate
from sprite export and installation.

[R14 bow facing](BOW_INWARD_R14.md) turns only the bow around its existing round
grip so the string faces toward the inner forearm. The hand, wrist, elbow,
fingers and all body motion stay fixed; dependent string/rein orientation follows
the attachment. The matched stills and updated eight-direction resting playback
are separate from the unchanged R13 review. Shield fitting and other actions
remain pending; no installation.

**R14 bow turn rejected:** the author says it turns the wrong way. Its proxy
target and contact passes did not establish the requested facing.
[R15 direction proofs](BOW_REVERSE_R15.md) undo that turn and show gentler/further
rotations in the opposite direction with the original hand/body unchanged.
Review these close-ups before another loop; no new animation or installation.

R15's turn was not visibly sufficient for the author. [R16 palm-facing bow
review](BOW_PALM_R16.md) makes a larger rigid turn plus a small tilt, keeping
the original hand/arm/fingers and grip centre fixed. The inner forearm is mapped
from actual wrist/knuckle/curl landmarks and an evaluated sleeve surface.
Close before/after views and a labelled diagnostic precede more playback.
All 32 idle samples clear the tested non-grip contacts; a fresh load confirms
unchanged bones and evaluated hand geometry. Facing awaits author review.
The [attachment-facing procedure](ATTACHMENT_FACING_REVIEW.md) records why the
old proxy failed and how to calibrate the actual anatomy/prop frames instead.

The author accepted R16's facing for continuation and requested a straighter
bow. [R17 upright review](BOW_UPRIGHT_R17.md) aligns the handle with character
vertical and makes a small clearance roll, keeping the same hand/arm and grip
centre. Matched close views and 32-pose contact/preservation measurements remain
separate from any sprite export. Appearance review pending.

R17's fist/grip appearance was rejected. [R18 grip correction](BOW_GRIP_R18.md)
finds deep handle penetration despite an unchanged hand, then aligns the whole
forearm/grip while preserving the original wrist/finger-local poses and fist
shape. It adds per-finger depth/contact checks inside the previously excluded
grip region, close actual grip views and a hand-only diagnostic. Review pending;
R17 is retained as rejected fitting evidence.

R18 was rejected for its still-mangled pinky. [R19 source-fist restoration](SOURCE_FIST_R19.md)
identifies an inherited unapproved B3 finger-wrap override, including about 53
degrees of extra pinky rotation. It restores the independently checked baked
standing fist, keeps the arm/wrist and all stored deform data. The bow mount
requires recalibration; a translation-only probe was rejected. A reusable fixed-digit helper prevents action edits from silently
reapplying the override. Idle coverage and static review remain separate from
unverified shooting/gaits and any production installation.

The author accepted the R19 fist for continuation. [R20](WRIST_INWARD_R20.md)
turns the wrist inward by 8 degrees, carrying the restored fist and bow together.
It preserves the shoulder/elbow and the neutral digit preset. Matched actual
renders show the slight bow lean from three angles; idle shape verification
remains distinct from pending action/equipment-clearance reviews.

[R21](ARM_LOWER_R21.md) follows the author's request for more tilt and a lower
arm. It lowers the left shoulder-to-hand chain 6 degrees while retaining elbow
flexion, then turns the wrist so the bow leans 14 degrees inward, versus R20's
8 degrees. The restored fist,
existing bow mount, kit geometry and other body poses remain protected. Three
matched static views precede further animation work or installation.

R21 was rejected for its apparent forearm stretching/detachment and insufficient
tilt. [R22](ELBOW_OPEN_R22.md) returns the shoulder to R20, opens the elbow angle
12 degrees at its fixed hinge, and gives the wrist/bow a stronger inward lean.
It adds explicit segment-length, tail/head connection and scale checks alongside
the source fist check. Actual sleeve/cuff appearance still requires visual review.

The author confirmed R22's inward wrist/bow tilt but found the arm movement
insufficient and requested removal of reins. [R23](LOWER_FOREARM_R23.md) preserves
that exact bow orientation, opens the elbow another 18 degrees, and removes
reins from candidate frame data. The before/after views now use R22 directly;
hand descent and empty-reins checks run through all 32 idle samples.

R23's actor-space wrist compensation was rejected. [R24](FOREARM_FOLLOW_R24.md)
keeps the same lowered hand and absent reins, but carries the wrist/fist/bow with
the forearm rotation. It preserves and checks the complete wrist-to-forearm and
bow-to-hand relative transforms, rather than freezing the global bow direction.

R24's forearm/wrist relationship was accepted for continuation.
[R25](REST_LOWER_R25.md) opens the elbow another 12 degrees, carrying the wrist
and bow, then adds a bounded 6-degree inward wrist/bow tilt for a lower rest pose.
Original fist, grip socket, gear and absent reins remain protected.

R25's rest position was accepted. [R26](REST_FIDGET_R26.md) softens the existing
coordinated idle around that neutral pose for slight breathing, settling and
fidgeting, with local wrists/digits fixed and both sprite-camera and close
Cycles looping previews at the existing carrier table timing. Review pending.

R26 was too subtle at game size. [R27](REST_FIDGET_R27.md) doubles rider/horse
motion together while keeping speed, pauses, rest pose and grip. It adds actual
world-space saddle position/orientation checks and a direct native-scale old/new
loop comparison. Review pending; no installation.


R27 was still too subtle for the author. [R28](REST_FIDGET_R28.md) retains the
approved R25 neutral and R27 saddle tracking, then adds a coordinated bow
readjustment and head glance. The elbow carries the rigid wrist/fist/bow;
matching native-size previews show the resulting silhouette change.
Review pending; no installation.


The author accepted R28 idle motion. [R29](TEAM_CLOTH_R29.md) adds opt-in team
dye to padded torso and the patterned saddle blanket green field, preserving
the cream/gold motif and texture. Material review pending; no installation.

[R30](HORSE_HARNESS_R30.md) follows the cleaner downloaded horse reference with
a fitted bridle, breast collar, rear/girth straps and small brass hardware.
Separate sagged reins connect the bit to the existing free right-palm socket
without moving the original hand. Five-angle fitting views, red/blue head
close-ups and a native-timed close idle loop are ready. First-pass author review
pending; rein routing and gait/contact/dynamics validation remain open. No install.

The author liked R30 and requested rear straps attached to the saddle.
[R31](REAR_SADDLE_R31.md) adds only two extensions to the real rear leather
flap corners, with actual evaluated strap endpoints and saddle anchors rebuilt
per pose. Four close angles and idle-phase proofs are ready; author review pending.
R30 geometry and the protected model/motion remain unchanged. No installation.

[R32](REINS_CLEAR_R32.md) doubles rein width, thickens the leather, turns the
flat faces toward the horse's sides and fixes the reversed Head-local/world
side guide. Full strap sections and actual neck triangle contacts are checked
in all 32 idle poses; close static/loop review pending. R31 saddle connections,
original hand/pose and other geometry/materials remain protected. No installation.

[R33](SELECTED_STANCE_R33.md) separates the accepted unselected relaxed/fidget
idle from a new static selected stance with the bow held higher. Original wrist,
fist and bow grip are carried by the elbow; horse and other gear remain intact.
Matched multi-angle review precedes selection-aware exact-tag/two-layer routing.
The native Horse Archer has one idle; this art candidate does not wire selection.

[R34](UPRIGHT_SELECTED_R34.md) corrects the attentive torso/head to sit upright,
superseding R33's posture claim. Connected spine/neck rotations carry the original
arms, bow and slung spear while preserving pelvis/legs and local wrists/fingers.
Four matched close angles and eight whole-figure views are ready for review;
the approved relaxed idle is untouched. Static art candidate, not installed.

[R35](MOVEMENT_R35.md) previews the existing gallop/seat body recipe with the
current rest arm/grip profile, team textiles and fitted harness. Side/game-angle
loops show the entire horse, hooves and tail. Movement review pending; attentive
R34 and approved relaxed R28 are unchanged. No sprite/runtime installation.

[R36](SHOOT_DIRECTIONS_R36.md) prepares 32 standing-shot phases in eight aligned
horse/aim directions on the current kit and original baked fists. Nine native-
timed GIFs and all-phase sheets are ready for review. Arrow/string/outfit
contacts remain recorded failures; this is not FINAL or game-ready. Independent
target directions, riding shots and shield fitting remain separate work.
Approved R28 rest and the separate attentive/movement files are preserved;
no installation.

[R37](SHOOT_SPLIT_R37.md) separates the current kit into native lower and upper
layers for all 64 independent horse-heading/aim combinations, standing and moving.
Per-heading motion previews hold the horse's direction fixed while varying aim;
the horse and shot clocks remain independent. The shared pivot is beneath the
seated pelvis. R36 contacts, severe torso turns, waist seam and shield fitting
remain review items. Headless preview only; no sprite packing or installation.

**R37 rejected:** author found the upper body detached in the lower aiming row.
[R38](SHOOT_ANCHOR_R38.md) corrects the transform order around 71 actual waist
seam vertices and records seat motion for independent upper/lower attachment.
This preserves the model, hands and existing shot/gait poses. The preview's
seat-following offset requires separate exact-tag runtime implementation before
deployment; arrow/string contacts and shield fitting remain pending.

**R38 author review:** the author approved the corrected attachment preview
("That looks good!"). This covers the shown torso/seat join, not unresolved
arrow/string contacts, severe rear aiming anatomy or in-game routing.

[R39 lance melee](../../review/melee_lance_r39/README.md) previews the existing
two-thrust action on the current shared horse and textured rider. Original
finger-local poses are retained, bow stowed, shield on the left forearm.
18-phase, three-camera Cycles review only; author approval and later export pending.

**R39 reins rejected:** the new harness still routed reins into the weapon
hand despite the legacy reins being empty. [R40](../../review/melee_free_reins_r40/README.md)
replaces only the actual visible rein mesh with a horse-fixed saddle drape,
preserving R39 poses, hands, lance grip and materials. Review pending; not installed.

[R41 underhand lance](../../review/underhand_lance_r41/README.md) is a separate
single-thrust candidate requested by the author. Palm-up grip, elbow underneath,
torso/shoulder wind-up and full recovery; original fists/meshes/materials and
R40 saddle reins retained. Three full-figure Cycles loops and close arm proofs
are ready. All 73 sampled lance/horse/body/outfit contacts are zero, wrist swing
at most 21.98°. Review pending; chosen one-strike duration is not yet mapped to
the native two-hit sequence. No export or installation.

**R41 grip rejected:** the author meant a traditional palm-down thrust.
[R42](../../review/traditional_lance_r42/README.md) restores the original forward
shaft socket and corrects the right arm, retaining R41's body motion/trajectory
and timing. Original fists, kit and saddle reins remain unchanged. Multi-angle
3D review pending; no export or install.

**R42 height rejected:** the author wants a lower weapon arm drawn back at the
hip, still palm down. [R43](../../review/hip_thrust_r43/README.md) lowers the grip
32 cm and solves the connected right chain around the original cupped fist.
True-side/front/three-quarter keys and full Cycles loops precede author review.
Fixed shaft fitting, original digits/meshes/materials and saddle reins retained.
Review candidate only; no sprite export or installation.

**R43 anatomy rejected:** the wrist guard ignored axial rotation and the elbow
solve used a guessed bone-X hinge. [R44](../../review/arm_controls_r44/README.md)
builds a separate native right-arm foundation with calibrated hinge, distal
forearm-twist skinning, constrained wrist/shoulder and locked original adapters.
Known-failure, direct-edit and fresh-saved checks precede visual review. No new
attack, sprites or install; left-arm/leg protection is outside this candidate.

**R44 foundation approved:** the author requested the whole arm and shoulder
drive a new low second jab. [R45](../../review/low_jab_r45/README.md) adapts UAL1
`Punch_Cross` through those native controls, with a belt-height palm-down grip,
shoulder reach and full recovery. Original fists, live clothing, textures and
saddle reins are preserved. Fresh-saved checks and actual multi-angle Cycles
previews precede author review. First attack and installed game files unchanged.

**R45 elbow/body rejected:** the author found the elbow twisted inward and wanted
more body motion. [R46](../../review/body_jab_r46/README.md) adds a chest-relative
elbow position/hinge guide, stronger donor-derived turn and lean across three
connected spine joints, and a reverse wind-up. R45 is retained as a failure
fixture. Original fist, mounts, geometry, textures, seat/horse and first attack
are preserved. Fresh-saved checks and matched Cycles comparisons precede review.

**R46 direction/pullback correction requested:** the author wants the spear aimed
slightly down, a straight forward thrust, and more draw-back before extension.
[R47](../../review/straight_jab_r47/README.md) holds the shaft near eight degrees
down through a longer low stroke. A small connected-spine anticipation/reach
overlay retains R46's human-authored donor turn underneath. Original fingers,
rigid palm fitting, live outfit, textures, horse/seat, native arm guards and first
attack remain preserved. Direction and continuity are separate gates; matched
multi-angle Cycles review is pending. No sprite export or installation.

**Current shield correction R51:** the author rejected the procedural shield
shown in R50. Use the exact approved Sentinel shield and all seven current paint
patterns from its `APPROVED_PATTERNS.json`. See
[the mounted red review](../../review/sentinel_shields_r51/README.md) and
`../../CURRENT_ART.json`. The saved R51 scenes carry the new assembly on the
native left forearm; body/horse/actions are preserved. For later review rebuilds,
reuse `sentinel_shields_r51.append_pattern(row)` and its returned fitting matrix
at the existing carrier transform, then rigidly parent its root to `lowerarm_l`.
Do not rebuild `chi_rho_shield.py` as the current visible shield. Old scenes and
previews remain historical checkpoints, not current equipment. Mounted grip and
full-motion contact review, shuffled runtime selection and export remain pending.
