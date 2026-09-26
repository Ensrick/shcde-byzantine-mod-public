# Power grip on the upright spear: isolated static candidates

Two **single-frame pose candidates** for the Byzantine spearman's right hand,
both built from a copy of Sol's
[aligned-knuckle candidate](../grip_pose_search/README.md). Neither is approved.
The guard idle, carry walk and thrust have not been transferred or retested, and
the approved `shared_spearman.blend` is untouched.

| Candidate | Blend | Wrist | Fingers |
|---|---|---|---|
| **U. Neutral wrist, cupped fingers, on the uniform-scale base** (second review) | [`uniform_neutral_cup/Byzantine_Spear_PowerGrip_UniformScale_NeutralCup_CANDIDATE.blend`](uniform_neutral_cup/Byzantine_Spear_PowerGrip_UniformScale_NeutralCup_CANDIDATE.blend) | straight: 0° flexion, 8° radial deviation; shoulder and elbow re-solved | the approved fist's curl, scaled down until the skin is within 1 mm of the shaft |
| A. The same on Sol's base, for comparison | [`neutral_cup/Byzantine_Spear_PowerGrip_NeutralWrist_Cup_CANDIDATE.blend`](neutral_cup/Byzantine_Spear_PowerGrip_NeutralWrist_Cup_CANDIDATE.blend) | as U | as U |
| B. First power grip (first review) | [`Byzantine_Spear_PowerGrip_CANDIDATE.blend`](Byzantine_Spear_PowerGrip_CANDIDATE.blend) | Sol's bent wrist (25° flexion, 66° radial) plus a 3.89° turn | each joint closed until it touches |

U is built on the [uniform-scale spearman](../uniform_scale/README.md) and A on
Sol's candidate, with the same method (section A). The solver takes its base,
object names and output folder as arguments (sections B.5 and U).

## U. On the uniform-scale base (`uniform_neutral_cup/`)

