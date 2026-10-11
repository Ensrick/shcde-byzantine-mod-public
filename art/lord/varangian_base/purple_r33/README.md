# Lord purple cloth R33

The author approved R32's fitted elbows and requested purple pants and actual arm cloth, preserving their shape/motion. R32 approval is recorded separately in R32_APPROVAL.json. This palette candidate requires author 3D review; no sprites or game installation.

## Native material method

PLAN.json names exactly five nonempty cloth objects, 2,508 faces. The pants mesh has two users: visible trousers and a hidden collision copy. Give only the visible object's slot an OBJECT-linked private shader. Changing the DATA material would also change its collider's source. All four arm underlayers get the same isolated OBJECT override. No mesh copy, new overlay, Boolean, mask, UV, weight, joint or face-index change.

Copy the existing trousers material. Retain its packed original base texture, white vertex color, roughness/metal map and tangent-space normal map. Take original Base Color luminance L and use `.55 + .90*L/(L+.00810992455)` to multiply linear purple `(.09,.021,.14)`. The reference is the measured median of 3,336 original UV-corner texel samples, not an invented lighting value or area-weighted shader average. The monotonic soft bound preserves texture ordering without multiplying light texels by three. Arm-cloth material changes its Base Color only; existing roughness and Noise-to-Bump branch remain. Both private copies retain Alpha=1, no team flags and no drivers. Production `game_team_tint.apply(1)` must leave these fixed-purple slots intact.

Do not recolor by material name alone. The original arms are hidden; the source body evaluates only a rear torso remnant, and the old Varangian torso has no evaluated vertices. Gold scale sleeves and closed gloves must remain unchanged. The independent audit resolves the actual visible clothing before editing.

## Verification and reproduction

Use headless Blender 4.4 and the checked runner at `art/lord/varangian_base/donor_arms_r30/run_checked.ps1`. Exact source path/hash are in BRIEF.md. The frozen PLAN and recipes are preserved without Git line-ending rewriting.

1. Run capture_source.py on R32 to a fresh `purple_r33/baseline_v2` external output. Source state/motion and helper SHA must be frozen before build.
2. Run build.py on that exact source to `purple_r33/candidate`. It checks source state, builds two private shaders, verifies all protected native fields and saves once with Blender compression and no automatic backup versions. It never overwrites the approved source.
3. Run audit_saved.py on the resulting SHA-pinned candidate to `purple_r33/saved_audit`. Native negative coordinate/shader/skin/weapon probes must reject changes; all actual visible world positions/normals/topology and all rig/mace matrices must equal source at 241 half-frame phases of the complete carry walk. The source helper must retain its captured SHA.
4. Run render.py on the candidate to `purple_r33/review__quarter`, `review__right_quarter`, `review__left_side`. Existing production light/config/tint bytes are pinned. Full sixty-frame walks use fixed Cycles seed, 16 samples and denoising; stills use 64 samples. Timing is unchanged: native60fps sampled every2frames, video30fps for2seconds.
5. Run package_video.py with bundled Python/Pillow/NumPy. It produces H264 CRF18 MP4, reads every frame back and checks frame count/timing/dimensions/color deviation. Nine native-size contact sheets show all180 decoded frames. Inspect every sheet and high-resolution still, then record the actual verdict. Video is lossy; geometry and original native PNG manifests remain the numerical evidence.

These checks protect the approved current walk, not every Lord action, collision freedom, cape or game integration. The cape remains hidden exactly as it was during model fitting. A shader or video pass is not author acceptance. No report should claim universal recovery of historical flicker from these bounded checks.

## Space policy

Reuse the existing verified R32 native ZIP as the approved backup. Keep one compressed R33 native rather than another copied archive. New previews use MP4, not GIF. After successful full-frame decode and visual review, only this revision's generated walk PNGs may be pruned; retain their hashes, native recipe, videos, stills, sheets and review/cleanup receipts. Approved checkpoints, older failure natives and other chats' files stay intact.

The separate read-only audit found 21.96GiB in the Lord backup tree, including154 native Blender files (20.34GiB). Bulk deletion would require tracing their approval/failure references; it is not part of this palette correction.
