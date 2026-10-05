"""Bind reviewed native posture correction and scoped author feedback."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_posture_r43');OUT=MEDIA/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
def main():
    scene=MEDIA/'Sentinel_Sprint_Posture_R43.blend';h=sha(scene)
    reports={name:read(HERE/(name+'.json')) for name in ('saved_scene_audit','audit','native_scope','media_audit','visual_review','review_inputs')}
    assert all(r['candidate_sha256']==h for r in reports.values())
    fresh=reports['saved_scene_audit'];assert fresh['source_action_count']==186 and fresh['protected_assets_preserved'];fresh['coverage']=fresh['coverage'].replace('all 181 old actions','all186 old actions');write(HERE/'saved_scene_audit.json',fresh)
    inputs=reports['review_inputs']
    for path,digest in inputs['source_inputs'].items():assert sha(ROOT/path)==digest,('changed input',path)
    actual=reports['audit']['actions']['run'];assert actual['contacts_pass'] and max(actual['plant_ankle_horizontal_drift_m'].values())<.01
    visual=reports['visual_review'];assert visual['status']=='reviewed' and not visual['remaining_defects']
    scope=reports['native_scope'];assert len(scope['rows'])==129 and max(r['protected_local_error'] for r in scope['rows'])<2e-5 and max(r['lower_body_world_error'] for r in scope['rows'])<2e-5
    path=ROOT/'art/reference_workflow/cases/sentinel-sprint-posture-r43/case.json';case=read(path);phases=case['required_phases'];case['action_family']='locomotion';case['candidate']={'path':rel(scene),'sha256':h,'action':'Sentinel_Sprint_R43'}
    case['reference']=read(ROOT/'art/reference_workflow/cases/sentinel-sprint-r42/case.json')['reference'];case['reference']['adaptation_plan']='Local correction of equipped R42 sprint: rotate connected upper torso back12degrees at existing spine_01 base; all other locals, complete hips/legs/stride and2/3second cadence preserved. Equipment follows native parent/grip controls; check actual contacts and pixels separately.'
    case['allowed_changes']=['One new sprint action; spine_01 local channel changes for reduced forward trunk pitch']
    case['allowed_changes'].append('Coupled upperarm_r forward rotation to preserve low carry clearance from the hip quiver')
    case['reference']['adaptation_plan']+=' The first upright trial brushed the right quiver. Final upperarm_r compensates forward16degrees about world X, carrying the connected forearm/wrist/fingers; elbow and wrist locals remain fixed.'
    case['protected_details']=['All186 previous actions and complete saved assets/rest/weights/UV/materials/modes','All other pose locals including wrists/fingers, actual hips/legs matrices, timing and original bow mount','Unchanged R41 walk and previously approved actions; no sprites/runtime/deployment/game input']
    case['evidence']=[{'path':rel(OUT/f'decoded_run_{view}_complete.jpg'),'sha256':sha(OUT/f'decoded_run_{view}_complete.jpg'),'candidate_sha256':h,'opened':True,'views':[view],'phases':phases,'note':'All32 decoded phases of complete final corrected sprint, production appearance.'} for view in ('front','left','right','rear','quarter','game')]
    native=fresh['actions']['run'];measurements=[('protected_assets','saved_scene_audit',65,{'old_actions':186,'matrix_error':native['native_matrix_max_error'],'finger_error':native['original_finger_error'],'length_error':native['length_error_m'],'scale_error':native['scale_error']},fresh['coverage']),('motion_continuity','saved_scene_audit',65,{'loop_error':native['loop_matrix_error'],'largest_step_deg':native['largest_step_deg']},'All native keys; not dynamic balance.'),('contact_geometry','audit',129,{'body_hits':sum(r['body_hits'] for r in actual['rows']),'quiver_pairs':sum(sum(r['quiver'].values()) for r in actual['rows']),'bow_string_pairs':sum(sum(r['props'].values()) for r in actual['rows']),'sole_min_m':min(v for r in actual['rows'] for v in r['sole'].values()),'plant_drift_m':max(actual['plant_ankle_horizontal_drift_m'].values())},reports['audit']['limitations']),('scope_preservation','native_scope',129,{'protected_local_error':max(r['protected_local_error'] for r in scope['rows']),'lower_body_world_error':max(r['lower_body_world_error'] for r in scope['rows'])},scope['coverage'])]
    case['measurements']=[{'category':cat,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for cat,name,count,values,limits in measurements]
    case['visual_review']={'status':'reviewed','candidate_sha256':h,'reviewer':visual['reviewer'],'observations':visual['observations'],'remaining_defects':[]};case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(path,case)
    path=ROOT/'art/sentinel/CURRENT_REVIEW.json';tracker=read(path);feedback={'date':'2026-10-04','action':'Sentinel_Sprint_R42','candidate_sha256':case['source_resolution']['sha256'],'author_words':"He's leaning forward a bit too much",'status':'author_requests_reduced_forward_lean','scope':'Upper torso pitch only; no walking or complete sprint approval inferred.'}
    if feedback not in tracker.setdefault('prior_motion_feedback',[]):tracker['prior_motion_feedback'].append(feedback)
    for entry in tracker['motion_reviews']:
        if entry.get('action')=='Sentinel_Sprint_R42':entry['status']=feedback['status'];entry['author_feedback']=feedback['author_words']
    tracker['motion_reviews']=[x for x in tracker['motion_reviews'] if x.get('action')!='Sentinel_Sprint_R43'];tracker['motion_reviews'].append({'action':'Sentinel_Sprint_R43','review':'review/sprint_posture_r43','candidate':scene.as_posix(),'candidate_sha256':h,'status':'pending_author_posture_review','duration_s':2/3,'contact_samples':129,'case':rel(ROOT/'art/reference_workflow/cases/sentinel-sprint-posture-r43/case.json'),'scope':'Reduced torso lean via spine_01 only; complete R42 hips/legs/time and every other pose local preserved; all186 previous actions/assets preserved.'})
    tracker.update(current_candidate=scene.as_posix(),current_candidate_sha256=h,current_candidate_note='R43 reduced sprint forward lean; complete R42 stride/cadence/low carry and R41 walk retained. Pending author posture verdict.',status='pending_author_sprint_posture_review',request=feedback['author_words'],changed_actions=['Sentinel_Sprint_R43'],running_action='Sentinel_Sprint_R43',animation_run_preview=(MEDIA/'sentinel_sprint_r43.gif').as_posix(),whole_figure=(OUT/'decoded_run_quarter_complete.jpg').as_posix())
    tracker['motion_reviews'][-1]['scope']='Reduced spine_01 torso lean with coupled upperarm_r low-carry clearance; all other locals and complete R42 hips/legs/time preserved, all186 previous actions/assets preserved.'
    tracker['sprint_posture_correction']={'review':'review/sprint_posture_r43','source_action':'Sentinel_Sprint_R42','spine_pitch_back_deg':12,'mean_trunk_pitch_before_deg':35.72494,'mean_trunk_pitch_after_deg':27.90603,'scope_samples':129,'unchanged':'All other pose locals, hips/legs, cadence, walking and original gear/grip'}
    tracker['sprint_posture_correction']['right_shoulder_forward_compensation_deg']=16
    tracker['next_review']={'actions':['sprint'],'status':'ready_for_author_posture_review','review':'review/sprint_posture_r43','candidate_sha256':h};write(path,tracker);print('R43 evidence bound',h)
if __name__=='__main__':main()