The [uniform-scale candidate](../uniform_scale/README.md) (commit 609159a) is the
approved spearman with the 0.9 height scale baked in: every object has scale 1,
the spear is 2.860 m, and **its rest pose is the approved standing pose**. The
solve is the one in section A, with three adjustments for that rest:
- **Wrist reference.** The rest wrist is the approved standing wrist, not a straight one. `--wrist-rest-q` gives it: the approved blend's frame-16 hand_r quaternion (0.99111, 0.12526, 0.00253, 0.04480), which the uniform build made the rest. Wrist angles are the rest offset composed with hand_r's channel, so they mean the same as in A. On this base the approved standing wrist reads 4.8° flexion and 14.6° radial deviation; on the old rig, 5.4° and 14.4°.
- **Elbow.** The rest elbow is already bent 58.1°. `--elbow-total-deg 92` sets the total flexion (A's world elbow was 92.2°): a 34.5° hinge from the rest.
- **Fingers.** The rest is the approved fist, so `--cup-target base` blends toward it. `source` would add another 30° at the knuckles.

The shaft position (14 mm) and forearm heading (15° out) were re-scanned on this base and came out the same as in A (`uniform_neutral_cup/trials/`).

| | Sol's candidate | first grip (B) | **U** |
|---|---|---|---|
| wrist flexion | 25.9° | 25.1° | **0.0°** |
| wrist radial deviation | 70.1° | 66.4° | **8.0°** |
| hand twist about the forearm | 13.8° | 12.5° | **0.0°** |
| geometric check: forearm axis vs wrist-to-knuckle axis, less the T-pose rest's 3.9° / −5.0° | 37.3° / 63.8° | 34.5° / 60.2° | **1.1° / 7.5°** |
| Sol's gate | pass | pass | **pass** (finger overlap 1.98 mm each, limit 2.00) |
| enclosure gate | **fail** (palm 47.4 mm off) | pass | **pass** |
| spear length | 2.578 m | 2.5495 m | **2.860 m** |

Candidate U in detail (`uniform_neutral_cup/validation.json`, fresh process: PASS):
- **Arm:** elbow 92.0°; forearm 15° outward and 13.1° above level (7.8° in A: the baked arm is shaped differently); upper arm 14.3° out and 7.6° forward; clavicle unchanged. The fist is 19.7 cm higher than the standing pose.
- **Spear:** 2.860 m, 0.00° from vertical, butt 14.4 mm above the ground, grip 1.155 m above the butt. It touches nothing but the hand.
- **Arm clearance:** arm-body 327, arm-cuirass 330 and right sleeve-cuirass 178 triangle pairs. The base standing pose has 357, 401 and 209, plus 80 sleeve-body pairs.
- **Fingers** (knuckle / middle / end, degrees from straight): index 40.1 / 67.0 / 67.5, middle 64.9 / 67.1 / 67.8, ring 65.6 / 66.7 / 67.2, pinky 9.7 / 76.4 / 77.1. The thumb_01 stays at the approved pose; 02/03 are 12.5 / 48.8. The index and pinky knuckles stop where their proximal phalanges land (A.2); the pinky's lands sooner here than on Sol's base.
- **Palm:** 0.71 mm off the shaft (2.10 mm in A). Deepest overlap 0.999 mm, on the pinky's base, which also sets the depth.
- **Enclosure detail:** coverage 238°; pad gaps (proximal / middle) index −0.61 / 9.14, middle −0.43 / 7.03, ring 2.50 / 8.20, pinky −1.00 / 21.53 mm; the thumb rests 1.0 mm into the index/middle skin with an 84.1° counter-sweep.
- **Finger-to-finger intersections (information only):** index-middle 16, thumb-middle 20; no ring-pinky pairs.
- **Strain against this base's rest (the approved fist):** fingers max 118% on one edge of the pinky's proximal phalanx (the next worst are 47-52%), p99 28%; palm max 29%. No warping shows in the close-ups.

Trials (`uniform_neutral_cup/trials/`):

| Scan | Result |
|---|---|
| heading 15° out, 11-16 mm | 11-14 mm pass (palm 2.55 / 1.81 / 1.19 / **0.71** mm); 15-16 mm fail finger wrap (ring pad 3.4-3.6 mm) |
| headings 30°, 22.5° and 7.5° out, and straight ahead, at 13 and 14 mm | all pass at 13 mm (palm 1.84 / 1.58 / 1.00 / 1.32 mm); at 14 mm, 30° and 22.5° pass (0.98 / 1.04 mm), 7.5° and straight ahead fail finger wrap. 15° out has the closest palm and fewer arm contacts than 7.5° or straight ahead; 22.5° and 30° move the fist 4-8 cm further out. |

**Hand-local grip data for equipped actions:**
[`uniform_neutral_cup/power_grip_hand_local.json`](uniform_neutral_cup/power_grip_hand_local.json).
It loads with `attachment_sockets.load_manifest` and holds only hand-local data, no arm or standing pose:
- `digit_pose`: the 15 finger and thumb quaternions, relative to this rig's rest. Key them unchanged in every frame; the socket is valid only with exactly this finger pose.
- `body_sockets.right_palm_power_grip`: the shaft axis in hand_r's frame.
- `prop_sockets.spear_main_grip`: 1.155 m above the butt. Sliding it along the shaft (for example back to 0.985 m) leaves the hand-local socket valid.
- `wrist`: hand_r's channel for a straight wrist on this rig, and the solved one. The author's rule for actions is 8° at most in flexion and deviation; twist and the fist's turn about the shaft are free.

**Variant switch for a lower, hanging arm** (if the author asks for it):
`--forearm-elevation-deg` solves the radial deviation that puts the forearm at a given elevation, replacing `--wrist-radial-deg`. The approved hanging arm is:

```powershell
--forearm-elevation-deg -20.6 --elbow-total-deg 58.1 --abduction-deg 7
```

Tried once, not kept. It needs **41.7° of radial deviation** on this base. The estimate for the old rig was about 35°, because there the knuckle row sits 6° closer to square. The fist sits at 1.025 m. Both gates pass, the palm is 0.71 mm off, the spear is 2.860 m, and the validation passes; its wrist check is waived because the wrist is solved, not limited. The grip itself is identical, because it is hand-local.

Images (`uniform_neutral_cup/review/`):
- [collage, approved / neutral cup on Sol's base / neutral cup on the uniform base](uniform_neutral_cup/review/compare_closeups_approved_solbase_uniformbase.png), × front, finger side (clipped 5 mm in front of the fist in every column), wrist side;
- [collage, Sol / first grip / U](uniform_neutral_cup/review/compare_closeups_sol_current_uniform_neutral_cup.png);
- top view: [tight](uniform_neutral_cup/review/closeups_tight/uniform_neutral_cup_top_tight.png) and [0.38 m](uniform_neutral_cup/review/uniform_neutral_cup_top.png);
- [8 facings, 3× nearest-neighbour](uniform_neutral_cup/review/uniform_neutral_cup_sprites_8_facings_3x.png), 0.35 px pixel filter, zero spread within each 3×3 block;
- [sprite comparison](uniform_neutral_cup/review/compare_sprites_approved_current_uniform_neutral_cup.png): this base's standing pose (labelled approved; the uniform build keeps the approved look) / first grip / U;
- tight close-ups in `closeups_tight/`.

Reproduce (variables as in the Reproduce section):

```powershell
$us = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$u = "$d/uniform_neutral_cup/Byzantine_Spear_PowerGrip_UniformScale_NeutralCup_CANDIDATE.blend"
$ucup = '--arm', 'neutral', '--forearm-azimuth-deg', '-15', '--wrist-radial-deg', '8', '--abduction-deg', '12',
        '--elbow-total-deg', '92', '--wrist-rest-q', '0.9911090135574341', '0.12525689601898193', '0.0025300164707005024',
        '0.04480217397212982', '--fingers', 'cup', '--cup-target', 'base', '--cup-base-contact', 'curl_on',
        '--butt-above-ground-mm', '14.4'
& $b @f $us --python "$d/solve_grip.py" -- build @ucup --back-mm 14 --out-dir "$d/uniform_neutral_cup" `
    --out-name Byzantine_Spear_PowerGrip_UniformScale_NeutralCup_CANDIDATE.blend
& $b @f $u --python "$d/validate_saved.py"
& $b @f $u --python "$d/render_review.py" -- uniform_neutral_cup --review-dir "$d/uniform_neutral_cup/review"
& $b @f $us --python "$d/render_review.py" -- approved --sprites-only --review-dir "$d/uniform_neutral_cup/review"
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/render_review.py" -- current_power_grip --sprites-only --review-dir "$d/uniform_neutral_cup/review"
& $b @f $u --python "$d/render_review.py" -- uniform_neutral_cup --compare --review-dir "$d/uniform_neutral_cup/review"
& $b @f $approved --python "$d/render_review.py" -- approved --closeups-only --review-dir "$d/uniform_neutral_cup/review"
& $b @f $u --python "$d/render_review.py" -- uniform_neutral_cup --compare --review-dir "$d/uniform_neutral_cup/review" `
    --compare-name compare_closeups_approved_solbase_uniformbase.png --columns "APPROVED=$d/uniform_neutral_cup/review/approved" `
    "NEUTRAL CUP  SOL'S BASE=$d/neutral_cup/review/neutral_cup" "NEUTRAL CUP  UNIFORM BASE=$d/uniform_neutral_cup/review/uniform_neutral_cup"
# the hanging-arm variant, into a folder of its own
& $b @f $us --python "$d/solve_grip.py" -- build @ucup --forearm-elevation-deg -20.6 --elbow-total-deg 58.1 --abduction-deg 7 `
    --back-mm 14 --out-dir <folder>
```

In the variant, `--forearm-elevation-deg` overrides `@ucup`'s `--wrist-radial-deg 8`, and the later `--elbow-total-deg` and
`--abduction-deg` override the earlier ones.

## A. Neutral wrist, cupped fingers (`neutral_cup/`)

The author's review of candidate B:
- **Wrist:** "the wrist is at an odd angle". The hand should sit straight on the forearm, and the shoulder and elbow should carry the pose.
- **Fingers:** they prefer the source fist's cupped finger shape to closing each joint separately until contact.

[Close-up collage](neutral_cup/review/compare_closeups_sol_current_neutral_cup.png):
columns Sol's candidate / candidate B / candidate A; rows front, finger side,
wrist side, all in Sol's framing. At the new fist height, the left forearm hides
the fist from Sol's finger-side camera. That one tile is therefore rendered with
the camera clipped 5 mm in front of the hand, and is labelled "left arm clipped".

### A.1 Wrist and arm

All four columns were measured by one script from hand_r's rotation channel.
The rig's rest pose is a straight wrist.

| | approved | Sol's candidate | candidate B | **candidate A** |
|---|---|---|---|---|
| wrist flexion | 5.4° | 25.9° | 25.1° | **0.0°** |
| wrist radial deviation | 14.4° | 70.1° | 66.4° | **8.0°** |
| hand twist about the forearm | 0.3° | 13.8° | 12.5° | **0.0°** |
| elbow flexion (world) | 58.1° | 20.9° | 20.9° | 92.2° |
| forearm | 20.6° below level | 42.2° below | 42.2° below | 7.8° above |
| fist height (knuckle centre) | 0.968 m | 0.961 m | 0.954 m | 1.133 m |
| spear butt above the ground | 14.4 mm | 106.8 mm | 80.0 mm | 14.4 mm |

How the arm is solved (`solve_grip.py --arm neutral`, method steps 7-8):
- **Wrist:** hand_r carries only 8° of radial deviation; flexion and twist are 0. The 3.89° wrist turn of candidate B is gone.
- **Why the forearm is level:** with a straight wrist the knuckle row sits 14.9° off square to the forearm. A vertical spear, parallel to the knuckle row, therefore needs the forearm within a few degrees of level. The 8° of radial deviation brings it to 7.8° above level. The approved hanging forearm (20.6° down) would need about 35° of radial deviation.
- **Elbow and forearm:** the elbow is a 90° hinge about lowerarm_r's flexion axis; it measures 92.2° in the world because of the rig's 0.9 Z scale. The forearm heads 15° outward from straight ahead. Its own twist (pronation, 11.9°) is chosen so the upper arm hangs 13.9° out and 2.0° forward (target 12° out). The clavicle is unchanged.
- **Channels:** Sol's arm IK left 0.95-1.05 scales and sub-millimetre offsets on upperarm_r, lowerarm_r and hand_r. They are reset to exactly 1 and 0, as in the approved blend.
- **Spear:** the spear slides through the fist, so the grip moves from 0.985 m to 1.247 m above the butt, and the butt sits 14.4 mm above the ground, as in the approved blend. The spear stands 0.00° from vertical.
- **Silhouette:** the fist is 16.5 cm higher than in the approved pose and 2.8 cm further out, and the elbow bends 92° instead of 58°. See the [sprite comparison](neutral_cup/review/compare_sprites_approved_current_neutral_cup.png) (approved / candidate B / candidate A). This is the price of a straight wrist on a vertical spear.
- **Heading:** the 15° outward heading gives fewer arm-body triangle intersections than straight ahead: 312/337/124 against 325/368/255 (arm-body, arm-cuirass and right sleeve-cuirass). Sol's candidate has 337/336/162; the base meshes already interpenetrate there. At 30° outward the fist moves 10.7 cm out from the approved position.
- **Clearance:** the spear intersects no mesh except the hand: no body, cuirass, sleeve, shield or helmet contact.

### A.2 Fingers

Each finger blends from straight toward a fist, with all three joints driven by one
blend parameter, so their ratio stays the fist's. The blend stops at the largest
value that keeps every skin vertex within **1 mm of the shaft's real faces**. It
must also stay within 2 mm of Sol's 16.5 mm cylinder, so that Sol's gate passes;
that cylinder stands up to 1.3 mm proud of the octagon's flats (`cup_depth`). The
thumb blends the same way, against the shaft and the index/middle skin.

**Target fist: the approved model's fist.** Sol's candidate is the approved fist
with its four knuckles opened 30° (`build_aligned_candidate.py`, lines 26-29).
Undoing that reproduces the approved blend's knuckle quaternions exactly; the
middle and end joints and the thumb are identical in both. I chose the approved
fist, not Sol's opened one, because no blend toward Sol's fist passes the gate
(`trials/*cup_base*`). Its knuckles (43-48°) curl much less than its middle and
end joints (77°), so the fingertips reach the shaft first. The middle pads then
stay 3.3-4.4 mm off (finger-wrap limit 3 mm), and a plain blend covers only
170-182° of the shaft (limit 200°).

**One departure from pure proportions: the knuckle stops where the proximal
phalanx lands.** Even toward the approved fist, a plain blend fails coverage
(180-192°) and leaves the pinky nearly straight, at 7-31° per joint
(`trials/*cup_source_stop*`). The rig has no metacarpal bones, so the palm
cannot cup. The index and pinky knuckles therefore sit on the line of a
straight shaft laid along the knuckle row, and their proximal phalanges land on
it first. Such a finger now keeps its knuckle where it landed, and its middle
and end joints blend on, in the fist's ratio, to the same 1 mm limit
(`--cup-base-contact curl_on`). This applies to the index and pinky; the middle
and ring are pure blends.

| Digit | knuckle | middle | end | blend (knuckle / middle and end) |
|---|---|---|---|---|
| index | 45.4 | 66.6 | 66.6 | 0.62 / 0.86 |
| middle | 65.4 | 67.6 | 67.7 | 0.88 |
| ring | 64.7 | 67.4 | 67.4 | 0.87 |
| pinky | 26.9 | 76.2 | 76.2 | 0.34 / 0.99 |
| thumb (01/02/03) | 6.9 | 14.6 | 50.5 | 0.59 |
| approved fist (blend 1) | 73.4-78.1 | 77.1 | 77.1 | thumb 11.7 / 24.7 / 85.4 |

Flexion in degrees from straight; thumb_01 from its rest flexion.

### A.3 Shaft position, palm contact and overlap

- **Position:** the shaft lies parallel to the knuckle row, 14 mm toward the wrist.
- **Depth:** starting at the open hand's palm contact (32.0 mm from the knuckle centre), the shaft moves into the cupped hand until some skin can no longer stay within 1 mm. That happens at 25.0 mm, on the pinky's base (`--depth-rule overlap_limit`).
- **Palm:** this leaves the palm **2.10 mm off the shaft**. The gate's palm-contact limit is 3 mm, so it passes, but the palm does not touch.
- **Why the palm cannot touch:** at 0.35 mm and 0.76 mm palm gaps the pinky's base sits 2.44 and 2.22 mm inside the shaft, which fails both gates (`trials/*back14_depth23.*`).
- **Deepest overlap:** 0.996 mm into the real faces; Sol's cylinder reads 1.98 mm against his 2.00 mm limit.
- **What the top view shows:** the index's middle phalanx stands 7.9 mm off the shaft. That is the cupped fist's shape: the fingertips reach the shaft before the middle phalanges do.

### A.4 Fresh-process validation

[`validate_saved.py`](validate_saved.py) wrote [`neutral_cup/validation.json`](neutral_cup/validation.json): **PASS**.

| Check | Result |
|---|---|
| Sol's gate | pass; knuckle row 0.00°; sampled finger overlap 1.98 mm each, thumb 0; palm clear; forearm 62.4 mm clear |
| enclosure gate | pass |
| palm gap | 2.10 mm |
| pad gaps (proximal / middle / distal) | index −0.39 / 7.93 / −0.34, middle 0.25 / 7.03 / −0.79, ring 2.71 / 7.88 / −0.68, pinky −0.96 / 9.15 / −1.00 mm |
| coverage | 240° palm + fingers (largest open window 90°) |
| thumb | rests 1.0 mm into the index/middle skin, counter-sweep 90.3°, 12.0 mm from the shaft |
| crossing | wrist region 50.9 mm clear; 0 crossing edges; 0 digit triangles through the palm |
| wrist | flexion 0.0°, radial deviation 8.0°, twist 0.0° (limits ±8°) |
| spear | 0.00° from vertical; butt 14.4 mm above the ground; intersects only the hand (81 triangle pairs) |
| socket | `right_palm_power_grip` at (−0.032042, 0.091853, −0.001899) m in hand_r; body/prop frames agree within 0.07 µm |
| changed bones | upperarm_r, lowerarm_r, hand_r and 15 digit bones; arm location/scale channels exactly 0/1; mesh and weights byte-identical |
| strain vs rest mesh | fingers max 115.7%, p99 73.2%, median 2.8%; palm max 40.9%, p99 33.3%, median 2.1%. That is below Sol's fist (126.5/74.3/3.5% and 46.3/42.8/4.8%) on every statistic. |

### A.5 Trials (`neutral_cup/trials/`, all with the final solver)

Heading 15° out, radial 8°, depth by the overlap-limit rule, unless noted.

| Trial file | Result |
|---|---|
| `*cup_base_stop` (Sol's fist, plain blend), 10-18 mm | fails finger wrap and coverage (170-182°) at every position |
| `*cup_base_curl_on` (Sol's fist, knuckle stop) | fails finger wrap (middle 3.3-4.4 mm) at every position |
| `*cup_source_stop` (approved fist, plain blend) | fails coverage (180-192°), and the pinky stays at 7-31°; at 18 mm it fails finger wrap and Sol's gate |
| `*cup_source_curl_on_back11-13`, `_back14-16` | 11-12 mm: palm 3.4-4.0 mm (fails). **13 mm: pass, palm 2.75 mm. 14 mm: pass, palm 2.10 mm (chosen).** 15-16 mm: ring pad 3.6-3.9 mm (fails). |
| headings 30°, 22.5° and 7.5° out, and straight ahead, at 13 and 14 mm | pass at 13 mm for 30°/22.5°/7.5° (palm 2.01/2.39/2.74 mm); straight ahead fails finger wrap at both |
| `*back14_depth23.2`, `*depth23.6` (fixed depth) | the palm at 0.35/0.76 mm puts the pinky's base 2.44/2.22 mm into the shaft; fails both gates |

Rejected on the way (earlier scans, not kept):
- **Closing onto the closed hand's palm (candidate B's depth rule).** With cupped fingers it put the pinky's base 3.2-4.3 mm into the shaft at 8-12 mm, and failed finger wrap further back.
- **Allowing the finger-base crease to stay as deep as when the finger is straight.** It let the index and pinky creases press 3.2-4.2 mm in, which breaks the 1 mm limit.

`cup_grid` and `cup_probe` are the diagnostics that found why. The open hand
touches the shaft at the pinky's base, on a palm vertex weighted 0.47 to hand_r,
0.41 to pinky_01 and 0.12 to ring_01. Curling the ring and pinky moves the
palm's closest skin 4-7 mm away from the shaft, and the shaft can only follow it
by running into the pinky's base.

### A.6 Open points

- **Palm gap: 2.1 mm.** The only way to close it is to let the pinky's base press about 2.4 mm into the shaft. That breaks the 1 mm rule and both gates' 2 mm limits.
- **Index and pinky knuckles:** they are held where their proximal phalanx landed (45° and 27°), below the fist's ratio.
- **Silhouette:** elbow bent 92°, fist 16.5 cm higher than approved.
- **Finger-to-finger intersections (information only):** ring-pinky 75, thumb-index 13, thumb-middle 26 triangle pairs. The thumb rests up to 1 mm into the index and middle. Candidate B had 77/11/0; the approved fist has 4 ring-pinky.
- **Static pose only:** no action transfer or motion review.

### A.7 Re-running on another base

The finger and arm rotations are re-solved, not copied, so the same command runs
on another base (names as in section B.5). Its rest pose must reproduce the bind
mesh; section U shows the three options a posed rest needs. Scan the shaft
position first:

```powershell
$cup = '--arm', 'neutral', '--forearm-azimuth-deg', '-15', '--wrist-radial-deg', '8', '--abduction-deg', '12',
       '--fingers', 'cup', '--cup-target', 'source', '--cup-base-contact', 'curl_on', '--butt-above-ground-mm', '14.4'
& $b @f <base.blend> --python "$d/solve_grip.py" -- scan @cup --scan-back-mm 11 12 13 14 15 16 --out-dir <folder>/trials
& $b @f <base.blend> --python "$d/solve_grip.py" -- build @cup --back-mm <chosen> --out-dir <folder>
```

`--cup-target source` undoes Sol's 30° knuckle opening on the base's pose, so on a
base without that opening use `--cup-target base`.

### A.8 Review images (`neutral_cup/review/`)

- **[Collage](neutral_cup/review/compare_closeups_sol_current_neutral_cup.png):** Sol / candidate B / candidate A × front, finger side, wrist side.
- **Top view:** [0.38 m](neutral_cup/review/neutral_cup_top.png) and [tight](neutral_cup/review/closeups_tight/neutral_cup_top_tight.png). It leans 12° and is clipped just above the fist.
- **Game size:** [8 facings, 3× nearest-neighbour](neutral_cup/review/neutral_cup_sprites_8_facings_3x.png). Every 3×3 block is one native pixel (checked: zero spread within blocks). The native frames are rendered with a 0.35 px pixel filter instead of Blender's 1.5 px default, which blurred candidate B's sheet. See also the [approved / B / A comparison](neutral_cup/review/compare_sprites_approved_current_neutral_cup.png) and the [native sheet](neutral_cup/review/sprites/neutral_cup_sprites_8_facings_native.png).
- **Tight close-ups (0.24 m):** [front](neutral_cup/review/closeups_tight/neutral_cup_front_tight.png), [wrist side](neutral_cup/review/closeups_tight/neutral_cup_wrist_side_tight.png), [finger side, clipped](neutral_cup/review/closeups_tight/neutral_cup_finger_side_clipped_tight.png), [palm side](neutral_cup/review/closeups_tight/neutral_cup_palm_side_tight.png) and [palm side, spear hidden](neutral_cup/review/closeups_tight/neutral_cup_palm_side_spear_hidden_tight.png).
- **Occlusion:** in the unclipped finger-side and palm-side views, the left forearm or the right sleeve hides most of the fist. That is not a render fault.

## B. First power grip (`Byzantine_Spear_PowerGrip_CANDIDATE.blend`)

The right hand closes around the 33 mm shaft: palm against the shaft, all four
fingers wrapped, and the thumb closed over the index finger. Sol's candidate had
aligned the knuckle row (2.80°) but left the shaft in front of the fingertips.
The author's review of it: "the spear is no longer against the palm, it's
outside the hand". Sol's overlap gate passed it, because it penalises only
penetration. [Before/after close-ups](review/compare_closeups_sol_left_power_grip_right.png):
Sol's candidate on the left, this one on the right. The author's second review
of this candidate led to candidate A.

### B.1 The enclosure gate

[`art/tools/grip_enclosure.py`](../../../tools/grip_enclosure.py) `check_enclosure()`
adds the positive conditions of a power grip. A grip must pass it **and**
`grip_quality.check_grip`. Everything is measured on the evaluated, skinned
world mesh against the spear's evaluated world mesh. Its real octagonal faces
are used: at the grip the flats sit 14.96 mm from the axis and the corners
about 16.8 mm. Signed distances are negative inside the shaft.

| Criterion | Limit | Measured how |
|---|---|---|
| palm contact | −2 mm ≤ gap ≤ 3 mm | palmar half of the hand-dominant skin, within ±70 mm of the grip |
| finger wrap | proximal or middle phalanx pad ≤ 3 mm, each of index/middle/ring/pinky | pad side from the joint's flexion axis |
| wrap coverage | ≥ 200° | shaft-surface samples every 2° × 2.5 mm with palm or finger skin within 3 mm; skin deeper than 2 mm inside the shaft does not count |
| thumb | thumb 02/03 within 3 mm of the shaft or of the index/middle middle and distal phalanges, but no more than 2 mm into that finger; **and** it wraps the other way round the shaft from the fingers by ≥ 45° | signed sweep of the joint chain around the shaft axis |
| knuckle row | ≤ 10° from the shaft axis | world index_01 → pinky_01 heads |
| overlap | ≤ 2 mm per digit and for the palm | deepest vertex inside the real shaft faces |
| no crossing | 0 palm/forearm edges deeper than 2 mm inside the shaft, 0 wrist-region edges inside it, wrist region (forearm + palm within 35 mm of the wrist joint) outside it, 0 middle/distal phalanx triangles through palm triangles | edge sampling and triangle intersection |

Three changes to the brief's starting limits:

- **Thumb sweep: 45°.** I started at 30°, but the palm-socket pilot's non-wrapping thumb scores 28°. Wrapped thumbs in every passing trial score 90-106°. 45° sits between the two.
- **Coverage: skin more than 2 mm inside the shaft no longer counts.** That still leaves the wrist placement at 238°, because the wrist wraps the shaft that crosses it. Coverage must therefore be read together with the overlap and crossing criteria.
- **The thumb may not sink more than 2 mm into the finger it closes over.** A rejected solver trial passed the gate with the thumb 7 mm inside the middle finger, so the criterion was added.

The report also lists triangle intersections between neighbouring digits. This is information only, not a gate criterion.

#### Proof it rejects the old placements

From [`gate_controls.py`](gate_controls.py), reopened read-only at frame 16. See [`controls/`](controls/).

| Scene | Sol's gate | Enclosure gate | Failed criteria (numbers) |
|---|---|---|---|
| Sol's aligned knuckles (shaft outside the hand) | **pass** | **fail** | palm gap 47.4 mm; proximal pads 32-39 mm, middle 9.9-14.0 mm; coverage 68°; thumb counter-sweep 17° |
| Original wrist placement (`shared_spearman.blend`) | fail | **fail** | palm 10.6 mm inside the shaft; pads 12-56 mm; thumb 11° and 6.5 mm inside the middle finger; knuckle row 33.56°; thumb 14.4 mm and pinky 5.9 mm inside the shaft; 25 palm/forearm edges cross it |
| Palm-socket pilot | fail | **fail** | palm gap 5.85 mm; pinky pads 10.0/8.7 mm; thumb 28°; knuckle row 33.56°; middle 13.3 mm inside the shaft |

### B.2 Close-until-contact solver

[`solve_grip.py`](solve_grip.py) `build` opens a base and saves a new candidate;
it never overwrites the base. For candidate B it changes **only pose-bone
rotation channels** of hand_r and the digits; no mesh, skin weight, location or
scale is edited. `validate_saved.py` proves this against a SHA-256 of the mesh
and weights and a full 65-bone pose snapshot.

1. **Flexion axes from rest geometry** (`grip_enclosure.flexion_axes`), valid for a straight T-pose rest and for a curled standing rest.
   - **Fingers:** the index-to-pinky knuckle row made perpendicular to each bone. On this base they land 0.30° from the rig's local X.
   - **Thumb:** its axis is the distal phalanx's width across the nail (the largest principal axis of its rest vertices). It lands 12.7° from local X; my first heuristic was 28° off. The sign comes from the rest curl when the rest thumb is visibly bent, otherwise from the direction toward the palm.
   - **Sign check on index_01:** +20° moves the tip 28.8 mm and the skin centroid 23.1 mm toward the palm.
2. **Upright wrist.** Sol's knuckle row was 3.9° from vertical, so a shaft laid parallel to it leaned 4.3° in the world and showed in the side sprites. hand_r turns 3.89° about the wrist joint (rotation channel only; the joint moves 0.0 mm), so the knuckle row, and with it the shaft, is vertical. The shoulder and elbow are Sol's.
3. **Open pose.** Each finger joint and thumb_02/03 is straightened in line with its parent (`rest_curl_deg`); the finger knuckles here rest 3.5-5.4° back of straight. thumb_01, which has no straight reference, starts at its rest-pose flexion. Any non-flexion part of the base pose is kept.
4. **Shaft placement.** The shaft axis is laid parallel to the knuckle row, 20 mm toward the wrist from the knuckle line, and its palmar depth is bisected until the palm skin is 0.25 mm away.
5. **Closure.**
   - Each joint walks its closing path in 5° steps to the first step that touches (skin within 0.25 mm), then bisects inside that step. Fingers go proximal, middle, then distal.
   - The flexing phalanx's own joint-crease skin (its first 35%) is not a contact surface, but it may press at most 0.5 mm into the shaft.
   - The thumb closes the same way on the shaft, on the index/middle middle and distal phalanges, or (for 02/03) on the palm.
   - thumb_01 may first open up to 40° if its open pose already touches. A thumb joint that meets nothing settles at its closest approach.
6. **Depth iteration.** Closing the fingers pulls the palm-crease skin away, so the depth is re-bisected on the closed hand and steps 3-5 repeat. Round 1 ran at a depth of 34.0 mm and left an 8.8 mm palm gap. Round 2 converged at a depth of 24.2 mm with a 0.28 mm gap.

#### Solved joint angles

Flexion in degrees from straight; thumb_01 from its rest flexion.

| Digit | proximal | middle | distal | Sol's candidate |
|---|---|---|---|---|
| index | 60.1 | 75.7 | 37.6 | 43.4 / 77.1 / 77.1 |
| middle | 82.9 | 69.8 | 47.0 | 44.5 / 77.1 / 77.1 |
| ring | 91.5 | 60.2 | 57.2 | 44.1 / 77.1 / 77.1 |
| pinky | 47.8 | 86.2 | 25.9 | 48.1 / 77.1 / 77.1 |
| thumb (01/02/03) | 1.2 | 0.0 | 47.8 | 11.7 / 24.7 / 85.4 |

Every joint stopped on a skin contact; none hit its limit and none was held by
the crease cap. thumb_02 met contact at 0.0°, because closing thumb_01 had
already laid the thumb on the index finger.

### B.3 Named socket

Manifest: [`attachment_frames_power_grip.json`](attachment_frames_power_grip.json).
- **Body socket:** `right_palm_power_grip` (role `right_hand`, bone hand_r) is the shaft axis inside the wrapped fist, at translation (−0.030967, 0.086926, −0.002171) m in the bone frame.
- **Prop socket:** `spear_main_grip`, the shaft centreline 0.985 m above the butt, the same as Sol's.
- **Attachment:** the spear is attached with `attachment_sockets.align_by_names`.
- **Validity:** the manifest also records the solved hand_r and digit quaternions and the flexion axes. The socket is valid only with that finger pose.
- **Scene marker:** `SOCKET.RightPalm.PowerGrip` replaces Sol's `SOCKET.RightPalm.ShaftGrip`; the wrist landmark stays.

Candidate A has its own manifest in `neutral_cup/`, with the same socket names.

### B.4 Fresh-process validation

[`validate_saved.py`](validate_saved.py) writes [`validation.json`](validation.json): **PASS**.

| Check | Result |
|---|---|
| Sol's gate | pass; knuckle row 0.00°; sampled overlap index 1.14, middle 0.67, ring 0.51, pinky 1.75, thumb 0 mm; palm 1.06 mm inside his 16.5 mm cylinder (the real flats are 0.28 mm clear); forearm clear by 61.7 mm |
| Enclosure gate | pass |
| palm gap | 0.28 mm |
| pad gaps (proximal / middle) | index 0.31 / 0.77, middle 0.25 / 0.42, ring 0.25 / 0.68, pinky −0.50 / 1.37 mm |
| deepest overlap | pinky 0.50 mm; all others 0 |
| coverage | 300° palm + fingers (largest open window 60°); per finger index 166°, middle 188°, ring 190°, pinky 154° |
| finger sweep around the shaft | index 166°, middle 202°, ring 208°, pinky 151° |
| thumb | 0.25 mm from the index/middle, counter-sweep 92.4°, 11.0 mm from the shaft (it closes over the index, not on the shaft) |
| crossing | wrist region 47.3 mm clear; 0 crossing edges; 0 digit triangles through the palm |
| socket | body/prop frames agree within 0.04 µm, 0.0°; markers within 0.08 µm |
| changed bones | hand_r + 15 digit bones, rotation channels only; mesh and weights byte-identical |
| spear | intersects only the arm mesh (70 contact triangle pairs); no body, tunic, shield or helmet contact |

#### Hand mesh strain

The table uses mesh-space edge-length change and the same edge selection as Sol's `hand_grip.py`.

| | fingers max / p99 / median | palm max / p99 / median |
|---|---|---|
| **this grip vs rest mesh** | 125.6% / 62.1% / 3.1% | 58.5% / 50.9% / 5.9% |
| Sol's fist vs rest mesh | 126.5% / 74.3% / 3.5% | 46.3% / 42.8% / 4.8% |
| approved fist vs rest mesh | 128.7% / 78.6% / 3.3% | 61.2% / 47.4% / 3.8% |
| Sol's metric (world, vs Sol's fist) | **140%** | **28%** |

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

### B.5 Re-running on another base

On another base, give the solver the objects' names and an output folder. It
writes the blend, manifest and reports there. Then run the validator and the
renderer on the new blend; both read the names from its `solve_report.json`.

```powershell
& $b @f <base.blend> --python "$d/solve_grip.py" -- build --out-dir <folder> `
    --rig Shared_Humanoid_CC0_Rig --arms Male_Peasant_Arms --spear Byzantine_Right_Hand_Spear --side r --frame 16
& $b @f <folder>/Byzantine_Spear_PowerGrip_CANDIDATE.blend --python "$d/validate_saved.py"
& $b @f <folder>/Byzantine_Spear_PowerGrip_CANDIDATE.blend --python "$d/render_review.py" -- power_grip --review-dir <folder>/review
```

The solver handles the following on another base:
- **Actions:** an active action on the rig is detached at the standing frame, keeping that pose.
- **Spear parenting:** an unparented spear is bone-parented to the hand. A stale spear parent inverse, which would make a rigid socket unrepresentable, is reset with the spear's world transform kept.
- **Shaft position:** `--back-mm` moves the shaft along the palm, and `scan` finds a value if 20 mm does not suit.

**Curled-rest test.** I tested this on a scratch copy of Sol's candidate with its standing pose applied as the rest pose, as the scale-fix base will have. All 13 skinned meshes were baked first. The results:
- **Rest geometry:** the rest knuckle bends read 41-54° at the knuckles and 76-78° at the middle and end joints; the axes and "straight" open pose still worked.
- **Finger angles:** within about 3° of the table above for index and middle. The ring (96/49/74) and pinky end joint (5°) differ more, because linear-blend skinning bends skin differently from a curled rest.
- **Enclosure gate:** passes, with palm gap 0.13 mm and coverage 302°.
- **Sol's gate:** fails by 0.05 mm, on one vertex of the pinky's knuckle crease. It sits 0.98 mm inside the real faces, and Sol's 16.5 mm cylinder reads that as 2.05 mm against his 2.00 mm limit.
- **Thumb end joint:** settles at 90° by closest approach, a firm hook without touching anything.

I tried holding the closed hand's knuckle creases to 0.5 mm as well. That fixed the Sol's-gate miss, but it had two costs. On Sol's base it backed the shaft off to a 1.5 mm palm gap and cut coverage from 300° to 262°. On the test base it left the middle and ring end joints fully bent with no contact. I rejected it. The real base should be re-solved and judged on its own numbers.

### B.6 Spear length and rig scale (flag, not fixed)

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
decision and is left as is. On the curled-rest test base, where the pose scales
became part of the rest, the spear came out at 2.574 m. Candidate A resets the
arm pose scales to 1, so only the 0.9 Z scale remains: its spear is 2.574 m.

### B.7 Trials and what failed

Scans ran at 12-28 mm toward the wrist; the full trial data is in the `scan_report*.json` files.

- **12 mm:** the index and pinky pads sink 2.2 and 3.7 mm into the shaft. Fails.
- **16-18 mm:** passes the enclosure gate, but the pinky sits 1.4-1.9 mm inside the real faces, which is more than 2 mm inside Sol's idealised cylinder. Fails his gate.
- **20 mm:** chosen. Both gates pass, every joint makes a clean contact, and it has the best coverage (300°).
- **22-28 mm:** both gates pass, but coverage drops to 270-296°, up to three joints stop at the 0.5 mm crease cap, and from 24 mm the ring end joint (from 26 mm also the middle) reaches its limit without touching.
- **Leaning variant (`scan --leaning`):** same result at 20 mm, but the spear tilts 4.33°. This was the first build.
- **Neighbour obstacles (`--neighbours`):** each finger also stops on the finger closed before it. The pinky then touches the ring while still open, so its knuckle cannot flex and its wrap collapses to a sweep of 72-92°. Rejected.
- **Pinky spread 4/8/12° (`spread_scan`):** ring-pinky triangle intersections go 77 → 91 → 92 → 64 and pinky overlap grows to 1.3 mm. Rejected.
- **Closed-hand crease hold:** the rule tried in section B.5. Rejected.
- **Solver bugs found on the way:**
  - A rigid armature-space spear placement cannot be represented under the hand bone's pose scale; the spear is now placed in the hand frame, as the socket API does.
  - Writing hand_r through its pose matrix changed its location and scale channels; the turn is now rotation-only.
  - Palm contact made with open fingers was lost when they closed; this is fixed by the depth iteration.
  - A thumb that met nothing curled through the palm (39-52 triangles); the palm is now an obstacle.
  - A plain bisection over the whole range could land past a first touch; closure now walks to the first touch.

### B.8 Open problems

- **Ring-pinky interpenetration.** 77 intersecting triangle pairs on facing finger sides, where the ring knuckle flexes 92° and the pinky's 48°. 18 pinky vertices lie up to 3.1 mm inside the ring, and 18 ring vertices up to 1.5 mm inside the pinky. It is hidden in every close-up. Sol's fist has 32 pairs and the approved fist 4.
- **Thumb-index contact.** 11 intersecting triangle pairs. One index vertex lies 0.55 mm inside the thumb; the thumb does not enter the index finger.
- **Ring knuckle at 92°.** This is at the high end of a real ring finger's range. It follows from the knuckle arc: the middle and ring knuckles are 33.7-34.0 mm from the shaft axis, against 29.0 mm for index and pinky.
- **Thumb position.** The thumb rests on the index finger 11 mm off the shaft, which the brief allows. thumb_02 stays at 0°.
- **Static pose only.** No action transfer, keyed or half-frame checks, or motion review has been done. The author must approve this static grip first.

### B.9 Review images (all in `review/`)

- **Best close-ups** (640 px, orthographic 0.24 m), in `closeups_tight/`:
  - [front](review/closeups_tight/power_grip_front_tight.png)
  - [finger side](review/closeups_tight/power_grip_finger_side_tight.png)
  - [wrist side](review/closeups_tight/power_grip_wrist_side_tight.png)
  - [top](review/closeups_tight/power_grip_top_tight.png): leans 12° and is clipped just above the fist, so the shaft section shows.
  - [palm side](review/closeups_tight/power_grip_palm_side_tight.png)
  - [palm side, spear hidden](review/closeups_tight/power_grip_palm_side_spear_hidden_tight.png)
- **Sol's framing** (0.38 m), for comparison with his candidate:
  - [front](review/power_grip_front.png)
  - [finger side](review/power_grip_finger_side.png)
  - [wrist side](review/power_grip_wrist_side.png)
  - [top](review/power_grip_top.png)
  - [palm side](review/power_grip_palm_side.png)
  - [before/after, Sol's candidate left](review/compare_closeups_sol_left_power_grip_right.png)
- **Game size** (0.01775 m/px, figure 87 px tall, 30° orthographic from −Y in 45° steps):
  - [8 facings enlarged 3× nearest-neighbour](review/power_grip_sprites_8_facings_3x.png), rendered with Blender's default 1.5 px pixel filter, hence soft; [candidate A's folder](neutral_cup/review/current_power_grip_sprites_8_facings_3x.png) has it re-rendered at 0.35 px
  - [native](review/sprites/power_grip_sprites_8_facings_native.png)
  - [Sol's candidate above, this one below](review/compare_sprites_sol_top_power_grip_bottom.png)
- **Not artefacts:**
  - The thin dark line in the palm-side views is the edge of `Byzantine_Mail_Front_Slit_Liner`, seen edge-on.
  - The grey block is the belt buckle.
  - Views that hide the shield hide every object with Shield in its name.

## Reproduce (Blender 4.4, from the repo root)

```powershell
$b = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$f = '--background', '-t', '2', '--factory-startup', '--python-exit-code', '1'
$d = 'art/shared_humanoid/candidates/grip_wrap_solver'
$sol = 'art/shared_humanoid/candidates/grip_pose_search/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend'
$approved = 'art/hoplite/shared_spearman/shared_spearman.blend'
# Candidate A
$a = "$d/neutral_cup/Byzantine_Spear_PowerGrip_NeutralWrist_Cup_CANDIDATE.blend"
$cup = '--arm', 'neutral', '--forearm-azimuth-deg', '-15', '--wrist-radial-deg', '8', '--abduction-deg', '12',
       '--fingers', 'cup', '--cup-target', 'source', '--cup-base-contact', 'curl_on', '--butt-above-ground-mm', '14.4'
& $b @f $sol --python "$d/solve_grip.py" -- build @cup --back-mm 14 --out-dir "$d/neutral_cup" `
    --out-name Byzantine_Spear_PowerGrip_NeutralWrist_Cup_CANDIDATE.blend
& $b @f $a --python "$d/validate_saved.py"
& $b @f $a --python "$d/render_review.py" -- neutral_cup --review-dir "$d/neutral_cup/review"
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/render_review.py" -- current_power_grip --sprites-only --review-dir "$d/neutral_cup/review"
& $b @f $approved --python "$d/render_review.py" -- approved --sprites-only --review-dir "$d/neutral_cup/review"
& $b @f $a --python "$d/render_review.py" -- neutral_cup --compare --review-dir "$d/neutral_cup/review"
# Candidate B and the gate controls
& $b @f $sol --python "$d/solve_grip.py" -- build          # also: scan [--leaning|--neighbours], spread_scan
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/validate_saved.py"
& $b @f $approved --python "$d/gate_controls.py" -- approved_wrist_placement
& $b @f art/shared_humanoid/candidates/attachment_socket_pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend --python "$d/gate_controls.py" -- palm_socket_pilot
& $b @f $sol --python "$d/gate_controls.py" -- sol_aligned_knuckles
& $b @f "$d/Byzantine_Spear_PowerGrip_CANDIDATE.blend" --python "$d/render_review.py" -- power_grip
& $b @f $sol --python "$d/render_review.py" -- sol_aligned_knuckles --sprites-only
```

Candidate A's build, validation and renders take about a minute; the trial scans
in A.5 take about four. No Blender window or game is opened. The candidate-B
sheets `compare_*_sol_*_power_grip_*.png` in `review/` came from an earlier
`--compare`, which now builds candidate A's three-column sheets instead.
