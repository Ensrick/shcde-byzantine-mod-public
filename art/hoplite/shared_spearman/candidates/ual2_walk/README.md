# UAL2 carry-walk studies (isolated art candidates)

These files are separate from the approved `../../shared_spearman.blend`.
None of the builders changes that file or any of its existing actions, meshes,
or attachments. The first two studies use the official CC0 Quaternius UAL2
Standard `Walk_Carry_Loop` (donor frames 0–48), retimed to 33 keys at 30 fps.
The third refines the mixed study's heel/toe contacts without changing its
timing. Frames 0–31 render as a 1.07-second loop. The donor GLB and its CC0
license are in `../../../../shared_humanoid/assets/` and documented in
`../../../../shared_humanoid/UAL2_SOURCE.md`.

## Result

| Candidate | Source and visible result | Mechanical result | Status |
| --- | --- | --- | --- |
| `Byzantine_Walk_Carry_UAL2_CANDIDATE.blend` | The UAL2 action drives every major region; 30% leg motion preserves an upright spear carry, but looks like a short shuffle. At 40–60% leg motion it walks farther while bobbing 10–17 cm; direct leg-channel transfer makes the man lean backward and swings the shield outward. | All 33 evaluated boot soles contact the review plane, spear clears it, no shield/band intersections, pose closes. | **Rejected visually** as the production walk; retained only as a reproducible study. |
| `Byzantine_Walk_Carry_MIXED_CANDIDATE.blend` | The approved UAL1 carry walk supplies every pelvis/leg key. Relative UAL2 spine, neck, head and shoulder motion adds modest upper-body rhythm; fitted arm compensation keeps the spear upright. The chest rotates up to 1.98° and head-height span is 4.69 cm. | Spear butt stays at least 9.8 mm above the review ground, max tilt 2.61°, zero shield/band intersections, exact closed pose. Every evaluated boot sole and XY contact position matches the approved walk within 1 µm across all 33 frames. | **Review candidate**, not integrated. The inherited UAL1 leg timing and ground issues remain. |
| `Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend` | The mixed action supplies the full body. A small ankle-target solve lifts penetrating landing heels; ball-joint dorsiflexion lifts trailing toes. The pelvis, upper body, spear, shield and hands retain their V1 motion. | Worst keyed sole is 1.0 mm **above** ground; the worst half-frame is 0.13 mm below. Maximum ankle XY change is less than 0.1 µm, knee bend direction stays unchanged, and the largest frame-to-frame thigh/calf rotations do not increase. Spear clearance, shield clearance and closed pose pass. | **Recommended review build** for user QA. The inherited horizontal heel-strike timing hitch still needs a separate pass. Not integrated. |

The approved walk's minimum boot sole is 10.3 mm below the review plane. V1
inherits that exact contact path. V2 classifies each lowest boot vertex by its
source skin weights: a landing heel weighted to foot/calf gets up to 8 mm of
ankle target lift via a closed-form thigh/calf solve; a trailing toe weighted
to `ball_l`/`ball_r` gets up to 8.36° of toe pitch. This keeps the sole above
ground at keyed frames without lifting the pelvis or introducing new foot XY
travel. V2 was also checked at all 32 half-frames. The knee-bend plane matches
V1 (minimum cosine 0.99999), and the maximum frame-to-frame thigh, calf, and
foot rotations are no greater than V1's.

The original foot velocity change at heel strike remains. An experimental
global retime reduced the numerical velocity jump but made the new support
foot advance 14 then 68 mm/frame instead of its steady ~40–44 mm/frame,
creating an apparent slide. That retime was rejected and is **not** in V2.
A future timing pass must preserve planted-foot motion under the game's travel
speed. The full UAL2 trial was grounded by pinning the lowest sole, which made
the upper body bounce excessively. All three blends remain clearly marked
experimental inside their scenes.

Compare the [mixed preview](review_mixed/mixed_ual1_ual2_walk_candidate.mp4)
and [full UAL2 preview](review/ual2_walk_candidate.mp4). Nine keyed PNGs in
each review directory allow pose checks without opening Blender.
For the recommended build, view the [V2 loop](review_v2/mixed_v2_walk_candidate.mp4),
its [96×120 sprite-scale loop](review_v2/mixed_v2_sprite_scale_96x120.mp4),
and the [frame 3](review_v2/contact_f03_side.png) and
[frame 19](review_v2/contact_f19_side.png) side views. The sprite-scale stills
are also in `review_v2/`.

## Longer playback and spear-grip audit

The [six-cycle V2 preview](review_v2/mixed_v2_walk_six_loops_30fps.mp4) repeats
the 32 displayed frames six times at 30 fps, for 6.4 seconds of uninterrupted
review. It is the same V2 motion, not a slowed or altered animation. Three
frame-0 close-ups show the [front](review_v2/grip_audit_f00_front.png),
[wrist-facing side](review_v2/grip_audit_f00_wrist_side.png), and
[finger-facing side](review_v2/grip_audit_f00_finger_side.png). The shield is
hidden in the finger-facing diagnostic image only so it cannot obscure the
right hand; the saved blend still has its shield.

The user's observation about the spear passing through the wrist identifies a
real grip failure. The shaft enters the hand at its wrist-side base instead of
being enclosed by the curled fingers. The placement code in
`../../build_shared_spearman.py` starts from the `hand_r` bone head (the wrist)
and adds a fixed offset; it never fits a shaft to a palm grasp point. The mesh
audit reports 92 crossing face pairs in each keyed frame of the approved walk
and 91–92 in V2. Its labels (thumb, palm, fingers, forearm) use the highest
skin weight on each intersecting triangle, **not anatomical position or
penetration depth**. Consequently, its "zero forearm-dominant" count cannot
rule out wrist-region penetration. The new walk inherited this defect.

We tested attachment-only offsets in an isolated headless scene. Moving the
shaft 4 cm toward the curled fingers worsened the face-pair count from 92 to
234. Combined small X/Y offsets reduced that count, but side views showed the
shaft resting outside the finger curl or at the thumb tip. Those trials were
rejected; no V3 grip file or approved model was saved. A separate wrist-target
trial also failed visual review. The next pass must first author a fixed hand
grip around the actual shaft and a named palm-space grip socket, checking an
explicit forbidden wrist volume and thumb/finger contact from both sides.
Only after the static grip passes should it be reused through idle and walk.

Reproduce the two diagnostic views and the longer loop with these headless
Blender 4.4 commands, using the saved V2 blend as input:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/render_grip_audit.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/audit_spear_grip.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/render_loop_preview.py
```

## Rebuild and validate (headless Blender 4.4)

From the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/shared_spearman/candidates/ual2_walk/build_candidate.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/shared_spearman/candidates/ual2_walk/build_mixed_candidate.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python art/hoplite/shared_spearman/candidates/ual2_walk/build_mixed_v2.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_UAL2_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/validate_candidate.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/validate_candidate.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup art/hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend --python art/hoplite/shared_spearman/candidates/ual2_walk/validate_candidate.py
```

`mechanical_report.json`, `mechanical_report_mixed.json`, and
`mechanical_report_mixed_v2.json` hold per-frame
evaluated boot, spear, shield, head, pelvis, and chest measurements. The mixed
builder also writes `mechanical_report_approved_walk.json` and asserts that
its foot contacts are unchanged. `v2_comparison.json` records per-frame heel
and toe corrections, half-frame ground clearance, ankle XY, knee continuity,
and the remaining velocity jump. The validation script reopens each saved
candidate and recomputes all 33 frames. These checks cover intersections and
pose closure; the motion still requires user judgment at real sprite size
before any game atlas is built.
