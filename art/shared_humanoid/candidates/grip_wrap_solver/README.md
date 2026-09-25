# Power grip on the upright spear: isolated static candidate

[`Byzantine_Spear_PowerGrip_CANDIDATE.blend`](Byzantine_Spear_PowerGrip_CANDIDATE.blend)
is a **single-frame pose candidate** built from a copy of Sol's
[aligned-knuckle candidate](../grip_pose_search/README.md). The right hand now
closes around the 33 mm shaft: palm against the shaft, all four fingers
wrapped, and the thumb closed over the index finger. It is not approved. The
guard idle, carry walk and thrust have not been transferred or retested, and
the approved `shared_spearman.blend` is untouched.

Sol's candidate aligned the knuckle row (2.80°) but left the shaft in front of
the fingertips. The author's review: "the spear is no longer against the palm,
it's outside the hand". Sol's overlap gate passed it, because it penalises only
penetration. [Before/after close-ups](review/compare_closeups_sol_left_power_grip_right.png):
Sol's candidate on the left, this one on the right.

## 1. The enclosure gate

[`art/tools/grip_enclosure.py`](../../../tools/grip_enclosure.py) `check_enclosure()`
adds the positive conditions of a power grip. A grip must pass it **and**
`grip_quality.check_grip`. Everything is measured on the evaluated, skinned
world mesh against the spear's evaluated world mesh. Its real octagonal faces
are used: at the grip the flats sit 14.96 mm from the axis and the corners
about 16.8 mm. Signed distances are negative inside the shaft.

| Criterion | Limit | Measured how |
|---|---|---|
| palm contact | −2 mm ≤ gap ≤ 3 mm | palmar half of the hand_r-dominant skin, within ±70 mm of the grip |
| finger wrap | proximal or middle phalanx pad ≤ 3 mm, each of index/middle/ring/pinky | pad side from the joint's flexion axis |
| wrap coverage | ≥ 200° | shaft-surface samples every 2° × 2.5 mm with palm or finger skin within 3 mm; skin deeper than 2 mm inside the shaft does not count |
| thumb | thumb 02/03 within 3 mm of the shaft or of the index/middle middle and distal phalanges, **and** it wraps the other way round the shaft from the fingers by ≥ 45° | signed sweep of the joint chain around the shaft axis |
| knuckle row | ≤ 10° from the shaft axis | world index_01 → pinky_01 heads |
| overlap | ≤ 2 mm per digit and for the palm | deepest vertex inside the real shaft faces |
| no crossing | 0 palm/forearm edges deeper than 2 mm inside the shaft, 0 wrist-region edges inside it, wrist region (forearm + palm within 35 mm of the wrist joint) outside it, 0 middle/distal phalanx triangles through palm triangles | edge sampling and triangle intersection |

Two limits were tuned; the rest are the brief's starting values.

- **Thumb sweep: 45°.** I started at 30°, but the palm-socket pilot's non-wrapping thumb scores 28°. Wrapped thumbs in every passing trial score 89-102°. 45° sits between the two.
- **Coverage: skin more than 2 mm inside the shaft no longer counts.** That change still leaves the wrist placement at 238°, because the wrist wraps the shaft that crosses it. Coverage must therefore be read together with the overlap and crossing criteria.

The report also lists triangle intersections between neighbouring digits. This is information only, not a gate criterion.

### Proof it rejects the old placements

From [`gate_controls.py`](gate_controls.py), reopened read-only at frame 16. See [`controls/`](controls/).

| Scene | Sol's gate | Enclosure gate | Failed criteria (numbers) |
|---|---|---|---|
| Sol's aligned knuckles (shaft outside the hand) | **pass** | **fail** | palm gap 47.4 mm; proximal pads 32-39 mm, middle 9.9-14.0 mm; coverage 68°; thumb counter-sweep 17° |
| Original wrist placement (`shared_spearman.blend`) | fail | **fail** | palm 10.6 mm inside the shaft; pads 12-56 mm; thumb 11°; knuckle row 33.56°; thumb 14.4 mm and pinky 5.9 mm inside; 25 palm/forearm edges cross the shaft |
| Palm-socket pilot | fail | **fail** | palm gap 5.85 mm; pinky pads 10.0/8.7 mm; thumb 28°; knuckle row 33.56°; middle 13.3 mm inside |

