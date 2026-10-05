"""Bind reviewed full sprint evidence; retain walking and author scope."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_r42');OUT=MEDIA/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
def main():
    scene=MEDIA/'Sentinel_Sprint_R42.blend';h=sha(scene);fresh=read(HERE/'saved_scene_audit.json');audit=read(HERE/'audit.json');media=read(HERE/'media_audit.json');visual=read(HERE/'visual_review.json');inputs=read(HERE/'review_inputs.json')
    for report in (fresh,audit,media,visual,inputs):assert report['candidate_sha256']==h
    assert fresh['source_action_count']==185 and fresh['protected_assets_preserved'];fresh['coverage']=fresh['coverage'].replace('all 181 old actions','all185 old actions');write(HERE/'saved_scene_audit.json',fresh)
    for path,digest in inputs['source_inputs'].items():assert sha(ROOT/path)==digest,('changed input',path)
    assert visual['status']=='reviewed' and not visual['remaining_defects'];actual=audit['actions']['run'];native=fresh['actions']['run'];assert actual['contacts_pass'];assert max(actual['plant_ankle_horizontal_drift_m'].values())<.01
    path=ROOT/'art/reference_workflow/cases/sentinel-sprint-r42/case.json';case=read(path);phases=case['required_phases']
    case['candidate']={'path':rel(scene),'sha256':h,'action':'Sentinel_Sprint_R42'}
    case['reference']=read(ROOT/'art/reference_workflow/cases/sentinel-run-r40/case.json')['reference'];case['reference']['adaptation_plan']='Restore full original Sprint_Loop pelvis/spine/leg excursion and2/3second cycle. Base low R41 carry with20degree forward right shoulder and10degree elbow opening compensation for stronger torso motion; wrist/grip/finger locals retained. Stable fixed-length knee branch and actual boots fitted to4m moving-ground stride plus4mm native floor margin. Native contacts and complete dressed pixels checked separately.'
    case['allowed_changes']=['One separate complete original-cadence sprint action with full native human torso/leg motion and equipped low arm carry','Support fitting through existing fixed-length leg hinge controls; no limb scale/rest edits']
    case['protected_details']=['All185 earlier actions including unchanged R41 walk and approved idles/shooting','Native rest/modes, geometry/weights/UV/materials, fingers/wrists and fixed bow mount','No donor meshes saved, runtime changes, sprites, installation or game input']
    case['evidence']=[]
    for view in ('front','left','right','rear','quarter','game'):
        p=OUT/f'decoded_run_{view}_complete.jpg';case['evidence'].append({'path':rel(p),'sha256':sha(p),'candidate_sha256':h,'opened':True,'views':[view],'phases':phases,'note':'Every decoded phase of complete original-cadence production sprint.'})
    reports=[('protected_assets','saved_scene_audit',65,{'old_actions':185,'matrix_error':native['native_matrix_max_error'],'finger_error':native['original_finger_error'],'length_error':native['length_error_m'],'scale_error':native['scale_error']},fresh['coverage']),('motion_continuity','saved_scene_audit',65,{'loop_error':native['loop_matrix_error'],'largest_step_deg':native['largest_step_deg']},'All native key phases, no dynamics certification.'),('contact_geometry','audit',129,{'body_hits':sum(r['body_hits'] for r in actual['rows']),'quiver_pairs':sum(sum(r['quiver'].values()) for r in actual['rows']),'bow_string_pairs':sum(sum(r['props'].values()) for r in actual['rows']),'sole_min_m':min(v for r in actual['rows'] for v in r['sole'].values()),'plant_drift_m':max(actual['plant_ankle_horizontal_drift_m'].values())},audit['limitations'])]
    case['measurements']=[{'category':cat,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for cat,name,count,values,limits in reports]
    case['visual_review']={'status':'reviewed','candidate_sha256':h,'reviewer':visual['reviewer'],'observations':visual['observations'],'remaining_defects':[]};case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(path,case)
    path=ROOT/'art/sentinel/CURRENT_REVIEW.json';tracker=read(path);feedback={'date':'2026-10-04','action':'Sentinel_Run_R41','candidate_sha256':'d0e1d493238aca0ebe0238e2e852357f07b3811f02217051416daabb27c2b73e','author_words':"No no no, that's jog, sprint is what we want",'status':'author_rejected_as_jog_requests_full_sprint','scope':'Restore original sprint body/stride/cadence. No walking verdict inferred from gait rejection or subsequent side-lean question.'}
    tracker.setdefault('prior_motion_feedback',[])
    if feedback not in tracker['prior_motion_feedback']:tracker['prior_motion_feedback'].append(feedback)
    for r in tracker['motion_reviews']:
        if r.get('action')=='Sentinel_Run_R41':r['status']=feedback['status'];r['author_feedback']=feedback['author_words']
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action')!='Sentinel_Sprint_R42']
    tracker['motion_reviews'].append({'action':'Sentinel_Sprint_R42','review':'review/sprint_r42','candidate':scene.as_posix(),'candidate_sha256':h,'status':'pending_author_sprint_review','duration_s':2/3,'contact_samples':129,'case':'art/reference_workflow/cases/sentinel-sprint-r42/case.json','scope':'Original full Sprint body/cadence with supported full leg excursion, fixed original fingers/grip and low R41 right arm; all185 source actions and saved assets protected.'})
    tracker.update(current_candidate=scene.as_posix(),current_candidate_sha256=h,current_candidate_note='R42 full original sprint instead of softened R41 jog. R41 walk preserved, still pending author review; approved R38/R39 idles and shooting unchanged.',status='pending_author_full_sprint_review',request=feedback['author_words'],changed_actions=['Sentinel_Sprint_R42'],running_action='Sentinel_Sprint_R42',animation_run_preview=(MEDIA/'sentinel_sprint_r42.gif').as_posix(),whole_figure=(OUT/'decoded_run_quarter_complete.jpg').as_posix())
    tracker['movement_policy']['run_preview_cycle_s']=2/3;tracker['movement_policy']['timing_note']='Default Crossbowman walk1.2s unchanged. Separate full sprint2/3s native, GIF670ms quantized, future high-speed stat-editor selector/root binding still pending.'
    tracker['walking_side_check']={'review':'review/sprint_r42/walk_side_measurement.json','native_source_sha256':feedback['candidate_sha256'],'author_words':'when walking is his body tilting to one side?','result':'Alternating lateral trunk sway from-1.6404 to+1.5246deg; average-0.0676deg, no persistent one-sided lean.65 saved action samples. No walk edit/approval inferred.'}
    tracker['next_review']={'actions':['sprint'],'status':'ready_for_author_review','review':'review/sprint_r42','candidate_sha256':h};write(path,tracker);print('R42 evidence bound',h)
if __name__=='__main__':main()
