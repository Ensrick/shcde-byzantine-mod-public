# Model and animation process for LLM agents

This guide is for every agent, Claude or Sol, that builds or changes a model, outfit, prop or
animation for this mod, and for the lead who manages them. Written 2026-09-28 from the lessons of
2026-09-25 to 2026-09-28.

This file sets the order of work, the review gates and the rules that kept going wrong. For how to
build motion and gear, see the other guides:
- [ANIMATION_PLAYBOOK.md](ANIMATION_PLAYBOOK.md) (briefs, edit words, retargeting, checks);
- [GEAR_AND_OUTFITS.md](GEAR_AND_OUTFITS.md) (sockets, loadouts, grips);
- [varangian/gear/NOTES.md](varangian/gear/NOTES.md) (preparing downloaded models).

## 1. The rule

**Make changes in 3D, where a round of changes costs minutes. Render sprites once, after the
author has approved the 3D clips.**

The author, 2026-09-28: "Since it takes so long for sprites to process, I need to go back to
reviewing changes in 3D form from clips and GIFs of animation. I was attempting to make the process
easier by allowing mistakes that I can't see in-game when the sprites are so small, so I wouldn't
get caught up on tiny details, however, that takes a lot longer."

This replaces "installed beats reviewed" (2026-09-27). Skipping the 3D review to get art into the
game sooner cost more time, because every correction needed another sprite render. It also needed
another game launch and another search for the unit.

What one pass through the sprite pipeline cost on the night of 2026-09-27, from the render logs and
install receipts:

| Step | About |
|---|---|
| Re-render 3 actions of the Sentinel (dig, ladder climb, ladder fall) and rebuild its atlas | 15 min |
| Re-render all 7 actions of the Icon Bearer and build its atlas | 35 min |
| Re-render 3 Vanguard actions, then the atlas finishing pass (one CPU core, about 3,500 frames) | 55 min, 35 of them finishing |
| The whole Cataphract: rider, horse, 4 coats and 4 gold sets | 1 h 35 min |
| Art-only install (game closed) | 1-3 min |
| Full install (game closed) | 6 min |

## 2. The loop

1. **Brief.** The lead repeats the author's request back as a numbered list with the author's words
   quoted. Each confirmed decision goes into DESIGN.md in the same turn. Each unit has one owner
   agent.
2. **Build in 3D.** The owner changes the model, outfit or motion in Blender. A new look goes
   behind a flag (as VANGUARD_LOOK=2 did), so the installed look keeps rendering unchanged until the
   author approves the new one.
3. **Run the automatic checks** before the author sees anything (section 8 and playbook 5.7).
   Report numbers, not just pass or fail.
4. **Send the review package** (section 3). The lead opens every image and clip before sending it
   with SendUserFile.
5. **The author's verdict**, item by item: approve, change (with edit words), or defer. Whether to
   fix a small flaw or live with it is decided here, in 3D, never after a sprite render.
6. **Repeat steps 2 to 5** until the author approves. Each round is one batch of edits. Approval
   is given on the 3D seen from several angles in the game's renderer (author, 2026-09-29: "The
   new process is approval after seeing the 3D from multiple angles").
7. **Move on to the unit's next animation.** No sprites yet: "I don't need you to compile game
   sprites every time, that can take awhile ... we'll get it in-game once we complete a first good
   look at all animations" (author, 2026-09-29). Keep a per-unit approval list in the unit's
   notes: every action, its approved commit, and what is deferred.
8. **FINAL and one sprite render per unit.** When every animation of the unit has an approved
   first look, the owner commits and sends the atlas agent "FINAL, inputs frozen (<commit>)"
   (section 5). The atlas agent renders the whole unit once, from the FINAL commit only.
9. **Install.** The install agent does this with the game closed. It is art-only when only atlases
   changed. Every install gets a receipt commit, the log line to look for, and a rollback path.
