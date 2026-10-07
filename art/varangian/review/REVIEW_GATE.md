# Varangian 3D review gate — 2026-09-29

**Author notes 2026-10-07 (Claude Code, Opus 5.5; hand-off to Codex in [../HANDOFF_TO_CODEX_2026-10-07.md](../HANDOFF_TO_CODEX_2026-10-07.md)):** stance R3 ([stance_fix_r3.py](danish_stance_fix_r1/stance_fix_r3.py), bc1913b6, left ankle roll removed): "The feet appear fixed!". One-handed walks R2: "Sword and axe walk look good", but "His shield is practically resting on his chest ... Give his left arm and his chest a little space"; on the [shield-space still](onehand_shield_space_r1/shield_space_preview.py) (arm 10 degrees forward, 6 out): "the shield is tilted too inward on the topside". Climb: "he's going to have to hold his axe, and close to it's head while climbing with the other three limbs"; on the [axe-in-hand still](danish_climb_axe_hand_r1/climb_axe_hand_preview.py) (climb R2 body, right arm re-solved to the approved stance grip, haft beside the right leg): "He's holding his axe too far out to the side while combing [climbing], looks like good deltoid exercise, not practical". Both stills are previews only; nothing saved or rendered as motion.

**Ladder climb R2, 2026-10-06 (Claude Code, Opus 5.5):** author (via the lead): "The feet/toes of the boots and knee placement is a little strange". [R2](danish_ladder_climb_r2/README.md) 39b8a70c replaces R1 before review. Knees now point the way the feet point: the Vanguard source runs 8-26 degrees outside its feet, R2 0.01, with each foot kept on its rung (0.12 mm) and turned at most 2.7 degrees. Toe joints flat (the source's constant 6.4 degree bend removed); they bend only while a foot pushes off a rung (left up to 22 degrees, right up to 14). Limb fit run twice so the loop closes (seam 0.02 degrees). Guard exception, this scene and its calibration copy only (lead approval 2026-10-06; no pelvis tilt): the author-approved human climb needs hip flexion beyond the native 60 degrees (normal human range about 120). Right hip flexion -60 to -107 (largest used -103.9, all 289 frames past native), left -60 to -77 (largest -73.0, 72 frames), left-wrist ulnar deviation 15 to 30 (need 33.1, the fist keeps 2.9 degrees). Every other axis and the right wrist stay native. Axe still crossing-free in all 289 frames; new Cloth bake with no stuck vertices or pops (bones 1.5, cloth 2.68). Leg proofs side and front in danish_ladder_climb_r2/_proof. PROPOSED; GIFs and leg sheets in Downloads; author pending.

**One-handed walk R2, 2026-10-06 (Claude Code, Opus 5.5):** author on the walks and stance (via the lead): "The feet/toes of the boots and knee placement is a little strange", "We'll need to go over all the movements again". Measured on the approved rest these walks start from: toe joints curled 6.4 degrees past bind, boots turned -0.8 (left) and -21.5 degrees (right) instead of evenly out, right knee 65 mm outside the hip-ankle-boot plane. [R2](onehand_walk_r2/README.md) keeps R1's donor, timing, upper body and weapon carry and rebuilds the legs: toe joints at bind in stance, bending only at push-off (up to 33 degrees) while the heel rises over the ball; flat boots at their bind orientation turned out 7.0 degrees each (measured on the mesh); knees held in the hip-ankle-boot plane (0.1 mm); pelvis height from a natural stance-knee target, so flat-stance knees 9-18 degrees (R1 33-45 at loading), swing 78, bob 3.7 cm. New leg close-ups (front, side, below the belt) showed the trouser thighs piercing the quilted skirt (also in R1): the front skirt panels now follow their thigh part of the way (walk copies only, shape keys). Sword 300906a0, axe 1aa9433b. Fresh-reopen checks: weapon/body crossings 0, nearest weapon-to-leg 75 mm (sword) and 60 mm (axe), mantle/skirt 0, loop seam 1e-6; pop detector largest 2.44x (heel-strike foot roll), skirt 1.4x, cloak and props at most 1.5x. GIFs at every frame for game, close, side and both leg close-ups, inspected frame by frame. PROPOSED; author pending; R1 superseded; no export or install.

**Ladder climb R1, 2026-10-06 (Claude Code, Opus 5.5):** [R1](danish_ladder_climb_r1/README.md) 583034f4: the Vanguard's approved R94 climb (45e29d18) on the deep red cloak appearance (f4a0a2b7), same lean, timing (288 frames at 60 fps, two rungs) and root travel; body and fingers copied, limbs fitted into the native controls (max hand/foot miss 0.9 mm and 2.9 degrees). The native hip-flexion guard cannot reach the climb (right hip 65-101 degrees in every frame; the foot missed by 272 mm), so this scene alone widens hip flexion to 110 and wrist ulnar deviation to 30. Greataxe slung on spine_03 across the back shield beside the boss, head behind the right shoulder, blade turned 30 degrees back: zero triangle crossings with every visible mesh in all 289 frames. Cloak re-baked with native Cloth over four cycles, no wind; the drape does not repeat, so the second half eases into the previous cycle for a seamless loop (at most 1.5 mm/frame added). Every frame inspected; pop detector top ratio 1.5 (bones, props), 3.05 at the edge of a seven-frame mantle swing. Shoulder wrap rides up under the helmet mail (up to 594 crossing pairs). PROPOSED; GIFs in Downloads; author pending.

**One-handed walk R1, 2026-10-06 (Claude Code, Opus 5.5):** walk for the sword-and-shield and one-handed-axe loadouts, one shared body motion, each with its own weapon. [R1](onehand_walk_r1/README.md): Quaternius UAL2 Walk_Carry_Loop (CC0, the donor of the approved Danish walk R3, native 2.0 s cycle) fitted to native guarded legs on copies of the approved rests (sword: helmet_bright_r2 f601c05e; axe: outward_head_r2 ff9f862d). Gait made symmetric (each side averaged with the mirrored other side, ankles move at most 10 mm); pelvis raised within 65 % of the leg reach (knees 14-79 degrees, bob 7.6 cm; R3 14-79, 8.5 cm); the relaxed stance's 13 degree pelvis turn removed; chest counter-rotates 2.5 degrees, head steady. Approved arms, closed fingers and grips, with a 9 degree sword-arm and 3.5 degree shield-arm swing; the rest carry crossed the right shin at frames 16-44, so the weapon arm is carried 5 degrees wider and turned 12 degrees out (wrist unchanged; nearest weapon-to-leg point 89 mm sword, 69 mm axe). Fresh native Cloth cloak (no wind) baked over ten cycles; the cycle closest to its predecessor is kept and its last 15 frames cross-fade into it. Sword e8fe893c, axe 8c58c9ff. Fresh-reopen checks: native guards and rest bind intact, loop seam 1e-6, flat-stance ground speed 0.620 m/s for both boots, weapon/body crossings 0, shield/upper-arm armour up to 43 pairs (rest 39). Pop detector: largest 2.34x (heel-strike foot roll), cloak and props at most 1.3x. GIFs at every frame (game 30 degrees, close three-quarter, side) inspected frame by frame, seam included. PROPOSED; author pending; no export or install.

**Greataxe stance correction, 2026-10-06 (Claude Code, Opus 5.5):** author: "The feet/toes of the boots and knee placement is a little strange", "We'll need to go over all the movements again"; on R1: "Straighten his posture a bit more. His legs are too bent. Doesn't look like the flat of his boots rest on the ground right". Measured on the approved standing pose: knees bent 37-40 deg and 6-10 cm outside the hip-ankle line, toe joints curled 6 deg past rest, feet yawed the same way, head 9 deg forward. [Stance R2](danish_stance_fix_r1/stance_fix_r2.py) 5df1240b: knees 5-7 deg and over the feet, soles level (pitch and roll under 0.3 deg, toe/heel within 1 mm), toes at rest, feet turned out about 11 deg each, trunk 3 deg and head 3 deg, right foot moved from 9 cm out/7 cm back to 6 cm out/2 cm back of the hip, pelvis up 46 mm. Static stance proposal; once approved every greataxe movement is redone on it. PROPOSED.

**Arrow death R2 approved, 2026-10-06:** author: "Excellent." for the displayed R2 (65680f6e), death B. Motion approval only; render, install and in-game verification remain.

**Arrow death R2, 2026-10-06:** [R2](danish_arrow_death_r2/physics.py) 65680f6e: ragdoll from frame 2 with the melee R4 joint setup, no grip (the axe drops from his hands at once), a brief chest force field (2000, frames 2-6) instead of keyed velocities, chest arrow placed by the no-crossing search. Every frame 0-31 inspected; pop detector leaves only the axe and head landing. Earlier keyed kick used m/frame by mistake (27 cm one-frame jump) and was replaced before review. PROPOSED; GIFs sent; author pending.

**Danish deaths, 2026-10-06 (Claude Code, Opus 5.5):** author: disease is the third death, "the exact same animation as melee death but without the blood splatter"; no unit needs a ladder fall (DESIGN.md). [Melee death with blood R1](danish_melee_blood_r1/blood.py) 96f7030a: approved R4 plus a blood pool under the head and neck (spreads from 1.5 s) and spatter drops; r1a was fully hidden under the corpse. Arrow death R1 rejected: "That arrow death is terrible ... When he gets the arrow, he should immediately ragdoll and the weapon should fall from his hands". R2 in progress: limp ragdoll from frame 2, no grip, a brief force field at the chest instead of keyed velocities (which read as one-frame jumps).

**Forward melee death R4 approved, 2026-10-06:** author: "Excellent!" approves the displayed R4 (fd93c652): eased chest-blow recoil, hang, slump and ragdoll fall with the axe knocked loose, for death C (melee kills). Motion approval only; roll/shield-over-body notes, contact review, phase mapping and runtime remain. [R4](danish_forward_death_r4/physics.py).

**Forward melee death R4, 2026-10-05 (Claude Code, Opus 5.5):** author on R3: "That hit is something terrible, It looks like a jumpcut. Start over and do it right". R3's strike snapped into Hit_Chest's impact pose in 1.5 frames at 1.5x (axe jumped 297 mm in one frame) and the review GIFs sampled every 6th frame. [R4](danish_forward_death_r4/physics.py) fd93c652: Hit_Chest at 1.0x, blow driven in over frames 1-6 on a sine ease-out with head and neck one frame behind, hang 6-11 with an eased partial recovery, Hermite slump 10-18 ending at the speed the ragdoll continues with, ragdoll handoff moved from frame 12 to 18; shoulder limits kept inside the native range (arm fit error 115 to 51 mm, floor lift 101 to 47 mm); right arm smoothed through the grip release (frame 30). Every frame 0-36 inspected; a pop detector over 163 frames leaves only physical events (axe bounce, hand landing). Down by about 1.4 s; he then rolls onto his side, one boot swings up briefly at 1.6-1.9 s, and the shield ends upright over him. Saved checks, contacts, preservation pass. GIFs at every 2nd frame plus an every-frame strike strip sent. PROPOSED; author pending; no export or install. R3 (fa102123) superseded.

**Forward melee death R3, 2026-10-05 (Claude Code, Opus 5.5):** author on R2: "That's more like he had a heart attack, can we make it seem like he took a strike first?". [R3](danish_forward_death_r3/physics.py) fa102123: R2's loose ragdoll and knocked-loose axe, with a struck onset from Quaternius UAL1 Hit_Chest (CC0, GLB 69591853), retargeted to the shared humanoid and layered on the approved carry for pelvis, spine, neck and head at 1.5x: impact pose at frame 2-3.5 (head 307 mm back), partial recovery to the handoff at 12, then the ragdoll. Hit_Head was too slight, Hit_Knockback throws him backward, Death01 is a slow hunch; all three rendered for audition. Down by about 1.2 s; grip breaks frame 24; saved checks, contacts, preservation pass. PROPOSED, GIFs inspected and sent; author pending; no export or install. R2 (33fbe1aa) superseded.

**Forward melee death R2, 2026-10-05 (Claude Code, Opus 5.5):** author on R1: "He's a bit too stiff, we need the arms, legs and weapon to naturally fall". [R2](danish_forward_death_r2/physics.py) 33fbe1aa: ragdoll limits set to the rig's native guards (shoulder, hip, ankle), spine +-15 per segment, wrists +-30, neck +-15, lower damping; axe mass centre toward its head; right-hand grip breaks when the axe strikes the ground (frame 24) and the axe tumbles 177 degrees; 12 degree tip, 1.05 m/s shove. Measured travel vs R1: knees 15 to 110, shoulders 47-62 to 82-103, trunk 24 to 47, wrists 9 to 37 degrees. Down by about 1.5 s. Saved checks, contacts, preservation pass (floor +1 mm). The strapped shield ends flat on top of him and hides much of the body. PROPOSED, GIFs inspected and sent; author pending; no export or install. R1 (5df4e278) superseded. Lessons: art/LESSONS.md.

**Danish deaths re-assigned, 2026-10-05 (Claude Code, Opus 5.5):** author on R2: "that's actually better for the arrow death, if we put an arrow in him. The forward fall will work better for melee". [Arrow death R1](danish_arrow_death_r1/build.py) fcda90c9: R2 motion unchanged plus a 44 cm chest arrow built like Vanguard R95 (8.5 cm embedded, parented to spine_03); 90 entry points searched, the chosen one crosses no other part in any of 163 frames. [Forward melee death R1](danish_forward_death_r1/physics.py) 5df4e278: R2 pipeline with a 16 degree forward tip and 1.35 m/s shove; attempt 1 (6 degrees, 0.36 m/s) stalled kneeling for 2 s and is kept as Rejected_Kneel_Stall_Forward_Death.blend; four physics variants compared, face-down by about 1.2 s; saved checks, contacts and preservation pass. He rolls partly onto his side, so the strapped shield stands tilted over the body in the game view. Both PROPOSED, full three-view GIFs inspected and sent; author pending; no export or install.

**Current Danish ragdoll/cloth fall R2, 2026-10-05:** 646afdc4, complete actual Bullet fall and fresh native Cloth, full three-angle motion/five-angle phases inspected. Author pending; armor/garment contacts and runtime acceptance remain. R1 keyed fall superseded by explicit physics correction. Prior approvals protected. Prop-follow v2 splits the bound: translation within 2e-5 m; axe rotation 3.15e-5 at three half-frame samples (curve interpolation, about 0.002 degrees) within 1e-4. Workbench check: integrity ok, review package not ready only because of the measured contact_geometry failure. Finished by Claude Code (Opus 5.5) from the Codex hand-off. [Evidence](danish_death_physics_r2/README.md).

**Superseded the same day (Claude finished the render, packaging and seal; see the entry above). Stopped Varangian ragdoll/cloth R2, 2026-10-05:** Native646afdc4, actual Bullet fall plus fresh Cloth, saved checks complete; current full motion rendering deliberately stopped at author request. No current GIF delivery/author approval/export. R1 keyed death superseded; old R2 GIFs are stale d5aee214. [Claude handoff](../collaboration/CLAUDE_HANDOFF_2026-10-05.md).

**Current Danish backward melee death R1, 2026-10-04:** complete human-source reaction/fall/settle on approved deep-red outfit; native8973c140,full multi-angle previews inspected,author pending. Approved cheer/color and earlier motions protected. Garment/source adaptation/runtime limitations separate. [Evidence](danish_death_r1/README.md).

**Latest author verdict, 2026-10-04:** "Ok, good! next!" approves the displayed Danish victory cheer R1 (0f5d2d9f) and deeper red cloak R1 (f4a0a2b7). Motion/color approval is recorded separately from garment fitting and untested runtime transitions. Existing approved actions remain protected. Next unapproved carrier family: deaths, one complete fall at a time. [Cheer](danish_cheer_r1/README.md), [cloak](danish_cloak_deep_red_r1/README.md).


**Approved Danish victory cheer R1, 2026-10-04:** complete lift/hold/return on deep-red cloak; guarded coupled early arm clearance. Native0f5d2d9f,full previews inspected; author "Ok, good! next!" approves displayed motion and deeper red cloak. Relaxed R3 motion/70degree axe angle approved separately; garment/runtime notes remain. [Cheer evidence](danish_cheer_r1/README.md),[color comparison](danish_cloak_deep_red_r1/README.md).

**Relaxed idle R3 approval, 2026-10-04:** author approves displayed idle/70degree axe orientation: "Good, next!". The requested deeper red cloak correction is now approved separately: "Ok, good! next!". Motion approval remains recorded independently.

**Approved Danish relaxed axe orientation R3, 2026-10-04:** author requested another30degree counter-clockwise axe turn viewed from above and then approved the displayed complete loop: "Good, next!". Only rigid axial weapon track changed; complete body/outfit/digits protected. Nativeacd5f409,361pose/native checks and31axe/kit samples. [Evidence](danish_relaxed_axe_angle_r3/README.md).

**Current Danish relaxed axe orientation R2, 2026-10-04:** author requests40degree counter-clockwise axe turn viewed from above. Only rigid axial weapon track changed; complete body/outfit/digits protected. Native2bc76d99,361pose/native checks and31axe/kit samples; full previews inspected, author pending. [Evidence](danish_relaxed_axe_angle_r2/README.md).

**Current Danish relaxed idle R1, 2026-10-04:** next complete loop after alert idle R1 approved. Native8e8a89a9; quiet three-second relaxed loop, grounded axe and free arm/current outfit. Complete previews/native/preservation checked; author pending. Approved walk R3,horizontal R21,sprint R8,alert idle R1 protected; garment/runtime fitting notes retained. [Evidence](danish_relaxed_idle_r1/README.md).

**Current Danish alert idle R1, 2026-10-04:** next complete action after sprint R8 approved. Natived804d1a9; quiet three-second two-hand loop on original alert stance/current outfit. Complete previews/native/preservation checked; author approves displayed idle motion: "Ok good, next!". Approved walk R3,horizontal R21,sprint R8 protected; garment/runtime fitting notes retained. Next: relaxed breathing loop on current outfit. [Evidence](danish_alert_idle_r1/README.md).

**Current Danish sprint across-body carry R8, 2026-10-04:** correct the complete carrying pose after R7/context rejection. Native37bfc92b; lower across-body hold, moderate right head rise and bent downward elbow; complete body/gait preserved. Full previews/native contacts/preservation inspected. Author approves displayed sprint motion/carry: "Ah, finally, good. Next animation!". Approved walk R3/horizontal R21 retained; garment/runtime fitting deferred. Next unapproved complete loop: two-handed alert idle. [Evidence](danish_sprint_carry_r8/README.md).

**Current Danish sprint moderated carry R7, 2026-10-04:** reduce displayed R6 inclination while retaining bent downward elbow/close hand. Native8c161862; complete body/gait preserved. Full previews/native contacts/preservation inspected; author rejects the carry and context interpretation. R8 is correcting the complete across-body hold with moderately raised right head and bent downward elbow. Garment/runtime notes retained. [Evidence](danish_sprint_moderate_r7/README.md).

**Current Danish sprint bent elbow R6, 2026-10-04:** author rejects R5 angle/outstretched right arm. Native445c4485; visibly raised axe, closer right palm and bent downward elbow. Complete body/gait protected, full previews and native preservation inspected. Author finds inclination a bit too much; carrying idea accepted in direction, moderation R7 in progress; garment/runtime notes retained. [Evidence](danish_sprint_elbow_r6/README.md).

**Current Danish sprint axe angle R5, 2026-10-04:** modestly raised right-side axe head from R4; body/shoulder/lower gait and close carry protected. Nativea1402b1e; complete previews/native contacts/preservation reviewed, author requests a clearly higher axe and bent downward right elbow; R6 in progress. Garment/runtime notes remain. [Evidence](danish_sprint_angle_r5/README.md).

**Current Danish sprint carry R4, 2026-10-04:** author requests more shoulder/weapon rotation, closer hold and elbows down after R3 joint-appearance rejection. Native36064be1; stronger stride counterturn and coupled guarded closer/flatter carry with downward elbows and shaft axial compliance. Complete loops/geometry/preservation inspected. Author requests a modestly higher right-side axe angle; R5 in progress; inherited garment/runtime notes remain. Approved walk R3/R21 protected. [Evidence](danish_sprint_carry_r4/README.md).

**Current Danish sprint weight shift R3, 2026-10-04:** author corrects last displayed R2 for left lean and asks leg-coordinated arms/axe. Native06991d87; small alternating torso tilt, centered shoulder counterturn and delayed two-hand carry compliance; root/pelvis/legs/time protected. Complete loops/contacts/preservation reviewed. Author requests stronger shoulder/weapon rotation, closer hold and downward elbows; R4 in progress, inherited garment/runtime notes retained. Approved walk R3/R21 untouched. [Evidence](danish_sprint_weight_shift_r3/README.md).

**Current Danish sprint R2, 2026-10-04:** author requests flatter sprint and visible upper body after R1 bounce/stiffness rejection. Original human Sprint_Loop rebuilt at24frames/30fps, stabilized pelvis/whole guarded legs and source-driven torso/coupled carrying arms. Nativea6002cd3; complete quarter/game/side loops and contact proofs inspected. Author requests less left lean and footfall-coordinated arms/axe; correction R3 in progress; garment/runtime travel notes retained. Approved R3 walk/R21 preserved. [Sprint evidence](danish_sprint_r2/README.md).

**Rejected Danish run/jog R1, 2026-10-04:** next unapproved locomotion after R3 walk approved. Nativef8f0b41a; actual human Sprint_Loop slowed20 to32frames, upright pelvic baseline, native guarded whole legs, source skin-based stance/flight and soft two-hand carry. Full quarter/game/side loops, eight six-angle phases and contact proofs inspected. Author requests revision for bouncing and stiff upper body; flatter sprint R2 in progress. Inherited garment/static-cloak and runtime travel/cadence fitting remain. R3 walk/R21 horizontal approvals preserved. [Run evidence](danish_run_r1/README.md).

**Current Danish upright walk R3, 2026-10-03:** author requests straighter walking. Frozen R2 93bbca3b; native3aa4a532. Reduced knee crouch through7.7 to30mm pelvis rise/whole native leg fit; damped chest pitch, steady gaze. Soft arm carry and ankle positions/timing retained. Full quarter/game/side loops, eight six-angle phases and actual contact proofs inspected. Author approves displayed R3 walking motion: "Good, next". Inherited garment/runtime cadence notes retained. R21 approval preserved. [R3 evidence](danish_walk_upright_r3/README.md).

**Previous Danish walk upper-body R2, 2026-10-03:** author finds upper body stiff. Frozen R1 a565c67a; native 93bbca3b. Source-driven spine/head motion and coupled native arm carry; chest span1.29 to11.25degrees, original root/pelvis/legs/timing retained. Complete quarter/game/side loops, eight six-angle phases, matched and uncovered proofs inspected. Author requests straighter posture in R3; inherited garment fit/runtime cadence pending. Approved R21 preserved; no sprites/install. [R2 evidence](danish_walk_upper_body_r2/README.md).

**Previous Danish greataxe walk R1, 2026-10-03:** next unapproved action after displayed R21 horizontal motion accepted. Native a565c67a; complete human carry-walk fitted to original guarded legs, current upright two-hand axe carry/back shield retained. Three full production loops and eight six-angle phases inspected;241native/grip/sole,31axe/kit,121arm/chest samples. Original left cuff/static garment fitting retained; walking travel/cadence alignment pending, measured low toe drift44.6mm at inferred speed. Author requests softer upper body in R2; R1 motion is not approved. No sprites/install. [Walk evidence](danish_walk_r1/README.md).

**Current Danish horizontal arm drive/acceleration R21, 2026-10-03:** author requests arms participate and strike accelerate. Frozen R20 3efa273f; final 9186157b. Both original native arms fitted to10degree shoulder-relative cutting arc; right elbow opens into cut. Whole-body/step/arms/weapon share accelerating phase map; primed elbow/deeper backswing retained, step remains after drive begins. Actual later angular speed11.01times early drive. Complete close/game/side loops, eleven six-angle phases and matched cut inspected;177native/grip/sole,89hard-kit,177each-arm/chest,353scope samples. Author approves displayed R21 motion: "Good! Next". Inherited guard/garment fitting remains deferred; R9 overhead untouched; no sprites/install.

**Previous Danish horizontal ready elbow R20, 2026-10-03:** author requests a modest right-elbow bend in preparation on displayed R19. Frozen1446ce89; final3efa273f. Complete native right-arm fit with60mm priming slide adds9.73degrees of actual elbow flexion, original arm/grip restored by44. Whole-body wind-up/drive, delayed step, cadence, left arm/legs and blade world path retained. All three complete decoded loops, ten six-angle phase sheets and matched elbow proof inspected;177native/arm,89hard-kit,353scope samples. Author requests arm contribution/acceleration in R21; no whole-action approval inferred. Inherited garment fitting deferred; R9 overhead preserved; no sprites/install.

**Previous Danish horizontal backswing/smoothing R19, 2026-10-03:** frozen R18 d9c7500f; final 1446ce89. Author requests deeper backswing and smooth movement.24-degree priming shoulder coil, unchanged native arm/grip paths, synchronized eased88-frame cut/recovery; preparation planted until forward drive. Full close/game/side loops, ten six-angle phases, matched prime and unobstructed proof inspected.177native/arm,89hard-kit,353mapped-source samples; native half-frame step reduced37.0%. Author requests the ready-elbow bend in R20; no whole-action approval inferred. Inherited garment fitting deferred. R9 overhead preserved; no sprites/install.

**Previous Danish horizontal step timing R18, 2026-10-03:** author: "Don't have him step forward till he swings". Frozen R17 f3c321b5; final d9c7500f. Supporting hips/feet wait through preparation, step with the forward cut, catch up at42; shoulder orientation/height, arms/grips, entry and recovery preserved. Full close/game/side loops, ten six-angle phases and matched timing comparison inspected. 161 native/arm samples,81hard-kit samples and321 upper-preservation samples pass. Author says "Ok", requests deeper backswing/smoothing in R19; delayed-step relation retained. Inherited garment fitting deferred. No sprites/install.

**Previous Danish horizontal elbow-space R17, 2026-10-03:** author: "That's still pushing his right arm a bit too close into his body, we're very close to having this one right". Frozen R16 00ae52fa…; body/legs/left arm/time protected, right-chain/grip correction to give the elbow more space. Fixed-palm elbow probe limited by native wrist/twist guards; forward two-hand probe rejected for socket error. Final method retains the axe path and extends right grip 60mm toward head. Final f3c321b5… opens actual elbow about3cm outward/2cm forward with body/legs/left arm/time and axe path preserved. Complete close/game/side loops, nine six-angle phases and matched arm comparison inspected; 161 scoped native/arm sweeps and321 protected-motion comparisons pass. Author requests delayed step in R18; no separate arm approval inferred. Inherited garment fitting deferred. Original appearance/fingers/guards and R9 overhead protected; no sprites/install.

**Previous Danish horizontal right-arm correction R16, 2026-10-03:** author: "That's good except his right arm slides down a bit too much and ends up in his body". R15 step, whole-body turn and acceleration accepted; right-arm slide requires change. [R16](danish_horizontal_arm_clearance_r16/README.md) freezes R15 1cee283d… and protects every body/root/leg/left-arm/time channel, fingers, rig, guards and outfit. Final 00ae52fa… reduces right-hand slide by 12cm, clears right bracer/chest at all 161 half-frame samples, and preserves approved body/legs/left arm/time data exactly. Complete close/game/side sequences, eight six-angle phases and matched arm proof inspected. Author requests more right-arm space in R17; inherited upper-garment and static-cloak fitting deferred. R9 overhead preserved; no sprites/install.

**Previous Danish horizontal step/turn/acceleration R15, 2026-10-03:** author requests the new research be followed, a stronger whole-body step/turn and natural acceleration. [R15](danish_horizontal_acceleration_r15/README.md) preserves the R14 checkpoint, original outfit, complete arm/right-leg coordination, fingers and native guards. Final 1cee283d… has a 740 mm / 110 mm right step, hips -34 to +54, shoulders -66 to +102, coherent accelerating cut/braking/recovery. 321 fresh saved samples and 81 hard-kit tests pass; all three decoded loops and eight six-angle phases inspected. Author accepts step/body-turn/acceleration, requests correction of right-arm slide into torso. Inherited static cloak deferred (6/9 garment phases). R14 requested for revision, not approved; R9 overhead preserved. No sprites/install.

**Previous Danish full-body strike R14, 2026-10-03:** author rejects R13 for
insufficient stepping/shoulder drive, raised left elbow and a sinking right side.
[R14](danish_horizontal_full_body_r14/README.md) permits stronger outward right
step, coordinated root/hips/spine and complete limb fitting, preserving original
asset/rest/fingers/sockets/native guards and guard endpoints. Final native scene
b24bc4b7… passes 321 fresh quarter-frame source/native/grip/loop samples. Right
step is 700.083 mm forward / 85.336 mm outward; shoulder turn spans 150 degrees.
Left elbow stays at least 170.701 mm below shoulder; shoulder height difference
is at most 4.576 mm. Shaft/kit contacts are zero at 81 integer-frame tests; actual
minimum boot sole is +0.170 mm. Close/game/side loops, all decoded frames, all five
six-angle phase sheets, unobstructed arm pose and matched comparison are complete
and inspected. Author review pending; static cloak provisional.
Preserve R9 overhead. No sprites or installation.

**Previous Danish low body-driven horizontal chop R13, 2026-10-03:** author
responds "That's pretty good" to the larger step, then requests a lower,
cleaner horizontal chop driven by hips and shoulders, with less hand travel
to the haft's bottom. The R12 curled trajectory is rejected; larger step
accepted in principle. [R13](danish_horizontal_body_chop_r13/README.md)
preserves R12's foot targets/root travel and original outfit/rig/fists/sockets.
Coordinate torso and complete arms, refit legs, revise grip/blade trajectory.
Close/game/side loops, all five six-angle phases, unobstructed arm pose and
matched comparison are complete and inspected, including all decoded frames.
321 fresh reopened poses pass protected source/native guard/grip/loop checks.
The actual blade-height range is 0.550 mm; shaft incline is 6.87–6.92 degrees,
with only 0.426 degrees of variation relative to the shoulder line during the
drive. Physical grip miss is at most 0.652 mm. The preserved right step measures
600.058 mm; minimum sole height is +0.170 mm. Axe/armor/mail/pants/back-shield
triangle contacts are zero at all 81 integer-frame tests. Subsequently rejected
for insufficient whole-body drive, raised left elbow and right-side collapse.
Static cloak fitting provisional. Preserve R9 overhead. No sprites or installation.

**Previous Danish longer right-step correction R12, 2026-10-03:** author:
"That's barely a step, no no no. More" R11's short step is rejected. The
[R12 candidate](danish_horizontal_long_step_r12/README.md) increases right-foot
travel and carries the hips forward, preserving body/arm rotations, fingers,
grips, horizontal cutting plane, timing and outfit. Native leg chains and root
translation may change. Close/game/side loops, matched step comparison and
multi-angle phase sheets are complete and inspected, including decoded motion.
321 reopened poses pass guarded asset/limb/grip/loop checks. Actual right step
is 600.050 mm; minimum sole height +0.185 mm; planted toe drift 0.520 mm.
Active axe-head height range stays 1.714 mm; sampled axe/armor-mail contacts
are zero. The rejected R11 short step fails the same long-step travel test.
Larger step accepted in principle in the R13 request above; curling arm/axe
trajectory rejected. Preserve R9 overhead. Cloth fitting remains provisional.

**Previous Danish horizontal right-foot correction R11, 2026-10-02:** author:
"That's the wrong foot to use for that swing." R10's left lead is rejected.
[R11](danish_horizontal_right_step_r11/README.md) uses the right forward step,
left rear pivot and lateral weight transfer toward the right lead leg. Preserve
R10's arm/torso rotations, original fists, rigid grips, horizontal blade path,
timing and source outfit. Close/game loops and matched front/side step comparison
are ready. 321 saved samples pass guarded anatomy, asset preservation and loop
checks; right toe advances 259.945 mm and left toe stays near its original pivot.
Minimum sole support is +0.182 mm; active blade-height range remains 1.714 mm.
R10's rejected left lead fails the same explicit right-lead test. Author review
rejected for insufficient step size by the R12 request above; static cloth
fitting remains provisional. No sprites or installation.

**Previous Danish horizontal correction R10, 2026-10-02:** author requests a step
and lower-body drive, a horizontal strike throughout, and more turn into the
swing. [R10](danish_horizontal_step_r10/README.md) isolates that correction from
R8 and the accepted-in-principle R9 overhead. The axe head follows a level arc;
the shaft keeps a consistent incline and the blade edge follows the horizontal
cut. Native guards and original fists are protected. Close/game loops, six-angle
phases and matched contact comparison are ready. At 321 saved samples the head
height range is 1.714 mm, cutting-plane error ≤0.0741°, shaft socket miss ≤2.527 mm
and full loop difference 5.96e−7. Sampled axe/armor-mail contacts are zero at all
81 integer frames. Static cloak contacts and small boot/pivot fitting details
remain provisional (see exact coverage in R10 README). The left lead is rejected
by the subsequent foot correction above; no blanket approval of the other motion.
No sprite export or installation.

**Current Danish overhead correction R9, 2026-10-02:** R8 horizontal is deferred:
"isn't bad, but we'll revisit it." R8 overhead is rejected for insufficient
body use/high preparation and a blade that changes orientation in the hands.
Author requests both hands swinging overhead, body extension, a heavy chop,
stable cutting alignment, and suggests stepping with the chop. The isolated
[R9 candidate](danish_overhead_extension_r9/README.md) preserves R7 outfit,
original fingers and native anatomy guards. The close/game loops, matched
wind-up comparison, six-angle phases and unobstructed arm view are ready.
361 saved samples pass asset/anatomy/loop checks; blade-plane error is ≤0.0343°.
The right step is 400 mm. Grip error reaches 4.21 mm in recovery, and residual
shaft/armor and static cloak contacts remain for fitting. Author: "That should
work," then requests the horizontal chop next. R9 shown motion accepted in
principle; remaining fitting is still pending. No sprite export or installation.

**Previous Danish axe swings R8, 2026-10-02:** author requests horizontal and
overhead chops using the full body, allowing hands to slide along the haft.
The [new isolated review](danish_axe_swings_r8/README.md) uses R7's restored
wrap/clasp and snug shield, protected native limb controls and original fists.
Quaternius UAL2 torso motion supplies human coordination references; the
two-handed axe path, weight transfer and grip fit are adapted for this loadout.
Both cycles return to the same current guard. Native cloth correctives follow
the raised shoulders and torso; this is not cloth physics. Exact saved-file
coverage is in `danish_axe_swings_r8/saved_checks.json`. Horizontal deferred,
overhead rejected in the subsequent correction above;
no new blanket approval of earlier motion, game carrier timing, sprites or install.

**Current restored Danish cloak wrap/clasp and closer shield, 2026-10-02:** author
requests the shield “a little more snug against the back” and the cloak “all the
way around the neck and over the shoulder with a clasp on the chest.” R7 restores
the preserved F shoulder yoke, continuous neckline bridge, back mantle and
three-piece antique-bronze clasp to the current alert torso. The back shield moves
20 mm toward the torso; centering, height, orientation, size and petal paint remain.
The garment and shield have native spine attachments. The donor cloth is refitted
around current shoulder armor, rear mail hem and the closer shield; original body,
limb/finger pose, axe, armor and existing finishes are protected. [Front comparison](danish_wrap_clasp_r7/front_before_after.jpg),
[shield/shoulder side comparison](danish_wrap_clasp_r7/right_before_after.jpg) and
[eight angles](danish_wrap_clasp_r7/all_angles.jpg). [Coverage and source receipt](danish_wrap_clasp_r7/README.md).
Static author review pending. This does not add approval of complete cloth motion
or R5 leg/support; R4 upper-body and the separate relaxed approval remain scoped.
No sprites or installation.

**Current Danish alert cloak attachment correction, 2026-10-02:** author reports
“The cloak seems to be detaching from his body.” [R6 side comparison](danish_cloak_attachment_r6/right_before_after.jpg)
and [eight angles](danish_cloak_attachment_r6/all_angles.jpg) correct an unparented
mantle that stayed in its original facing as the body turned. A native spine
constraint now follows the torso without a render callback. A named upper-seam
shape key fits six rows against the current shoulder/back armor; the lower folds
remain unchanged. Nine fresh native-following probes have ≤0.000345 mm vertex
anchor drift, while the old saved scene fails the same tests. All 49 other meshes,
83 rest/pose bones, body/limb/kit transforms and 51 materials are preserved; four
static contact checks have zero triangle crossings. [Exact coverage](danish_cloak_attachment_r6/README.md).
R6 cloak and R5 leg/support visual review pending; R4 upper-body approval and
the separate approved relaxed stance remain protected. Future cloth motion still
requires review. No sprite export or installation.

**Current straighter Danish alert legs, 2026-10-02:** "That's good" accepts
R4's forward-facing body and mild elbow/axe relationship, then requests straighter
legs because he appears to balance on the front of the foot. [R5 side comparison](danish_straight_legs_r5/right_before_after.jpg),
[front comparison](danish_straight_legs_r5/front_before_after.jpg) and
[eight angles](danish_straight_legs_r5/all_angles.jpg) retain that upper-body
relationship, elevating it 50 mm while refitting both whole leg chains. Knees
reduce from about 47° to 18.90°/17.34°. Actual heel support is 0.43/0.65 mm above
the ground; forefoot is 1.08/3.12 mm. Forward heading, width and stagger remain.
Fresh saved geometry, guarded limbs, original fists, held kit, materials and
targeted contacts pass. [Coverage and source receipt](danish_straight_legs_r5/README.md).
R5 static leg/support review pending; upper-body approval retained. No full-motion
approval, sprites or installation; approved relaxed stance remains untouched.

**Accepted forward body/arm relationship; leg support superseded, 2026-10-02:** author asks
to face feet/whole body forward, then prefers the earlier tucked-in arm with
only a slight angle away from the body. R4 returns to R2, not the larger R3
opening. [Front comparison](danish_forward_mild_elbow_r4/front_before_after.jpg),
[true side comparison](danish_forward_mild_elbow_r4/right_before_after.jpg),
[eight angles](danish_forward_mild_elbow_r4/all_angles.jpg) and
[unobstructed arms](danish_forward_mild_elbow_r4/unobstructed_arm_views.jpg)
show squared pelvis/torso and flat parallel forward-facing feet. The right
elbow flares 7.64 mm farther out relative to the squared R2 body; right-hand
position changes about 15 mm. Original fingers, mesh/materials and guards
remain protected; the held kit and dependent cloak follow the corrected body.
Fresh saved direction, four-limb, grip, boot and material checks pass.
[Coverage receipt](danish_forward_mild_elbow_r4/README.md).
Static author review pending. The separate approved relaxed R4 is untouched.
No complete-motion approval, sprite export or installation.

**Superseded large Danish elbow opening, 2026-10-02:** "His elbow is still tucked in
too tight." R2 remains unapproved. [R3 front comparison](danish_elbow_out_r3/front_before_after.jpg),
[true right-side comparison](danish_elbow_out_r3/right_before_after.jpg),
[eight angles](danish_elbow_out_r3/all_angles.jpg) and
[unobstructed arms](danish_elbow_out_r3/unobstructed_arm_views.jpg) show the
right elbow 46.01 mm farther outward in the posed torso frame, with the
dependent two-handed axe hold lower. Joint guard profiles are unchanged.
Fresh saved checks retain the torso/head/clavicles, both complete legs,
centered shield, original fists and kit/materials. Both hands remain on the
shaft; the cloak is rebuilt and tested for the changed static hold.
[Receipt and exact coverage](danish_elbow_out_r3/README.md).
Static author review pending; R4 relaxed approval protected. No sprites/install.

**Superseded Danish alert anatomy correction, 2026-10-02:** author rejects the
previous alert's right arm: "analyze the model and make sure we can't twist
limbs unnaturally, the right arm is very bad." The separate
[guarded R2 alert, eight angles](danish_arm_anatomy_r2/all_angles.jpg) now uses
individually calibrated elbow/knee hinges, bounded forearm twist and wrist/ankle
controls on all four limbs. [Front comparison](danish_arm_anatomy_r2/front_before_after.jpg),
[true right-side comparison](danish_arm_anatomy_r2/right_before_after.jpg) and
[unobstructed arms](danish_arm_anatomy_r2/unobstructed_arm_views.jpg) show the
corrected elbow below and outside the shoulder. Native invalid-write tests and
fresh saved-scene preservation checks pass; see the [coverage receipt](danish_arm_anatomy_r2/README.md).
This is a static foundation awaiting author review. Future motions must use
these controls and undergo complete motion/contact review; old JSON limb helpers
are not integrated into it. The approved R4 relaxed pose remains immutable.
Shield centering is carried forward but still awaits visual approval.
No sprite export or installation.

**Rejected alert anatomy; shield correction checkpoint, 2026-10-02:**
[Two-hand Danish guard, eight angles](danish_alert_centered_r1/all_angles.jpg)
uses the existing guard's upper body, original hands, axe and current approved
gold finishes. The back shield is translated 28.06 mm onto the posed torso
center plane, with height/depth/tilt/size preserved. The same correction is
saved for the relaxed loops; [rear comparison](danish_alert_centered_r1/relaxed_shield_before_after.jpg)
retains the approved R4 body. Alert boots are fitted to 1 mm floor clearance
through their complete leg chains after a check found a source boot 4.62 mm
below the floor. Fresh replay passes 96/96 stored phases for protected channels,
grips, centering and actual boot floor clearance. Eleven static Cycles views
have zero tested cloak/shield, cloak/armor or cloak/exposed-arm triangle
intersections. These checks missed the arm defect; this alert is rejected.
The shield correction and complete-loop review remain pending;
relaxed R4 body approval stands. [Receipt](danish_alert_centered_r1/README.md).
No sprite export or installation.

**Danish relaxed stance approved, 2026-10-02:** "That'll do" accepts the
R4 static pose in `danish_knee_in_r4/`: wider right foot, right knee inward,
both boots planted. Keep its exact body, hands, axe and outfit. This approves
the reviewed static stance; the three complete rest loops still need review.
Next request: two-handed greataxe alert stance, with the back shield better
centered. The shield adjustment applies to the relaxed stance too and needs
its own visual review. Alert stance and transitions remain unapproved.

**Right knee inward, 2026-10-02:** "Bring his right knee in a bit, keep his
feet flat on the ground." R4 retains R3's wider ankle placement and both foot
orientations/positions, moving the right knee 25 mm inward along its fixed
hip/ankle circle. It also moves 52 mm forward and 9 mm lower at the anchor;
bone lengths/scales and all other pose/prop channels are preserved.
[Before/after](danish_knee_in_r4/front_before_after.jpg) and
[eight angles](danish_knee_in_r4/all_angles.jpg) are the current review.
Fresh saved replay checks 72/72 keyed phases, including both actual boot sole
selections. Static stance and complete motion approval remain pending.
[Receipt](danish_knee_in_r4/README.md). No export or installation.

**Wider right-foot revision, 2026-10-02:** "4cm? Try a bit more".
R3 increases the ankle displacement to 80 mm from the original (40 mm beyond
R2), preserving its orientation/height and all other pose/prop channels.
[R2 versus R3](danish_right_foot_r3/front_before_after.jpg) and
[R3 angles](danish_right_foot_r3/all_angles.jpg) are the current static review.
Fresh saved replay passes 72/72 keyed phases; stance and complete motion
approval remain pending. [Receipt](danish_right_foot_r3/README.md).
R2 is now a comparison checkpoint. No sprite export or installation.

**Right-foot correction, 2026-10-02:** author requests "Fix his right foot
position to be out a bit more." The Danish relaxed candidate now moves the
right ankle 40 mm outward, preserving boot orientation/height, grip and the rest
of the pose. [Before/after](danish_right_foot_r2/front_before_after.jpg) and
[eight angles](danish_right_foot_r2/all_angles.jpg) are ready for review.
The same leg correction is saved across all three 24-phase rest candidates;
fresh saved replay checks pass 72/72 keyed phases. Static stance and complete
revised motion approval remain pending. [Receipt](danish_right_foot_r2/README.md).
No sprites exported or installed; prior one-handed approvals remain recorded.

**Current review, 2026-10-02:** author recalls the outfit being fine and starts
animation review with the Danish greataxe and shield on the back. The existing
corrected relaxed anchor now has a fresh [eight-angle static review](danish_relaxed_angles_2026-10-02/all_angles.jpg)
and [source/check receipt](danish_relaxed_angles_2026-10-02/README.md), retaining
the later approved common gold finishes and red team cloth. Nine static views
checked; no pose changes or game install. Danish relaxed stance verdict remains
pending; this request does not revoke the recorded one-handed approvals below.

**Author-approved sword-and-shield rest pose:** [outward elbow and lower shield](../composite_review/rest_posture_round3/README.md)
(2026-09-29). It keeps the prior loop timing and hand motion. Six angles,
before/after views, and both motion GIFs were reviewed. The joint and
visible-geometry checks passed 141/141 sampled frames; the painted shield
face stayed clear of the torso. The [gold trim follow-up](../composite_review/gold_trim_candidate/README.md)
changes only the armor albedo and helmet gold shader; its
[brighter helmet revision](../composite_review/gold_trim_candidate/helmet_bright_r2/README.md)
is author-approved. The [one-handed axe in this shared stance](../composite_review/axe_shared_rest/README.md)
has an author-approved body/arm/shield pose. Its first blade facing was
rejected; the isolated outward-facing revision is now author-approved.
The optional blonde hair/beard and weapon-inspection idle are separate
3D additions to the accepted rest.
The first full inspection turn (r8) was rejected as too large and going
the wrong way. The [smaller reverse turn](../inspection_idle_candidate/gentle_reverse_r9/README.md)
and [rear hair fit](../head_variant_candidate/helmet_fit_r2/README.md)
were explicitly approved on 2026-09-29: "That's much better, you fixed both."
The next requested change is a separate upright alert idle, with shield
raised and weapon ready; it does not supersede the approved relaxed loop.
The [upright one-handed alert candidate](../alert_idle_candidate/README.md)
now has separate sword/axe scenes, a 61-frame quiet loop and multi-angle
review art. Each saved scene passes 121/121 keyed/halfway checks. Its visual
approval is still pending; the Danish two-handed guard is not part of it.
No sprites or game assets were installed for
these revisions.

The remaining sections preserve prior candidates and review history; their
older “pending” labels are not the status of the accepted round-three rest.

**Superseded after author feedback:** the round-two [corrected elbow and team
cloth](../composite_review/rest_posture_round2/CORRECTED_REVIEW.md) passed its
then-current checks, but the shoulder/upper arm still looked inward and the
shield rested too high. Keep it as the comparison baseline, not the selected
rest pose.

**Rejected previous sword-and-shield rest review:** [upright torso, forward-hanging
sword arm, higher clasp, and restored gold hilt](../composite_review/rest_posture_round2/README.md).
It includes six neutral angles, before/after comparisons, and both 24-phase
motion GIFs. **Author rejected it:** the shoulder/elbow/wrist alignment looks
twisted, and the quilted sleeve/skirt team color disappeared. A fresh-reopen
audit passed all 72 sampled phases for grip and non-intersection but missed
both visual regressions. The next revision must reset the anatomical arm chain,
restore the existing textured 960-face team material, and add checks for those
properties before any sprite render or install.

**Archived earlier candidate: higher clasp and quieter sword arm.** The [combined
review](../composite_review/rest_subtle_clasp/README.md) raises the clasp
80 mm toward the collar and brings the sword hand 25 mm lower and inward at
rest. Maximum hand excursion in fidget/adjust drops to 18.86/37.70 mm. The
old cape keys crossed the sleeve, so these scenes include a new local cape
refit. Independent fresh-reopen checks pass **72/72 saved phases** for grip,
pose, feet, sewn seam, and tested clearances. Inspect the combined front and
three-quarter before/after images and both motion GIFs before approving any
sprite or game build. Nothing has been installed.

**Archived earlier revision: sword arm nearer and ahead of the hip, shield arm lower.** The author requested both after seeing the previous selected pose. The [earlier neutral composite](../composite_review/rest_hip_shield_lower/README.md) has multi-angle renders; the shield wrist is 15 mm lower and its elbow opens from 120.63° to 127.60°. A 2° forearm adjustment clears the shoulder cloak while retaining the shield mount. Reusing the previous cape bake caused 28 sleeve/cape collision frames, so a [new per-phase cape and yoke fit](../cloak/hip_sword_fit_candidate/README.md) was built for all three rest loops. The independent [fresh-reopen audit](../rest/onehand/diagnostic/sword_forward_hip/combined_audit_20260929/summary_72.json) passes **72/72 full-scene geometry, physical grip, and independently replayed pose/prop checks**; feet do not drift. The [fidget](../cloak/hip_sword_fit_candidate/review/hip_sword_low_shield_rest_fidget_8fps.gif) and [adjust](../cloak/hip_sword_fit_candidate/review/hip_sword_low_shield_rest_adjust_8fps.gif) GIFs are archival comparisons. The accepted rest is linked at the top of this document.

**Previous selected one-handed sword rest:** the [natural-cape, closer-arm composite](../composite_review/combined_natural_cloth_close_arm/README.md) uses wrist `x=-0.36`, original-glove overhand hold, polished sword, muted cape, and padded team cloth. Its original selected-arm-aware corrective garment and physical grip passed 24 phases each of `rest_still`, `rest_fidget`, and `rest_adjust`: 72/72 full-scene checks for that **previous** pose. The [fidget](../composite_review/combined_natural_cloth_close_arm/fidget_preview/selected_arm_natural_cape_fidget_3q_back.gif) and [adjust](../composite_review/combined_natural_cloth_close_arm/adjust_preview/selected_arm_natural_cape_adjust_3q_back.gif) previews are archival for comparison. That per-phase corrective cape is not a general Cloth simulation. Walk and combat remain outside this proof; no sword-shield alert action exists in the source. The [arm-facing shield-back recess](../shield_fit_candidate/README.md) and [corrected Danish rest](../composite_review/review/danish_motion/README.md) remain separate candidates. Follow [`ART_PROCESS.md`](../../ART_PROCESS.md): 3D review, author's verdict, then FINAL commit, atlas and game test.

## Previous sword-rest replacement candidate

Inspect the [front](../composite_review/combined_natural_cloth_close_arm/review/front_full.png), [three-quarter](../composite_review/combined_natural_cloth_close_arm/review/threequarter_full.png), [back](../composite_review/combined_natural_cloth_close_arm/review/back_full.png), [shoulder/clasp](../composite_review/combined_natural_cloth_close_arm/review/close_shoulder_clasp.png), [original-glove grip](../composite_review/combined_natural_cloth_close_arm/review/close_grip.png), [native-size views](../composite_review/combined_natural_cloth_close_arm/README.md#visual-review), and 24-frame three-quarter/back [fidget](../composite_review/combined_natural_cloth_close_arm/fidget_preview/selected_arm_natural_cape_fidget_3q_back.gif) and [adjust](../composite_review/combined_natural_cloth_close_arm/adjust_preview/selected_arm_natural_cape_adjust_3q_back.gif) previews. The [72-phase proof](../composite_review/combined_natural_cloth_close_arm/motion_review_summary.json) covers the selected moving corrective garment and held weapon, and the [native team-mask proof](../composite_review/combined_natural_cloth_close_arm/review/combined_native_mask_metrics.json) uses this final lowered geometry. The generic signed-distance thumb criterion remains unreliable on the original glove's open patch; source-relative physical contact passes. Adjust raises the sword to a still-downward angle, up to 37.561° from the source axis, for the author to judge visually. Author verdict: **pending**. The older broad-cape/fixed-cape references and round-4 sword rows below document earlier candidates; they do not describe the current selected composite.

The helmet-mail motion concern is a separate [2× render/downsample candidate](../helmet_mail_motion_candidate/README.md), with [full-unit before/after motion](../helmet_mail_motion_candidate/native_motion_review/selected_fidget_full_figure_before_after_384.gif). The mail has no physics or animation noise; its head-relative movement is under 0.4 mm in the fidget. Supersampling reduces measured mail-region frame flicker by 58.7%, without changing the model. A three-phase transparent team-mask proof passes, but no full atlas has been rendered with this setting. Author verdict: **pending**.

## Review in the requested order

| Author's change | What is ready to inspect | Verdict / remaining work |
| --- | --- | --- |
| Sword + shield **rest**, feet closer, relaxed shoulders, shield on arm near chest, drawn sword down at side | [Combined overhand/cape review guide](../composite_review/combined_overhand_cape/README.md); combined [front](../composite_review/combined_overhand_cape/review/neutral_front.png), [three-quarter](../composite_review/combined_overhand_cape/review/neutral_sword_three_quarter.png), [back](../composite_review/combined_overhand_cape/review/neutral_back.png), [grip](../composite_review/combined_overhand_cape/review/neutral_sword_side_grip.png), [shoulder](../composite_review/combined_overhand_cape/review/neutral_sword_side_shoulder.png); [original-glove fidget phases](../rest/onehand/diagnostic/original_glove_reuse/motion/review/fidget_four_phase_contact_sheet.png); [round-4 rejected grip](../composite_review/review/onehand_motion/round4/hand_hilt_closeup_contact.png) | **COMBINED NEUTRAL REVIEW CANDIDATE; awaiting author visual verdict, not approved or installed.** The original glove overhand solve passes 48/48 physical checks; its generic signed-distance thumb failures come from an open mesh patch, while source-relative contact topology and six other grip criteria pass. In the combined neutral scene, tested sword/guard/pommel, armor, cape, and shield intersections are zero. The 48 still/fidget phase sweep also has zero tested crossings with the **fixed frame-1 cape**, with a tightest non-grip gap of 2.358 mm. Combined moving Cloth remains unrendered. The author accepted the prior legs/shield height but rejected round-4's underhand grip; [round 3](../composite_review/review/onehand_motion/round3/neutral_multiangle_contact.png) remains rejected. |
| Sword finish for the one-handed loadout | [Polished steel/gold close comparison](../gear/sword_material_candidate/review/sword_material_close_comparison.png); [native-size comparison](../gear/sword_material_candidate/review/sword_material_native_comparison.png); [material recipe](../gear/sword_material_candidate/README.md) | **MATERIAL CANDIDATE READY FOR AUTHOR REVIEW, NOT INSTALLED.** Polished steel blade, gold guard and pommel, unchanged leather grip; judge shine and readability separately from the rejected grip pose in these renders. The downloaded sword's author/licence remain unverified (R-03), so no distributable rendered game art yet. |
| One-hand axe + shield **rest** with the same relaxed body motion and axe pointed down | [Shared-body source checks](../rest/onehand/review/checks.json); [old combined still — stale](../composite_review/review/onehand_rest_composite_close_sheet.png) | **PENDING COMBINED REVIEW.** It shares the one-handed body source under correction. Audit its axe grip independently before any lit-loop review; the old sword hilt metric does not establish weapon-in-hand contact. |
| Danish two-hand axe **rest**, hand just below head, arm out to side, butt planted, shield on back | [Corrected Danish review](../composite_review/review/danish_motion/README.md) | **READY FOR AUTHOR VERDICT separately.** The left/free elbow was corrected; all six game and close loops were rerendered. Earlier clips under `pre_elbow/` are stale. |
| Three grades of non-alert rest for **each** loadout: nearly still, small fidget, larger relaxed adjustment | See the **combined-look motion matrix** below. | **Only corrected Danish three-level media await a separate author verdict; no rest set is approved.** Round-4 sword near-still/fidget media are stale after the underhand-grip rejection. Sword adjustment and one-hand-axe combined media follow a corrected sword first-two verdict. |
| Short team-colored cape over shoulders to mid-thigh, fitting held/back shields | [Revised broad cape guide](../cloak/fit_clasp_physics/broad_drape/README.md); [24-frame Cloth motion sheet](../cloak/fit_clasp_physics/broad_drape/review/fidget_back_cloth_contact.png); [combined overhand/cape neutral views](../composite_review/combined_overhand_cape/README.md); [combined neutral clearance](../composite_review/combined_overhand_cape/neutral_clearance.json); [fixed-cape 48-phase clearance](../composite_review/combined_overhand_cape/static_cape_motion_clearance.json) | **REVISED BROAD CAPE READY FOR AUTHOR 3D REVIEW; NOT APPROVED OR INSTALLED.** Its sewn/static wrap covers both shoulders; separate back-mantle Cloth fidget is baked for 24 frames with wind off and passes 24/24 clearance checks. The new overhand neutral composite and 48-phase still/fidget sweep pass against the **frame-1 cape held fixed**, with a 2.358 mm tightest non-grip gap. This is not a combined moving-Cloth result. Shoulder wrap is static; combined moving-cloth review, walk/combat physics, and author's verdict remain. |
| Shield back against sleeve/bracer | [Before/after front, sides, rear and game camera](../shield_fit_candidate/shield_recess_comparison.png); [72-phase fit report](../shield_fit_candidate/candidate_report.json); [saved-scene verification](../shield_fit_candidate/saved_blend_verification.json) | **SEPARATE 3D REVIEW CANDIDATE, NOT INTEGRATED.** A shallow recess changes only the arm-facing shield disk/boss; the front appearance and shield pose are preserved. It removes the earlier disk/sleeve and boss/bracer intersections in all 72 tested rest frames. Recheck it with the new cape and other actions before freezing art. |
| Replace raven shield emblem; retain **petal wheel** and **equal-armed cross**, reject **concentric rings** | [Both motifs in red/blue at face-on and native game scale](../shield_patterns/review/varangian_shield_patterns_r2.png); [back-mounted examples](../shield_patterns/review/varangian_shield_back_r2.png); [old cross-composite pose — stale](../composite_review/review/onehand_motion/sword_shield_rest_cross_composite_three_quarter.png) | **Motif choices recorded.** Both patterns are candidates on the original round-shield model. Do not reintroduce the raven or concentric rings. |
| Preserve the original shield's slightly **rough wood and painted texture**, not a smooth plastic face | [Close texture proof](../shield_patterns/review/varangian_shield_texture_r2.png) | **Refined visual candidate, needs author's finish verdict.** Metal rim and boss remain. The team-colored field is baked for these previews; production's per-pixel dynamic team mask is not integrated. |
| Give the brown **quilted sleeves, short skirt and rear collar insert** a subdued team color on the **3D armor material**, retaining grain | [Brown/red/blue grain detail](../team_padded/review/padded_grain_detail.png), [all three loadouts front/back](../team_padded/review/team_padded_review_sheet.png), [both side views](../team_padded/review/padded_sides.png), [rear-collar proof](../composite_review/review/danish_rest_composite_rear_collar_detail.png) | **3D material candidate, needs author's color verdict.** Steel, straps, gloves, boots and skin remain separate. A three-frame mask/packing probe passed, but the full atlas and in-game dynamic tint have not been built. |

## Combined-look motion matrix

**Round-4 sword clips are stale after the underhand-grip rejection; preserve the accepted leg stance and shield height.** The original-glove overhand candidate has a neutral combined broad-cape scene and fixed-cape 48-phase clearance, but no replacement combined motion GIF or moving-Cloth composite yet. Rejected procedural glove silhouettes remain superseded. Revised broad cape and steel/gold sword material are review candidates; neither appears in the round-4 GIFs. The shield-back recess is also separate. Corrected Danish rest remains an independent review candidate. Round 3 is rejected for missing grip; round 2 for stance/high shield/outward sword. No rest motion is approved for sprites.

These clips show the current helmet/armor, red team-colored quilted cloth, short cloak and rough petal-painted shield together. They play 24-pose loops at 8 fps. The petal paint and red tint are visual examples, not the installed dynamic team-color system.

| Loadout | Nearly still | Small fidget | Larger relaxed adjustment | Close view |
| --- | --- | --- | --- | --- |
| Sword + shield — **round-4 underhand grip rejected** | [Stale near-still](../composite_review/review/onehand_motion/round4/sword_shield_rest_still_game_camera_2x_8fps.gif) | [Stale fidget](../composite_review/review/onehand_motion/round4/sword_shield_rest_fidget_game_camera_2x_8fps.gif) | **Pending corrected grip review**; [older adjust clip is stale](../composite_review/review/onehand_motion/sword_shield_rest_adjust_game_camera_2x.gif) | [Rejected hand/hilt](../composite_review/review/onehand_motion/round4/hand_hilt_closeup_contact.png), [body direction to preserve](../composite_review/review/onehand_motion/round4/neutral_multiangle_contact.png) |
| One-hand axe + shield — **pending** | [Old game camera — stale](../composite_review/review/onehand_motion/one_hand_axe_rest_still_game_camera_2x.gif) | [Old game camera — stale](../composite_review/review/onehand_motion/one_hand_axe_rest_fidget_game_camera_2x.gif) | [Old game camera — stale](../composite_review/review/onehand_motion/one_hand_axe_rest_adjust_game_camera_2x.gif) | Corrected shared body exists, but no combined-lit current clip. |
| Two-hand Danish axe — **ready separately** | [Corrected game camera](../composite_review/review/danish_motion/danish_breath_combined_8fps.gif) | [Corrected game camera](../composite_review/review/danish_motion/danish_fidget_combined_8fps.gif) | [Corrected game camera](../composite_review/review/danish_motion/danish_adjust_combined_8fps.gif) | [Corrected still close](../composite_review/review/danish_motion/danish_breath_close_threequarter_8fps.gif), [fidget close](../composite_review/review/danish_motion/danish_fidget_close_threequarter_8fps.gif), [adjust close](../composite_review/review/danish_motion/danish_adjust_close_threequarter_8fps.gif) |

The old [one-handed native-scale strip](../composite_review/review/onehand_motion/onehand_rest_native_scale_strip.png) and [round-2 first-two strip](../composite_review/review/onehand_motion/elbow_r2/sword_shield_first_two_native_strip.png) are superseded. The older Danish native-size and six-phase sheets should be checked against the Danish agent's current README before use.

## What cannot be called complete yet

- **Grip versus combined fit:** round 2 was rejected for stance/shield/sword direction; round 3 for the sword missing the hand by 102.6 mm. Round 4 passes physical checks but **its visible underhand grip is rejected**. The [original-glove overhand candidate](../rest/onehand/diagnostic/original_glove_reuse/README.md) passes 48/48 physical motion checks and preserves source thumb/finger contact topology; the generic grip gate's signed-distance thumb negatives are false on the open patch. A [neutral combined cape/grip scene](../composite_review/combined_overhand_cape/README.md) now supplies front/three-quarter/back/grip/shoulder views and zero neutral intersections. Its 48-phase sweep passes with the frame-1 cape **held fixed**, with a 2.358 mm tightest non-grip gap. Author's visual verdict and a moving-Cloth combined render/clearance remain before art freeze, atlas or game build. Preserve accepted legs and shield height.
- **Alert idles and rest-to-alert transitions:** intentionally follow rest approval. The native Swordsman carrier has one idle block; a Varangian-only scheduler and extra art slots are designed in [`VARANGIAN_IDLE_ROUTE.md`](../../../runtime/units/VARANGIAN_IDLE_ROUTE.md) but not implemented or tested.
- **Cape construction and physics:** old narrow tabs failed shoulder coverage; the first broad trial looked like padded pauldrons and intersected the shield. The revised sewn/static shoulder wrap and back-mantle Cloth candidate is ready for author 3D review. Its separate animated back Cloth passes 24/24 clearance checks, while the overhand neutral composite passes 48 still/fidget phases against a **fixed frame-1** cape snapshot. A moving-Cloth/overhand composite is not rendered; shield recess and walk/run/combat/death motion also remain untested together.
- **Sword finish:** polished steel blade and gold guard/pommel material candidate has lit close and native-scale previews ready for author review. The underlying sword licence/author is still unverified (R-03); no distributable game art.
- **Production art:** shield's dynamic team-field mask, padding and cloak masks across all facings/actions, complete sprite atlas, loader routing, and in-game appearance await approved 3D inputs. A three-frame padding-mask probe is validation, not a compiled unit.
- **Build gate:** the selected downloaded sword's licence/designer remains unconfirmed in [`ISSUES.md`](../../../ISSUES.md) R-03; resolve before a tester build containing that sword art.

The author's item-by-item verdict should be recorded here as **approve / change / defer**. Do not infer approval from a request for status or from a preview being shown.
