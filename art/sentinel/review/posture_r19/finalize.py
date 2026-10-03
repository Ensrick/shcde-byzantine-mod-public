"""Record this verified correction and its precise pending author-review scope."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
SENTINEL=HERE.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
audit=read(HERE/'audit.json');saved=read(HERE/'saved_scene_audit.json');media=read(HERE/'media_audit.json')
assert audit['contacts_pass'] and audit['posture_profile_pass']
assert audit['frames_sha256']==sha(HERE/'frames.json')
candidate=HERE/'Sentinel_Level_Shoot_Posture_R19.blend'
assert saved['candidate_sha256']==sha(candidate)
assert all(r['duration_ms']==3220 and r['mp4']['ffmpeg_reader_frames']==129 for r in media.values())
contract=read(HERE/'contract.json');contract['status']='verified_level_shooting_candidate_pending_author_visual_review'
contract['candidate_sha256']=sha(candidate);contract['motion_sha256']=sha(HERE/'frames.json')
write(HERE/'contract.json',contract)
tracker=read(SENTINEL/'CURRENT_REVIEW.json')
tracker.update({'current_candidate':'review/posture_r19/Sentinel_Level_Shoot_Posture_R19.blend',
    'current_candidate_note':'R19 complete level-shot posture correction with original geometry, R18 strap and R17 oval quiver retained; local dressing/prop adapter required. All seven shield-pattern approvals retained.',
    'request':contract['request'],'changed_actions':['Sentinel_Level_Shoot_Posture_R19'],
    'active_review':'review/posture_r19','status':contract['status'],
    'preview':'review/posture_r19/out/before_after.png','before_after':'review/posture_r19/out/before_after.png',
    'side_preview':'review/posture_r19/out/after_side_draw_04.png','whole_figure':'review/posture_r19/out/close_draw_08.png',
    'arm_diagnostic':'review/posture_r19/out/unobstructed_draw_04.png',
    'animation_preview':'review/posture_r19/sentinel_posture_shoot_close_r19.gif',
    'animation_game_preview':'review/posture_r19/sentinel_posture_shoot_game_r19.gif',
    'preserved':'Fresh reopen confirms unchanged mesh geometry, materials, UVs, weights, mounts, rest skeleton and every prior action. Original finger-local channels retained. R18 strap/R17 quiver and all seven shield-pattern approvals retained.',
    'remaining_fit':'R19 sampled level-shot arms versus torso, cuirass, shoulder covers, head and helmet/drape clear outside explicitly measured sewn clothing junctions. Full prop/self-contact and other actions are outside this scoped correction; no continuous-collision or whole-unit certificate.',
    'timing':'Existing Archer carrier cadence: 129 update frames at 40 fps, 3.225 seconds; GIF rounded to 3.220 seconds. Additional smooth-transition probes are not native held-key interpolation.'})
feedback={'date':'2026-10-02','candidate':'review/strap_r18/Sentinel_Smooth_Strap_R18.blend',
    'candidate_sha256':contract['baseline_sha256'],'author_words':contract['request'],
    'scope':'Favorable shoulder-strap response; current shooting posture and arm/body clipping explicitly rejected',
    'status':'R18 strap retained; R18 motion rejected and superseded by R19 pending visual review'}
tracker['last_author_verdict']=feedback;tracker['shoulder_strap_author_feedback']=feedback
for r in tracker['motion_reviews']:
    if r['review'] in ('review/shot_r16','review/quiver_r17','review/strap_r18'):
        r['status']='superseded_rejected_motion';r['replacement']='review/posture_r19'
tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r['review']!='review/posture_r19']
tracker['motion_reviews'].append({'action':'Sentinel_Level_Shoot_Posture_R19','review':'review/posture_r19',
    'status':'sampled_geometry_and_posture_checks_pass_author_visual_review_pending','unique_phases':17,'transition_probes':51,
    'scope':'Full shoulder-to-hand level-shot correction with stable upright core; separate wrist bend/twist and actual forearm roll',
    'sampled_unwanted_surface_pairs':0,'sampled_contained_points':0,'saved_native_world_matrix_max_error':saved['native_action_world_matrix_max_error'],
    'up_down':'Other aiming heights/actions need their own current-look audit'})
tracker['posture_correction']={'review':'review/posture_r19','candidate_sha256':sha(candidate),'motion_sha256':sha(HERE/'frames.json'),
    'native_action':'Sentinel_Level_Shoot_Posture_R19','samples':68,'contacts_pass':True,'posture_profile_pass':True,
    'original_fingers_preserved':True,'source_and_helper_provenance':'review/posture_r19/review_inputs.json','author_review':'pending'}
write(SENTINEL/'CURRENT_REVIEW.json',tracker)
write(HERE/'RESULT.json',{'candidate_sha256':sha(candidate),'motion_sha256':sha(HERE/'frames.json'),'samples':68,
    'contacts_pass':True,'posture_profile_pass':True,'fresh_native_reopen':saved,'media':media,
    'final_helpers_sha256':{p.name:sha(p) for p in HERE.glob('*.py')},'author_visual_review':'pending','sprite_exported':False,'installed':False})
print('R19 verified correction recorded; visual review pending.')