10. **In-game check** by the author. At this stage expect only problems that show at game scale:
    readability, colour under the game's lighting, and timing against the game's logic. If a shape
    or pose problem turns up here, the 3D review missed it; write down why in the unit's notes.

## 3. The review package

Send only what changed in this round, in files small enough to open on a phone.

- **Animation clips.** Send each changed action as a looping GIF (under about 5 MB) or an MP4, at
  game speed.
  - View 1: the game's own camera angle, the one the sprites use, so the clip reads like the game.
  - View 2: a closer three-quarter view where the change is easy to see.
  - Deaths and falls: hold on the lying pose for a second.
- **Turnaround** for any model or outfit change: front, side, back and three-quarter stills, or a
  slow turning GIF.
- **Before and after**, side by side, with the same camera and frames.
- **Options A and B**, one line each on the difference, whenever the request can be read more than
  one way (section 4).
- **Proof frame:** one still that answers the specific complaint. For example, a front view shows
  which way a banner faces.
- **Game-scale strip**, only when colour, shine or silhouette is the question: the sprite at 1x and
  4x.
- **Team colour**, when a team-coloured part changed: the red and blue tint sheet.
- **Renderer.** Everything the author sees, clips included, is rendered through the atlas path
  (Cycles, the sprite config's lighting, the team tint applied, the unit's material flags on)
  at reduced samples if time demands. Workbench is for the agent's own checks only. The author,
  2026-09-30, on Workbench clips: "it is slightly alarming I don't see the proper color applied
  that I thought we already fixed and the shine on the helmet". Workbench ignores node metallic
  and shows no team colour, so it misleads.
- **changes.md**, 5 lines at most: what changed, the check numbers, and what is deferred.
- Save the files under `art/<unit>/review/`, named `<unit>_<change>_r<round>.gif`.
- If a later change makes a review file wrong, re-render it or say so in the unit's notes. After the
  banner went in, the Icon Bearer's review sheets still showed the old painted panel.

## 4. Asking and answering precisely

- **Do the smallest change that meets the author's words.** Asked to remove the war helmet's
  flange and wire, an agent removed the whole visor. When a request is unclear, show options A and
  B instead of guessing.
- **Hide only what the new gear covers.** Fitting nordwar's armour hid the whole body, so the
  helmet showed empty. Keep the unit's own head and face.
- **Check which way things face early.** "The icon Bearer holds the banner backwards" came after a
  full render. A single front-view proof frame would have caught it in minutes.
- **Show a visible change every round.** The author: "It's very difficult to direct if nothing has
  changed on my end." If a round has nothing visible to show, say so plainly and say why.
- **Never describe how something looks from data values** such as RGB or mesh names. Show it.
- **DESIGN.md holds confirmed decisions only.** Open questions stay in the tracker.

## 5. Handoffs and freezes

- **A FINAL message contains:**
  - the commit;
  - what changed;
  - how to render: the actions, the slots, the number of processes and any flags;
  - the input files to record;
  - the check results;
  - what is deferred.
- **Inputs stay frozen from FINAL until the install agent reports the unit INSTALLED**, not at the
  handoff. Three times this cost real time:
  - An edit made seconds after a handoff blocked the Sentinel's install.
  - Commits to a render input made the Varangian's render stale three times.
  - An edit in the shared working tree aborted a render of about 6 hours.
- **Work on the next change in a separate git worktree** (`git -c core.longpaths=true worktree add
  ...`), or hold the edit. The installer checks every recorded input against the main working tree,
  so an uncommitted edit makes the finished atlas look stale.
- **Shared recipes invalidate every atlas built from them.** For example, the Cataphract gold
  recipe change blocked the full install until the Cataphract was rebuilt. Land recipe changes
  before a render starts, never during one.
- **A new look folds in fixes other agents have already installed**, such as Sol's Sentinel jog. It
  never reverts them.

## 6. Messages between agents

