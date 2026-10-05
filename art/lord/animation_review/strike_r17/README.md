# R17 Lord overhead attack trial

Status: **latest complete-path attempt failed at frame 47**; no new animation
scene saved, author approval, sprite export or deployment. The accepted source
remains unchanged. Subsequent isolated solver tests have not produced an attack.
The authoritative result of each run is `authoring_report.json`. A saved scene
is allowed only after every whole-pose authoring check through recovery passes.
The independent `verification.json` and actual multi-view review remain separate
gates. An animation passing numerical checks can still look wrong.

## Protected source and scope

- Scene: `../overhead_r13/raised/Lord_R13_Overhead_Preparation.blend`, frame 96.
- SHA256: `a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
- Only new action curves and native pose controls may change. Original meshes,
  UVs, weights, materials, rest rig, actions, curled fists and constraint ranges
  are protected. No finger edits, limb stretch or limit widening.
- The adjusted entry is a trial: bringing the shoulder girdle forward and
  solving both complete arms together clears armor where R13 clothing touched.
  This does not withdraw the author's approval of R13's static appearance.
- `body_prior.json` contains only trunk/head/leg/backstep transforms from the
  earlier local R15 body adaptation; **it is not successful human motion proof**.
  That timing/path is evaluated independently here, without the rejected arms.
- Original CC0 KayKit Knight `2H_Melee_Attack_Chop` was inspected in the earlier
  work as a whole-body coordination reference. Its short proportions, different
  weapon and lead-hand order are not an exact donor for this Lord's grasp.
- After reinspecting the full donor contact sheet, the current trial uses its
  chest-relative hand travel as a weapon-path guide
  (frames 17.15–29.4 cut, 29.4–49 recovery). Cartoon travel is scaled by 2.0;
  the final 24 frames blend the guide back into our held overhead entry. The
  Lord's original asymmetric grasp is kept; donor finger poses are never copied.
  The body/backstep adaptation remains separate and requires visual review.
- A direct donor hand-turn guide was rejected: the different original weapon
  orientation drove our rearward mace sideways. `failed_path_front.png` is the
  actual stopped frame 36, not a finished result. The latest trial adapts the
  inspected overhead-to-forward cut into the actual Lord haft/vertical plane,
  and delays the torso/backstep contribution until descent phase 0.38. These
  are trial authoring choices, not exact donor retargeting or human motion proof.
- Cape is transported with the torso. No new cloth simulation is claimed.

## Implementation

`coupled.py` fits both original native shoulder/elbow/forearm/wrist chains in
one bounded solve. The right original grasp determines the weapon transform;
the left palm, original orientation and asymmetric channel are fitted together.
There is no independent shaft-roll guide and no R15 left-hand 165-degree roll.
Every entire pose must pass the sealed R16 structural and equipped guards before
any of its keys can be retained; one failed pose stops scene publication.

`author.py` also predicts the actual weighted upper-arm garment surface as a
fitting guide. It reads the evaluated modifier prefix **before the Armature**:
this scene has a donor-bind correction there. Using raw mesh vertices produced
a 38.6756 mm mismatch and was rejected. With the prefix, the source prediction
matches actual Blender evaluation to 0.000266 mm; the checked failed moving pose
matched within 0.000315 mm. These values are calibration, not animation approval.
The final gate always uses actual evaluated surfaces, not the predictor.

The isolated projected solver now corrects nonlinear paired-palm closure and the
source shaft-channel cosine while respecting the original native bounds. Its
static contact-only result must not be presented as success: the latest test
held a safe grasp but its shaft was still roughly 69 degrees from the requested
upright target. This is incomplete solver research, not a new working recipe.
The authoring script also rejects a complete contact-safe sequence if the mace
never descends into a strike. Target attainment and full visual review are
required independently of contact checks.

Scope of geometry checks: nonempty distal upper-arm, forearm, hand and bracer
selections versus actual torso triangles and a closed conservative torso hull;
mace versus torso. The proximal 30% of each upper arm is excluded to avoid
treating its intentional shoulder seam as a free arm surface. Other costume
contacts and visual anatomy still require review. Quarter-frame reopening adds
actual boot-ground and native continuity checks.

## Retained failures

`rejected_*.json` preserve the actual stopped runs. Early versions stopped on
upper-arm/chest contact or shaft-channel alignment. Source calibration was fixed
before continuing; no acceptance threshold or constraint seal was loosened.
Low collision-guide weights still allowed a 4.2 mm sleeve penetration at frame
35. A stronger solve then stopped at frame 30 on shaft-channel alignment; it did
not publish an action. The arbitrary 160-degree shaft guide was replaced after
source reinspection. It then stopped at frame 36 on palm closure and sleeve
contact. Changing the per-parameter step allowance did not fix that and was
retained as a rejected run. The timing/plane correction is another trial, not a success
claim. `diagnose_skin.py` and `diagnose_failed_pose.py` reproduce the measurements.
That full-path correction stopped at frame 47 on lost grasp; the rejected receipt
is `rejected_plane_timing_47.json`. The code's later isolated projection changes
have not been validated on a complete action. No passing `verification.json` or
full-action render receipt exists for R17.

## Reproduction, headless

From the repository root, use `animation_review/run_review.ps1` with the protected
source, `strike_r17/author.py`, mode `motion`, and a distinct log tag. Set
`OPENBLAS_NUM_THREADS=1` for the process to avoid small fitting calculations
competing with other chats' renders. The authoring script does not start the game.

After a complete candidate is actually saved, run `verify.py` on the protected
source: it retains the source guard then reopens the candidate and reads the baked
keys at quarter frames, including recovery. Run the workbench `preserve` on the
source/candidate, then `render.py` on the candidate with mode `review`. Package
with bundled Python and `package.py`. Inspect all rendered phases before showing
it as a correction. The GIF samples every third frame at 30 fps, with explicitly
added endpoint review holds. No game install is authorized by these commands.