## 2. Close-until-contact solver

[`solve_grip.py`](solve_grip.py) `-- build` opens Sol's candidate and saves
this candidate under a new name. It changes **only pose-bone rotation
channels**; no mesh, skin weight, location or scale is edited.
`validate_saved.py` proves this against a SHA-256 of the mesh and weights and a
full 65-bone pose snapshot.

1. **Flexion axes from rest geometry** (`flexion_axes`).
   - **Fingers:** d × n, where d is the bone's rest direction and n the palm normal (forward × index-to-pinky row for a right hand). These axes land 0.6-0.8° from the rig's local X.
   - **Thumb:** it is pronated relative to the fingers, so the palm normal does not give its plane. Its axis is the distal phalanx's width across the nail (the largest principal axis of its rest vertices), signed toward the palm centroid. It lands 12.7° from local X. My first heuristic, "toward the little-finger knuckle", was 28° off and was dropped.
   - **Sign check on index_01:** +20° moves the tip 29.1 mm and the skin centroid 23.4 mm toward the palm.
2. **Upright wrist.** Sol's knuckle row was 3.9° from vertical, so a shaft laid parallel to it leaned 4.3° in the world and showed in the side sprites. hand_r turns 3.89° about the wrist joint (rotation channel only; the joint moves 0.0 mm), so the knuckle row, and with it the shaft, is vertical. The upperarm/lowerarm solution is Sol's, unchanged.
3. **Shaft placement.** The digits open to 0° flexion, keeping any non-flexion part of Sol's pose. The shaft axis is laid parallel to the knuckle row, 20 mm toward the wrist from the knuckle line, and its palmar depth is bisected until the palm skin is 0.25 mm away.
4. **Finger closure.** Each finger bisects its proximal joint until its skin is 0.25 mm from the shaft, then the middle joint, then the distal joint. The flexing phalanx's own first 35% (the joint-crease skin, which barely moves) is left out of its stop test.
5. **Thumb closure.** thumb_01/02/03 close the same way against the shaft or the index/middle middle and distal phalanges. The palm is an obstacle for 02/03.
6. **Depth iteration.** Closing the fingers pulls the palm-crease skin away, so the depth is re-bisected on the closed hand and steps 3-5 repeat. Round 1 ran at a depth of 35.4 mm and left a 10.2 mm palm gap. Round 2 converged at a depth of 24.2 mm with a 0.30 mm gap.

### Solved joint angles (flexion about the rest axes, degrees)

| Digit | proximal | middle | distal | Sol's candidate |
|---|---|---|---|---|
| index | 64.7 | 75.7 | 37.6 | 48.0 / 77.1 / 77.1 |
| middle | 86.4 | 69.8 | 47.0 | 48.0 / 77.1 / 77.1 |
| ring | 95.3 | 60.4 | 57.0 | 48.0 / 77.1 / 77.1 |
| pinky | 53.3 | 86.2 | 26.1 | 53.6 / 77.1 / 77.1 |
| thumb (01/02/03) | 1.3 | 0.0 | 46.9 | 11.7 / 24.6 / 85.4 |

Every joint stopped on a 0.25 mm contact, and none hit its flexion limit. thumb_02 met contact at 0.0°, because closing thumb_01 had already laid the thumb on the index finger.

## 3. Named socket

Manifest: [`attachment_frames_power_grip.json`](attachment_frames_power_grip.json). The body socket
`right_palm_power_grip` (role `right_hand`, bone hand_r) is the shaft axis
inside the wrapped fist, at translation (−0.030977, 0.086925, −0.002171) m in
the bone frame. It pairs with Sol's unchanged prop socket `spear_main_grip`.
The spear is attached with `attachment_sockets.align_by_names`. The manifest
also records the solved hand_r and digit quaternions and the flexion axes: the
socket is valid only with that finger pose. In the scene,
`SOCKET.RightPalm.PowerGrip` replaces Sol's `SOCKET.RightPalm.ShaftGrip`.

## 4. Fresh-process validation

[`validate_saved.py`](validate_saved.py) writes [`validation.json`](validation.json): **PASS**.

