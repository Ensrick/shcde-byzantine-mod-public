# Three Varangian sword/shield attempts, morning review

Requested 2026-10-08 for 08:00 America/Chicago on October 9.
Author approval is pending for every new attempt. No sprites or game installation.

The serial headless runner writes its live state to
`art/varangian/review/sword_remaining_overnight_r1/progress.json`.
Each action has its own native scene, manifest, timestamped stage logs,
full native game/quarter/side frame banks and MP4s. Files are on C: because D: is full.
Workers run hidden, below normal priority, with two Blender threads.

1. Melee: approved disease R5 body/release/passive shield/frozen cloth unchanged,
   with a dark ground blood pool and drops appearing at impact/settling.
2. Arrow: same approved weighted fall, immediate frame2 arrow, dropped sword.
   Coarse entry search is followed by actual per-frame arrow/body surface tests.
   This is a derivative attempt, not a new independent physics solve.
3. Ladder: original R7 sword model and fingers, Vanguard R94 checkpoint movement,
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

Resume with the bundled Python and this directory's runner.py. It skips only stages
whose own completion record has exit_code 0. To rebuild an affected action, archive
its receipts/logs/candidate/frames first and remove only its dependent stage entries;
do not mix renders from different candidate hashes. Do not modify donor scenes.

The morning report automation should pause itself after delivery. Any overnight prep
automation should remain quiet and pause when preparation is complete or at 08:00.

## Midnight preparation checkpoint, October 9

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