- **A message to a busy agent arrives only when that agent goes idle.** That can be hours later.
  On 2026-09-27, two FINALs sent from one agent to the busy atlas agent had not reached it when the
  lead checked.
- **The lead confirms delivery of every FINAL** by searching the recipient's transcript for the
  commit hash.
- **When a correction changes what a busy agent is building**, the lead stops that agent
  (TaskStop) and then sends the message, which becomes its next prompt.
  - Stop an agent only while its current command is just waiting.
  - A stop ends that command's shell, and any render started in the same command ends with it.
- **Decisions go into the shared tracker in the same step as the message.** On 2026-09-28 the
  install agent acted on an approval it read in the tracker before the message itself arrived.
- **Every stage gets a one-line report to the lead:** FINAL sent, render started, handed over,
  installed.

## 7. Working alongside Sol

- Sol (Codex) works in the same repository and the same game install at the same time.
- Never edit Sol's files: runtime/preview/, ISSUES.md, CURRENT_STATUS.md and Sol's units.
- Sol's builds can move shared output folders. One of Sol's Vanguard builds renamed the atlas agent's
  output folder, so verify outputs before using them.
- Read runtime/units/installed.json before assuming what is installed, because version numbers
  have been reused.

## 8. Lessons from the gear and motion so far

- **Metal:**
  - Steel helmets use metallic 0.9 with roughness 0.3 (a few glints) or 0.55 (no clipped
    pixels).
  - Lamellar is toned down (about 0.6 and 0.45) so it does not blow out to white blocks at game
    scale.
  - Count blown-out pixels at game scale.
- **Team colour:** team-coloured parts use a team_colour material. Pass the mask check with the red
  and blue tint sheet. Tab pictures are stills, so team parts show there as untinted grey.
- **Held weapons:**
  - Solve the hand from the weapon, not the other way round. Setting the hand straight onto the
    hold bent the Vanguard's wrists 84-110 degrees, and nobody noticed at first.
  - Check the wrist bend (grip standard 8 degrees) and the weapon's clearance before any review.
- **Grips:** the fist passes the grip check only on round grips of about 31 mm. Remove the hidden
  inner faces of layered grips such as leather wraps.
- **Cloth** (banners, cloaks, barding):
  - Check the walk and the run for cloth the wind wraps the wrong way.
  - Add a collider to keep the cloth on its side.
  - Use a mesh fine enough that it cannot cut through a pole.
- **Deaths and lying frames:** check gear against the body on the ground. Skirts, straps and
  quivers are the usual offenders.
- **Move a chain, not a bone.** Moving a foot or a hand without solving its chain leaves the knee
  or elbow where it was and deforms the mesh (the Hoplite rest, round 2, 2026-09-29: "It's like the
  foot moved, but the Knee is still hanging out where it was"). Pose legs and arms through the
  chain with the pole following, rotations only. Before any review: every deform bone keeps its rest
  length and scale, knees and elbows bend the right way, hand mesh strain stays under 2%, and leg
  and arm strain is no worse than the rig's approved actions (the Hoplite's dig runs to 30% on
  the arm because its rest pose is the shield carry), shown beside an approved action for the
  visual call. Solve limbs from the rest bones with the joint as a pure hinge: minimal rotations
  from another pose leave the bone roll uncontrolled and twist the skin at the knee (round 3).
- **The lead checks the whole figure**, front and true side at the held pose, not only the proof
  crops. The round-2 crops passed while the legs were wrong.
- **Scale:** scale models uniformly. A height-only scale stretched rigid props, turning a 2.86 m
  spear into 3.17 m.

## 9. Licences