| Check | Result |
|---|---|
| Sol's gate | pass; knuckle row 0.00°; sampled overlap index 1.14, middle 0.67, ring 0.52, pinky 1.76, thumb 0 mm; palm 1.04 mm inside his 16.5 mm cylinder (the real flats are 0.30 mm clear); forearm clear by 61.7 mm |
| Enclosure gate | pass |
| palm gap | 0.30 mm |
| pad gaps (proximal / middle) | index 0.31 / 0.77, middle 0.25 / 0.42, ring 0.25 / 0.57, pinky −0.50 / 1.37 mm |
| deepest overlap | pinky 0.50 mm; all others 0 |
| coverage | 300° palm + fingers (largest open window 60°); per finger index 164°, middle 188°, ring 194°, pinky 154° |
| finger sweep around the shaft | index 166°, middle 201°, ring 208°, pinky 151° |
| thumb | 0.25 mm from the index/middle, counter-sweep 92.5°, 11.0 mm from the shaft (it closes over the index, not on the shaft) |
| crossing | wrist region 47.3 mm clear; 0 crossing edges; 0 digit triangles through the palm |
| socket | body/prop frames agree within 0.03 µm, 0.0°; markers within 0.08 µm |
| changed bones | hand_r + 15 digit bones, rotation channels only; mesh and weights byte-identical |
| spear | intersects only the arm mesh (70 contact triangle pairs); no body, tunic, shield or helmet contact |

### Hand mesh strain

The table uses mesh-space edge-length change and the same edge selection as Sol's `hand_grip.py`.

| | fingers max / p99 / median | palm max / p99 / median |
|---|---|---|
| **this grip vs rest mesh** | 125.6% / 62.3% / 3.0% | 58.5% / 50.9% / 5.9% |
| Sol's fist vs rest mesh | 126.5% / 74.3% / 3.5% | 46.3% / 42.8% / 4.8% |
| approved fist vs rest mesh | 128.7% / 78.6% / 3.3% | 61.2% / 47.4% / 3.8% |
| Sol's metric (world, vs Sol's fist) | **142%** | **28%** |

This **fails Sol's 2% limit**. That limit was written for an elbow swing with
the fingers untouched. Any re-articulation of these linear-blend-skinned knuckles
exceeds it, and the approved fist already strains its knuckle rows by up to
129% against the rest mesh. The worst edges are the dorsal PIP rows
(index_01↔index_02).

Against the rest mesh, this grip's fingers are within the approved fist on
every statistic. The palm is not: median 5.9% against 3.8%, and p99 50.9%
against 47.4%. That comes from the larger middle/ring knuckle flexion.

No warping is visible in the close-ups. So I judge that the source skinning
**can** produce this wrap, and I did not execute a purpose-built grip mesh. If
the author does see knuckle or palm warping, the fallback is a purpose-built
grip-fist mesh with a 33 mm channel, weighted to hand_r. It would be swapped in
only for spear actions. It is not built.

## 5. Spear length and rig scale (flag, not fixed)

The prop inherits two non-uniform scales through its socket:
- the `Shared_Humanoid_Height` Z scale of 0.9;
- the arm chain's non-unit pose scales (hand_r 0.988/1.031/0.993, lowerarm_r 0.997/1.051/0.954).

As a result, the upright spear's evaluated length is **2.5495 m** against its
2.860 m mesh. For comparison: 2.860 m in the approved blend, 2.574 m in the
palm-socket pilot, 2.578 m in Sol's candidate, and 2.563 m in the leaning
variant here. In the world, the spear's own X, Y and Z axes are scaled 0.992,
1.034 and 0.891 and sit up to 2.7° off square. Its section therefore spans
14.96-16.85 mm from the axis, against 15.10-16.34 mm in the mesh. Any prop
attached through `attachment_sockets` has this. It is a rig-architecture
decision and is left as is.

## 6. Trials and what failed

Scans ran at 12-28 mm toward the wrist; the full trial data is in the `scan_report*.json` files.

