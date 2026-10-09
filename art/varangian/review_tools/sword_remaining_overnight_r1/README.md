# Three Varangian sword/shield attempts, morning review

October9 morning report: [MORNING_REVIEW.md](MORNING_REVIEW.md) supersedes
historical worker/selection notes below. Melee is packaged for author review;
arrow R1 and climb R3 are explicitly diagnostics with unresolved defects.
Arrow R2 entry fitting failed without producing a corrected scene. All owned
workers exited; both one-time automations pause after the morning presentation.

Requested 2026-10-08 for 08:00 America/Chicago on October 9.
Author approval is pending for every new attempt. No sprites or game installation.

The serial headless runner writes its live state to
`art/varangian/review/sword_remaining_overnight_r1/progress.json`.
Each action has its own native scene, manifest, timestamped stage logs,
full native game/quarter/side frame banks and MP4s. Files are on C: because D: is full.
Workers run hidden, below normal priority, with two Blender threads.

1. Melee: approved disease R5 body/release/passive shield/frozen cloth unchanged,
   with a dark ground blood pool and drops appearing at impact/settling.
2. Arrow: select the new `arrow_r2` after its checks/full inspection, using
   `progress_arrow_r2.json`. Original `arrow` R1 is preserved but failed gear contact.
   Same approved weighted fall, immediate frame2 arrow, dropped sword.
   Coarse entry search is followed by actual per-frame arrow/body surface tests.
   This is a derivative attempt, not a new independent physics solve.
3. Ladder: inspect preserved `climb_r2` and fitted `climb_r3`, with their respective
   progress files. R2 has a cloth endpoint jump; R3 has remaining body/shield cloth
   contacts and a pinned velocity residual, so neither is automatically selected.
   The `climb` R1 folder is a
   preserved failed attempt, not the morning selection. Original R7 sword model and fingers, Vanguard R94 checkpoint movement,
   30 degree lean, sword carried in right hand, shield on back, left arm and legs climb.
   Three continuous cycles are authored for fresh native cloth; the settled final
   cloth cycle is moved back by root travel for the displayed cycle. Ladder is preview only;
   the ground receiver is hidden. Actual ladder centering/clearance still needs review.

All originals are SHA pinned. All original death animation curves are fingerprinted
before/after. Numerical contact reports may contain defects; rendering preserves them
for review and does not assert approval. Source limits and intentional exclusions are
recorded in native_checks.json. No independent reviewer is claimed.

Morning procedure: read progress and each timestamped log; preserve failures before
repair (ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md). Resume only after proving
the recorded runner and child PIDs have exited, and never start duplicate renderers.
Inspect every frame bank across all three views, check contacts and appearance against
the approved native sources, repair actionable failures, package full clips. Show only
reviewable attempts at 08:00, and explicitly identify any remaining failure/incomplete
attempt. Do not mark new animations approved without the author's verdict.

Resume with the bundled Python and this directory's launch.py (`--climb-r2` selects
revision_runner.py; no flag selects the death/main batch).
`--arrow-r2` selects arrow_revision_runner.py after all other active workers exit.
The launcher refuses an
active recorded runner in any of the three batches. Verify actual PID and child command lines
before launch as well. Workers skip only stages
whose own completion record has exit_code 0. To rebuild an affected action, archive
its receipts/logs/candidate/frames first and remove only its dependent stage entries;
do not mix renders from different candidate hashes. Do not modify donor scenes.

The morning report automation should pause itself after delivery. Any overnight prep
automation should remain quiet and pause when preparation is complete or at 08:00.

## Historical midnight preparation checkpoint, October 9

Failed checker/native/cloth/crash evidence is preserved under output `failures/20261009_0002`
and the climb's per-trial failure folders. See output `heartbeat_repair_record.json`.
The approved underlying torso and legs are intentionally masked empty; checks now require
identical source bind geometry, weights and Mask settings before permitting only those
empty surfaces. Actual clothed torso/legs remain in Armour BG/Torso surface tests.

The original donor and current 65-bone rig have exactly identical native rest matrices
and parents. Direct immutable local samples, normalized quaternions and sign continuity
now pass all145 native finite/body-transfer frames (zero rotation error, 0.168mm maximum
position difference). The R7 sword/socket strike curves were frozen at the guard before
climbing. Native root rises0.6m along the30degree lean; head world Z rises1.6201to2.1397m,
Y moves-0.7389to-1.0389m. Four front diagnostic frames were inspected with cloak hidden,
using unique verified filenames. This is limited diagnostic coverage, not whole-clip approval.

