"""Build concise evidence notes only after complete native checks and visual review."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_shield_idle_r4'
m=json.loads((O/'manifest_b.json').read_text());v=json.loads((H/'VISUAL_REVIEW_B.json').read_text());assert not m['failures'] and v['state']=='COMPLETE_THREE_VIEW_SELF_REVIEW_AUTHOR_PENDING';assert m['candidate_sha256']==v['candidate_sha256']
max_skin=max(max(x['pure_hand_skin_error_m'].values()) for x in m['rows']);max_mount=max(max(x[k] for k in ['weapon_mount_error','shield_mount_error','hardware_mount_error','cloak_chest_mount_error']) for x in m['rows']);max_step=max(x['max_adjacent_world_bone_step_deg'] for x in m['rows']);flex=[x['elbow_geometric_flex_deg'] for x in m['rows']]
text=f'''# Weighty shield adjustment R4 B

PROPOSED complete shield idle, motion author review pending. The author approved full-model connected E fist/wrist/shield fitting: “That looks great! Move on to the next thing.” That fitting is frozen; this new motion has no author verdict. Both previous R2 adjustment motions remain rejected. Sword adjustment is a separate next review, then alert idle.8/9 sword/shield action approvals remain.

One supported hitch: small preload, fast lift18–28, brief hold, slower lowering44–78 and quiet return. Full3.2sec loop,96 unique native30fps frames, frame96 exact source endpoint. Native MP4s show two complete cycles,192frames/6.4sec.

- Source: `{m['source']}`, SHA `{m['source_sha256']}`.
- New candidate: `art/varangian/review/sword_weighted_shield_idle_r4/{m['candidate']}`, SHA `{m['candidate_sha256']}`.
- Native previews: [game angle](../../review/sword_weighted_shield_idle_r4/shield_game_b.mp4), [quarter](../../review/sword_weighted_shield_idle_r4/shield_quarter_b.mp4), [side](../../review/sword_weighted_shield_idle_r4/shield_side_b.mp4). Complete frame banks and receipts in the same review folder; [visual self-review](VISUAL_REVIEW_B.json), [review receipt](REVIEW_RECEIPT.json).

Human source: original Quaternius CC0 UAL1 Idle_Loop supplies actual quiet spine/neck/head rotation deltas, UAL2 Idle_Shield_Loop supplies inspected coordination context. Original local clips/licenses/sample hashes in SOURCE_REFERENCE.json. The installed library has no equipped heavy shield reseating gesture; this hitch is a limited authored adaptation, not a direct equipped mocap retarget or mass simulation.

Candidate A remains failed and frozen with all logs/checks/equipped phases/helpers.2–4 actual new shoulder-wrap/armor triangle pairs occurred at the rear neckline. A torso-only trial retained them; removing only the optional5degree downward head nod cleared six red phases. B removes that nod, retaining quiet original human head motion and small sideways glance. A_REPAIR_DIAGNOSIS.json and FAILED_A.json preserve the causal trial and failure evidence.

193 actual saved integer/half-frame poses were checked, not a proxy rig. Mesh topology/coordinates/UVs/weights/mask visibility/shape payload, original rest/modes/hierarchy, shader node/default/link fingerprints and packed image payloads match E. Original left/right wrists and digits/right arm channels are unchanged;1018 left and993 right actual pure hand vertices match source in hand coordinates within {max_skin:.9f}m. Original sword orientation, shield forearm mount, nine fitted hardware mounts and fitted chest cloak mounts remain within {max_mount:.9f} matrix units. Native calibrated leg bounds and planted feet/floor checks pass. Actual geometric elbow flex ranges {min(flex):.2f}–{max(flex):.2f}degrees; largest adjacent half-frame world bone rotation {max_step:.3f}degrees; loop seam {m['loop_seam_error']:.9f} matrix units. Wrist vertical excursion {m['wrist_z_excursion_m']*100:.2f}cm.

All nine hardware pieces versus hand/bracer/torso/head/two cloak surfaces remain clear; shield versus named body/cloth surfaces remains clear; no named sampled contact count increases over approved E rest. Existing source contacts remain explicitly disclosed: sword/grasp arm497pairs, historical pommel/backing armor24pairs, pure left hand/bracer18pairs and pure left hand/torso12pairs. These are not a claim of globally collision-free fitting. Triangle surface crossings are sampled; containment and continuous collision are untested. Original fitted cloak moves kinematically with the chest; no fresh Cloth solve, secondary cloth dynamics or mass-based shield response is claimed.

Self-reviewed all288 complete native game/quarter/side frames in24 chronological banks, plus12 equipped model/arm phase stills. All original equipped visibility retained. Numeric checks and self-review do not establish author approval. Clinical joint protection beyond the calibrated legs, all shader properties and in-game routing/timing are not certified. No source-scene rewrite, sprite export/install, runtime, game or desktop changes.
'''
(H/'README.md').write_text(text,encoding='utf-8')