- **12-16 mm:** the thumb meets nothing and flexes to its limit. At 12 mm the index/pinky pads sink 2.2-3.7 mm into the shaft. Fails.
- **18 mm:** passes the enclosure gate, but the pinky sits 1.37 mm inside the real faces, which is more than 2 mm inside Sol's idealised cylinder. Fails his gate.
- **20 mm:** chosen. Both gates pass and every joint makes a clean contact.
- **22-28 mm:** the ring (and from 26 mm the middle) MCP reaches 100° without touching the shaft, and the thumb starts 1.4-2.5 mm inside the index finger.
- **Leaning variant (`-- scan --leaning`):** same result at 20 mm, but the spear tilts 4.33°. This was the first build.
- **Neighbour obstacles (`--neighbours`):** each finger also stops on the finger closed before it. The pinky then touches the ring while still open, so its proximal joint cannot flex and its wrap collapses to an 81° sweep. Rejected.
- **Pinky spread 4/8/12° (`spread_scan`):** ring-pinky triangle intersections go 72 → 86 → 85 → 53, pinky overlap grows, and Sol's gate fails at 8° and above. Rejected.
- **Solver bugs found on the way:**
  - A rigid armature-space spear placement cannot be represented under the hand bone's pose scale; the spear is now placed in the hand frame, as the socket API does.
  - Writing hand_r through its pose matrix changed its location and scale channels; the turn is now rotation-only.
  - Palm contact made with open fingers was lost when they closed; this is fixed by the depth iteration.
  - A thumb that met nothing curled through the palm (39-52 triangles); the palm is now an obstacle.

## 7. Open problems

- **Ring-pinky interpenetration.** 72 intersecting triangle pairs on facing finger sides, where the ring MCP flexes 95° and the pinky 53°. 16 pinky vertices lie up to 2.8 mm inside the ring, and 13 ring vertices up to 1.1 mm inside the pinky. It is hidden in every close-up. Sol's fist has 32 pairs and the approved fist 4.
- **Thumb-index contact.** 11 intersecting triangle pairs. One index vertex lies 0.46 mm inside the thumb; the thumb does not enter the index finger.
- **Ring MCP at 95°.** This is at the high end of a real ring finger's range. It follows from the knuckle arc: the middle and ring knuckles are 33.7-34.0 mm from the shaft axis, against 29.0 mm for index and pinky.
- **Thumb position.** The thumb rests on the index finger 11 mm off the shaft, which the brief allows. thumb_02 stays at 0°.
- **Static pose only.** No action transfer, keyed or half-frame checks, or motion review has been done. The author must approve this static grip first.

## Review images

- **Close-ups (640 px, Sol's framing):**
  - [front](review/power_grip_front.png)
  - [finger side](review/power_grip_finger_side.png)
  - [wrist side](review/power_grip_wrist_side.png)
  - [top](review/power_grip_top.png): leans 12° and is clipped just above the fist, so the shaft section shows.
  - [palm side](review/power_grip_palm_side.png)
  - [palm side, spear hidden](review/power_grip_palm_side_spear_hidden.png)
- **Game size (0.01775 m/px, figure about 87 px tall, 30° orthographic from −Y in 45° steps):**
  - [8 facings enlarged 3× nearest-neighbour](review/power_grip_sprites_8_facings_3x.png)
  - [native](review/sprites/power_grip_sprites_8_facings_native.png)
  - [Sol's candidate above, this one below](review/compare_sprites_sol_top_power_grip_bottom.png)
- **Before/after close-ups:** [Sol's candidate left, this one right](review/compare_closeups_sol_left_power_grip_right.png)

## Reproduce (Blender 4.4, from the repo root)

```powershell
$b = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$f = '--background', '-t', '2', '--factory-startup', '--python-exit-code', '1'
$d = 'art/shared_humanoid/candidates/grip_wrap_solver'
$sol = 'art/shared_humanoid/candidates/grip_pose_search/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend'
& $b @f $sol --python "$d/solve_grip.py" -- build          # also: -- scan [--leaning|--neighbours], -- spread_scan
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/validate_saved.py"
& $b @f art/hoplite/shared_spearman/shared_spearman.blend --python "$d/gate_controls.py" -- approved_wrist_placement
& $b @f art/shared_humanoid/candidates/attachment_socket_pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend --python "$d/gate_controls.py" -- palm_socket_pilot
& $b @f $sol --python "$d/gate_controls.py" -- sol_aligned_knuckles
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/render_review.py" -- power_grip
& $b @f $sol --python "$d/render_review.py" -- sol_aligned_knuckles sprites_only
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/render_review.py" -- power_grip compare
```

The whole sequence takes about 2 minutes. No Blender window or game is opened.