Runner PID32460 continues the fresh quality20 cloth solve; at frame50 it had passed the
former frame30-40 crash neighborhood. A bounded2.5m cloth/body divergence guard prevents
freezing an exploded solve. Owned follow-on PID16896 waits for that runner to finish and
then retries the failed death checker stages once using corrected helpers. Verify actual
PID/command lines and live progress before any further launch. Complete3-view visual
inspection, contacts, cloth seam, material/gear preservation and author verdict remain pending.

## 01:00 preparation continuation, October 9

This section supersedes the historical PID/inspection state above. At06:30UTC the
owned main runner45680 and render child41836 were still preparing arrow views.
Owned revision runner50484 waits for that main batch to finish, then solves new R2
cloth and runs asset/contact/camera/render/package/video stages serially. Read live
progress and verify command lines before acting; do not start duplicate workers.

Melee is packaged: all489 native samples inspected across21 game/quarter/side banks,
including impact, blood growth, cloak settling and final hold. `melee/visual_review.json`
pins the rendered scene. Asset comparison passes original geometry/material/rest/modes
and actual decoded textures. Nineteen shield/BG contacts reproduce identical native
triangle pairs in approved R5, on its left forearm sleeve; raw reports are retained in
`source_contact_audit.json`. No approved source was changed. MP4s each163 samples,
30fps; native bank review does not establish real-time playback or in-game acceptance.

Complete R1 climb review (all435 native samples,18 banks) found unbound sword and
chest clasps floating, plus shield/torso penetration. Exact native/log/media receipts
remain under `climb`, linked by `failures/climb_rendered_r1`. R2 bone mounts now
retain the original hand-relative grasp and chest-relative clasps. Shield is16cm lower
and4cm farther behind its previous mount, same mesh/material/orientation.

Actual preview ladder triangles revealed the original guard sword crossed its rungs.
An initial contact-free120degree shoulder trial was visually rejected for carrying the
hand behind the shoulder. A natural upright sword carry preserves the wrist, elbow
bend,40 finger bases and hand-relative weapon, rotating only the right upper arm.
The first -60/30degree X/Y trial had four actual ladder contacts at62/63/134/135,
preserved under `climb_r2/failures/four_ladder_contact_frames`. The -60/35 trial includes
those phases in its regression. All145 precloth native frames now clear sword/shield
against selected body/head/helmet and actual ladder triangles, with40 unchanged finger
bases. All12 game/side/back proof stills were inspected, cloak explicitly hidden.
See `precloth_native_checks.json` and `precloth_visual_review.json`. Fresh-cloth full
checks and complete visual review remain mandatory. Precloth scene SHA starts43586f3e; fresh cloth/cameras will change
the candidate hash. Always use final manifest/render receipts, never mix old proof
images with new banks. Proof filenames include their exact candidate SHA prefix.

Next heartbeat: read both progress files and stage logs; inspect arrow complete banks;
run arrow original asset/source-contact audits if absent; inspect R2 all three complete
native banks, actual cloth contact/seam/ascent/centering/shadow and original appearance.
Final R2 `checks.py` also runs `cloth_checks.py`: all rendered-thickness native cloth
triangles vs body/helmet/props/ladder and between layers, plus root-normalized endpoint
closure. Pinned and other contacts are reported separately, never silently waived.
The helper does not measure penetration depth or velocities; numeric reports require
full bank review and may trigger a preserved corrective cloth attempt.

The current main runner was loaded before the assets stage was added, so its deaths
need explicit asset checks (melee done, arrow pending). R2 pipeline includes assets.
Do not re-author approved R5's body/cloth to remove inherited attachment contacts.
All three new author verdicts remain pending; no sprites, installation or game use.

## Final 01:00 checkpoint: arrow and loop regressions