- **No material goes into a unit until its licence is recorded and verified** (the author,
  2026-09-29: "You never should've included dubious materials in the project, if there was an
  issue, you get the goddamn license. I'm only using free materials"). Verify from the source
  page, the site's API or the licence file in the download, and record it in CREDITS.md before
  the first fitting. If the licence can't be verified, the model is not used.
- Register every downloaded model before its renders ship: in tools/release/third_party_models.json
  (source, licence, author) and in CREDITS.md.
- Downloaded model files are never committed. Only renders ship.
- A model with an unverified or restrictive licence stays in the author's game only. Examples:
  - the Viking sword, whose licence line is unconfirmed;
  - the Kenchoo horse, which is CC BY-NC-SA.
- A share-alike licence can conflict with Royalty Free gear shown in the same frames.

## 10. Owner's checklist for each round

- [ ] The request is repeated back as a numbered list, and confirmed decisions are in DESIGN.md.
- [ ] The change is behind a look flag, and the installed look still renders unchanged.
- [ ] The checks are run and their numbers recorded: crossings, wrist bend, grip, ground, loop seam,
      and team mask and blown pixels where relevant.
- [ ] The review package has clips from the game camera and a close view, a before-and-after, a
      proof frame for the complaint, and changes.md.
- [ ] The lead has opened every file before it goes to the author.
- [ ] The author has approved it in 3D before any FINAL.
- [ ] The FINAL message is complete and its inputs are frozen until the unit is INSTALLED.
- [ ] Follow-up work happens in a worktree, and stale review files are re-rendered or noted.

## Sentinel sparse playback failure and release gate (2026-10-07)

The author rejected R67's choppy melee sprites despite passing atlas coverage,
mask, native-hook and stats checks. Six complete-action samples were played
through a forward/backward carrier table; a 2.2-second sweep was compressed into
0.6 seconds with a jump from 43% source time to recovery. Static sheet inspection
failed to reject this obvious temporal loss. Source approval and populated slots
do not establish correct exported playback.

For animation export, record the actual simulated tick/slot/source-time sequence,
including holds, reverse tables, variants and action joins. Render the review
from that sequence, with the installed camera, materials, scale and ground pivot.
Inspect the entire decoded action and its fastest neighborhoods from multiple
views. Record duration and sampling density against the approved source,
separately from atlas coverage and source-motion approval. A new native playback
sequence needs its own author verdict before installation.

Implemented Sentinel safeguard: [R68](sentinel/game_ready_r68/README.md),
`tools/check_animation_playback.py`, its regression suite, and the compiled
`sentinel-melee-checks` harness. They reject sparse/reversed/accelerated playback,
missing recovery, wrong selected slots and stale frozen inputs. The R68 release
preflight also requires all eight facings/seven patterns and explicit playback
approval bound to the compiled trace and both attack/paired review-media hashes.
The rejected R67 installer blocks deployment. Replacement Sentinel installers
must call `art/sentinel/game_ready_r68/release_preflight.ps1` before game mutation.
A passing numeric report never substitutes for pixel inspection or author review.
These are exercised Sentinel checks, not automatic certification of every unit.

The dense review also exposed a 15-degree resting forearm jump between approved
actions. Eight intermediate guards now connect each pair, with equipped mount
interpolation; source strike/recovery clips remain unchanged. Both transitions
were measured and inspected. Current candidate playback and live-game acceptance
remain pending; the installed R67 receipt is retained as historical evidence.

## Imported action slot and exported pose verification (Sentinel R69, 2026-10-07)

Blender 4.4 can leave an appended legacy action with no selected action slot. Assigning animation_data.action alone then silently retains the checkpoint pose. R69 pixel phase sheets caught this despite the separate saved-action audit passing. R69 now explicitly binds the imported action slot for every native evaluation, asserts a changing attack arm and compares every exported pose against separately evaluated saved-action controls. All complete equipped phases must still be inspected; a render-versus-cache equality check alone can consistently validate the wrong pose. Historical R68 helpers and frozen evidence were preserved.


## Original-grip control coverage (Sentinel R70, 2026-10-07)

A digit helper that selects only three named finger joints can omit weighted terminal controls. R69 left ten donor fingertip controls active although its 30-control original-fist check passed. Inspect actual armature/skin weights, include all 40 original digit controls and explicitly test the rejected baseline before a corrective export. R70 preserves every approved body control and all original finger controls; source SHA/evaluated-pose checks run on native exports. Never exclude a terminal bone from motion checks on the assumption that it is unweighted. Complete decoded equipped motion, source approval and installed live acceptance remain separate.


Sentinel R73 integration lesson (2026-10-07): native Archer idle slots do not encode facing; a complete native-slot atlas can still contain only front-facing idles. Check eight output directions and repaint on held images. A source recovery endpoint must match the actually installed idle, not merely its own first pose. Follow native repeated/held firing table entries, retain the native projectile event, and inspect every dense recovery sample with current equipment. In this scoped candidate, two left-arm/body triangles were caught only in the full lowering audit and corrected before source review. These checks do not establish corrected live acceptance.


Sentinel R74 preview lesson (2026-10-07): an eight-direction bank displayed sequentially at arbitrary phase duration can speed up the source despite correct direction coverage. Compare encoded duration against the approved source, not merely the requested phase count. Endpoint/arm-contact checks also missed a return that interpolated both ground contacts at once. Record support order and actual weighted boot soles through the complete return, with visible knee lift/landing; those checks remain separate from author naturalness approval.


Sentinel R75 recovery lesson (2026-10-07): lift/support order can pass while a planted foot is left behind by pelvic rotation. Measure actual world hip and supporting-foot rotation/placement progress through the return, including the support transfer. R74 pelvis completed88.8% of its turn before left-foot rotation began. R75 couples front-foot lift/placement/turn and pelvic turn after rear landing; its sampled action guard preserves R74 as RED. Numerical coordination still requires complete multi-angle author motion review.


Sentinel R76 chaining contract (2026-10-08): author superseded the per-shot step-back-to-relaxed approach. Keep the existing combat stance during successive shots; test recovery against the next retrieval pose, including all bone and bow/nock seams, planted actual soles, arrow release and a complete two-shot rendered sequence. A seamless source preview does not test native inter-shot waits or exit-to-movement/melee/death lifecycle. Historical source approvals and superseded proposals remain separately recorded.
2026-10-10 Sentinel R81 attachment coverage: preserving a prop transform is not proof that it follows its body. Before exporting a transferred action, inventory every visible held/stowed item and check its named body/skin attachment through keyed, intermediate and native fractional export times. Require a known detached baseline to fail; inspect the entire equipped clip. R81 implements this only for the Sentinel belt axe in review/dig_belt_axe_r81/native_guard.py and export_gate.py; it does not certify other units or continuous contact freedom.
2026-10-11 AUTHOR-AUTHORIZED OLD REVIEW MEDIA PRUNING: tools/art_review_cleanup/sweep_20261011/README.md and REMOVED_MEDIA.jsonl.gz identify every intentionally removed old generated frame/extra duplicate path and its hash. Original scenes, unique compact clips/sheets/stills, check/failure/approval records and current reviews remain. Historical raw-frame hash lists stay original; consult the cleanup registry before treating a missing old intermediate as unexpected corruption. Regenerate into a new owned output folder when needed. Default to MP4 plus useful stills, avoid duplicate GIFs/flattened inputs unless required.
## Shield and standard artwork colors

Shared heraldry rule (author, 2026-10-11): gold shield and standard artwork becomes white for the displayed yellow team; other colors keep gold. Existing white symbols, equipment metal and armor trim retain their materials. Apply first to Hoplite/Sentinel/Vanguard/Icon Bearer, then to other units at their next authorized in-game art update. Follow runtime/team-heraldry/README.md and team_heraldry/yellow_r1/README.md; resolve native renderer RGB, never assume owner4 means yellow. Review the source material change before full paired sprite export; preserve every frame/pivot/mask.
