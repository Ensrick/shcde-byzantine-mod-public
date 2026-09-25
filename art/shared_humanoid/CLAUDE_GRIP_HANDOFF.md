# Spear grip handoff for Claude

The immediate task is to fit the upright Byzantine spear into the **existing,
unwarped right fist**. The author observed the shaft crossing the two lower
fingers, with the knuckle row tilted relative to the shaft. This is an art and
rigging correction only. Do not change the armor or helmet while the author
looks for replacement models. Do not launch Blender's desktop UI or the game;
all current probes use headless Blender 4.4.

## Preserve the baseline

The approved assembly is
[`../hoplite/shared_spearman/shared_spearman.blend`](../hoplite/shared_spearman/shared_spearman.blend),
with backup tag `byzantine-spearman-idle-2026-09-25`. It contains the guard idle,
carry walk and preliminary underarm thrust described in
[`ANIMATION_NOTES.md`](../hoplite/shared_spearman/ANIMATION_NOTES.md). Do not
overwrite this file until an isolated candidate has passed geometry and visual
review and the author accepts it. Keep the shared body, two-layer tunic, pants,
boots, hand mesh and finger shape intact.

## What the diagnostics established

- `hand_r.head` is the **wrist**, not a grip point. The first spear placement
  ran through it. [`attachment_sockets.py`](../tools/attachment_sockets.py) and
  the [attachment guide](ATTACHMENT_GUIDE.md) define separate named body and
  prop grip frames.
- The first palm-socket candidate moved the shaft out of the wrist, but its
  knuckle row was still **33.56°** off the spear axis. The ring and pinky had
  sampled shaft overlap of **8.29 mm** and **6.24 mm** respectively, so that
  candidate is rejected. The [pilot README](candidates/attachment_socket_pilot/README.md)
  and [`grasp_quality.json`](candidates/attachment_socket_pilot/grasp_quality.json)
  record it. A wrist-clearance result does not mean a convincing hand grip.
- Reducing the 33 mm shaft to 24 mm would still cross both lower fingers;
  reducing it enough to clear them alone would make it implausibly thin. The
  hand **orientation and the shaft position must be solved together**.
- Rotating only the hand to put the index-to-pinky knuckle line along the spear
  moves the wrist by about 56 mm. Adjust the elbow and upper arm through the
  rig so the whole limb stays connected. Do not deform finger geometry to hide
  a fit problem. A pose that looks correct from the front can still cross the
  palm from the side.

## Required review before adopting a candidate

Run the reusable [`grip_quality.py`](../tools/grip_quality.py) check on the
**evaluated skinned mesh** and review close renders from front, finger side,
wrist side and above. Measure knuckle-to-shaft angle, wrist and palm clearance,
and overlap of each digit with the shaft. Wrapped fingers may touch the handle;
the shaft must not visibly pass through the palm, wrist or lower fingers. Also
inspect the entire body at standing and representative guard-idle, carry-walk
and thrust frames. Reopen the saved candidate in a fresh headless process so
the test cannot accidentally depend on unsaved state.

After the static fit, attach the spear with a named grip socket local to the
hand, rather than a world-space correction on every frame. Preserve the
original finger pose. If arm motion needs retargeting, transfer the corrected
arm chain into each action and check all keyed and half frames. The existing
thrust is only preliminary; do not treat a clean standing grip as a completed
attack or game-ready sprite. Keep rejected trials in the candidates directory
and record why they failed so future agents do not repeat them.

## Isolated corrected standing pose

The new [candidate blend](candidates/grip_pose_search/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend)
is a **static pose proof**, derived from the prior socket pilot; it does not
replace the approved assembly. Its
[builder](candidates/grip_pose_search/build_aligned_candidate.py),
[named socket manifest](candidates/grip_pose_search/attachment_frames_aligned.json),
and [reopen validator](candidates/grip_pose_search/validate_saved.py) make the
result reproducible. The whole right arm is solved from shoulder through elbow
to the wrist; the four proximal finger bones rotate together by −30° locally.
No mesh vertices, skin weights, or finger shapes are edited. The source hand
remains the basis of the grip.

In the saved-blend [static report](candidates/grip_pose_search/saved_grip_quality.json),
the index-to-pinky knuckle line is **2.80° from the spear's axis** (4.33° from
world vertical). Ring and pinky have zero sampled shaft overlap; middle reaches
1.71 mm across three sampled vertices, thumb 1.14 mm, index zero. The sampled
palm and forearm surfaces clear the spear. The socket and its visible marker
agree with the prop to less than 0.2 µm. The numeric gate passes for this one
pose. Compare the saved [front](candidates/grip_pose_search/review/grip_front.png),
[finger-side](candidates/grip_pose_search/review/grip_finger_side.png), and
[wrist-side](candidates/grip_pose_search/review/grip_wrist_side.png) renders.
The fingers make contact near their tips; a more secure wrap can be polished
later, but any change must retain the no-wrist/no-palm-crossing checks.

To reproduce from the repository root using Blender 4.4:

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$pilot = 'art/shared_humanoid/candidates/attachment_socket_pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend'
$candidate = 'art/shared_humanoid/candidates/grip_pose_search'
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 $pilot --python "$candidate/build_aligned_candidate.py"
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 "$candidate/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend" --python "$candidate/validate_saved.py"
```

**Next for Claude:** carry this coupled arm/finger pose and the named grip
attachment into *copies* of the three existing actions. Validate every keyed
and half frame of guard idle, carry walk and underarm thrust, then inspect all
eight sprite facings at output size. Ensure the fist stays on the spear, the
shield stays on the left forearm, and nothing cuts through equipment or the
body. Reopen the saved animated file for validation. Do not merge it into the
approved assembly or call it game-ready until those checks and the author's
visual review pass. The preview is a clear improvement in the standing pose,
but animation transfer is still open.