Main batch completed at06:36UTC. Arrow's full489 native samples/21 banks were inspected;
actual shaft/feather triangles reveal passive-shield intersections, including the final
hold. Original R1 folder and copied exact receipts remain under `failures/arrow_rendered_r1`.
Do not show R1 as ready. The prior search only tested a coarse exposed centerline.
New arrow_r2 fits a refreshed bone-parent torso entry with actual triangles against
sword/shield/arms/head/helmet and floor, then checks all visible integer native frames.
Its serial queued runner44004 waits for actual climb runner/child exit, preserving CPU priority
and every R5 original body/release/cloth curve. Complete original action curves are now
also compared in death asset_checks. All new body puncture choices require full bank review.

R2 climb runner50484 started fresh cloth with owned child41440 at06:36:23UTC. The new
cloth surface helper completed all145 R1 frames: normalized endpoint errors134mm on
shoulder wrap and276mm on mantle. Contact report contains body, shield, mail/coif and
layer overlaps, with pinned contacts separated. This is a RED loop regression from a
preserved failed scene, not permission to waive R2 results. Inspect final R2 report and
correct actionable loop/contact defects in a preserved revision before morning delivery.
The active R2 worker still completes the entire candidate for review; never change its
native input in place while it is solving. Preparation remains active for the next heartbeat.

## 02:00 preparation: native cloth and isolated closure trial

R2 fresh cloth completed at07:03:49UTC. All145 prop/body/ladder checks pass;
cloth surface audit records815 garment/body contact rows and normalized position
seams45mm (wrap) /398mm (mantle). These contact rows are not penetration depths
or permission to declare the cloth clear. R2 remains a preserved review candidate;
the owned runner50484 renders its entire action while arrow runner44004 waits.

Frozen cloth removed its vertex groups, so the first contact report's pin labels
were empty. The corrected helper recovers exact authored indices from climb_setup,
with a checked original/duplicated-shell vertex count. Corrected R1 audit has1105
contact rows; head/mail/coif pairs are fully pinned, torso/shield include unpinned
pairs. No contacts are silently waived. pin_anchor_checks compares those exact
pins against original chest-transported guard points at five phases; R1/R2 errors
are below1micrometre. There is no demonstrated pin detachment at those phases.

The first long Hermite closure trial overshot the half-metre correction cap; the
next endpoint assertion exposed a5mm/frame velocity residual in unchanged authored
pins. Both failed helpers/logs are retained under failures/cloth_loop_overshoot and
failures/cloth_loop_pinned_velocity. A bounded trial fits position over the last48
frames and unpinned velocity over the last12, preserving every authored pin.
The R1-derived climb_loop_audition is a cloth-recipe trial only, retaining R1's known
prop failures. New climb_r3 derives fresh R2 cloth, with maximum fitted changes51mm
(wrap) /397mm (mantle), sub-micrometre position/free-velocity seam, and explicitly
unresolved5mm/frame pinned velocity residual. This is an artist-fitted frozen display
layer, not a new physical solve or full smooth-loop pass. Its own native contact audit,
tail stills and complete game/quarter/side banks remain required before selection.
common routes each revision to its own output folder; new receipts cannot be mixed
with R2. No approved source, author verdict, game or installed sprites changed.

R3 full145-frame checks now record zero prop/body/ladder issues and5.8micrometre
maximum rendered-thickness position seam. They also record816 cloth contact rows:
unpinning the endpoint fit raises torso intersection pairs from194354 to276016;
one new inter-layer overlap is recorded. The guard baseline has no mantle/torso
intersection at original frame25; these R3 contacts cannot be waived as approved
source behavior. No penetration-depth test or complete visual review exists yet.
All27 tail diagnostic stills (nine per game/side/back) were self-inspected. Sword
grasp, shield backing and shown ascent remain readable, but the shield occludes
much of the mantle. Native visible_transport_audit verifies actual head mesh rises
0.519613m and follows neck movement at seven phases; skeleton movement alone was
not used as visual ascent proof. Full native banks must resolve visible clipping.

`launch.py --climb-r3` queues the isolated loop_revision_runner behind the already
owned main/climb/arrow runners; it refuses a duplicate R3 runner. The queue starts
no concurrent render, reuses only exact-hash full diagnostics, and stops starting
stages at08:00 Chicago. Assets/cameras/full-render/package/video gates remain
pending. Complete rendering is evidence gathering, not cloth clearance or approval.
The next heartbeat should inspect final R2 and R3 banks, specifically mantle/torso
and shield contacts, before choosing or repairing the climbing candidate.
