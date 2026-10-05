"""Bind exact corrected native/media evidence and author feedback."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_locomotion_r41');OUT=MEDIA/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
def main():
    scene=MEDIA/'Sentinel_Locomotion_R41.blend';h=sha(scene)
    fresh=read(HERE/'saved_scene_audit.json');audit=read(HERE/'audit.json');media=read(HERE/'media_audit.json');visual=read(HERE/'visual_review.json');inputs=read(HERE/'review_inputs.json')
    fresh['coverage']=fresh['coverage'].replace('all 181 old actions','all183 old actions');write(HERE/'saved_scene_audit.json',fresh)
    for report in (fresh,audit,media,visual,inputs):assert report['candidate_sha256']==h
    for path,digest in inputs['source_inputs'].items():assert sha(ROOT/path)==digest,('changed input',path)
    assert fresh['source_action_count']==183 and fresh['protected_assets_preserved']
    assert visual['status']=='reviewed' and not visual['remaining_defects']
    for kind in ('walk','run'):
        actual=audit['actions'][kind];native=fresh['actions'][kind];assert actual['contacts_pass']
        assert max(actual['plant_ankle_horizontal_drift_m'].values())<.01
        path=ROOT/f'art/reference_workflow/cases/sentinel-{kind}-r41/case.json';case=read(path);phases=case['required_phases']
        case['candidate']={'path':rel(scene),'sha256':h,'action':'Sentinel_'+kind.title()+'_R41'}
        case['allowed_changes']=['Run right shoulder/elbow lowering only, original right wrist/fingers transported unchanged','Walk sagittal spine straightening and approved relaxed neck/head locals; original pelvis/legs/time protected']
        case['protected_details']=['All183 source actions, including unchanged R40 walk/run and approved idles/shots','Saved geometry/materials/weights/UV/rest/native modes/mounts, original fingers/wrist relationships','No game input, export, installation or runtime edits']
        case['reference']=read(ROOT/f'art/reference_workflow/cases/sentinel-{kind}-r40/case.json')['reference']
        case['reference']['adaptation_plan']='Scoped correction of existing R40, not new donor replacement. Original human full-loop audition re-opened; keep accepted body/legs/timing, correct right running arm and walking trunk/gaze in native controls. Actual current equipped contacts and all six production views checked separately.'
        case['evidence']=[]
        for view in ('front','left','right','rear','quarter','game'):
            image=OUT/f'decoded_{kind}_{view}_complete.jpg'
            case['evidence'].append({'path':rel(image),'sha256':sha(image),'candidate_sha256':h,'opened':True,'views':[view],'phases':phases,'note':'Every decoded frame of complete production-material loop.'})
        proof=OUT/(f'complaint_run_after_quarter_0033.png' if kind=='run' else 'complaint_walk_after_right_0001.png')
        case['evidence'].append({'path':rel(proof),'sha256':sha(proof),'candidate_sha256':h,'opened':True,'views':['quarter'] if kind=='run' else ['right'],'phases':['contact'] if kind=='run' else ['ready'],'note':'Matched complaint proof using actual saved native action. Running back shield hidden only for this diagnostic; quiver retained, complete production views above keep it visible.'})
        reports=[('protected_assets','saved_scene_audit',65,{'old_actions':183,'native_matrix_error':native['native_matrix_max_error'],'finger_error':native['original_finger_error'],'scale_error':native['scale_error'],'length_error':native['length_error_m']},fresh['coverage']),('motion_continuity','saved_scene_audit',65,{'loop_error':native['loop_matrix_error'],'largest_step_deg':native['largest_step_deg']},'Complete saved cycle keys; no continuous dynamics certification.'),('contact_geometry','audit',129,{'body_hits':sum(r['body_hits'] for r in actual['rows']),'quiver_pairs':sum(sum(r['quiver'].values()) for r in actual['rows']),'bow_string_pairs':sum(sum(r['props'].values()) for r in actual['rows']),'sole_min_m':min(v for r in actual['rows'] for v in r['sole'].values()),'plant_drift_m':max(actual['plant_ankle_horizontal_drift_m'].values())},audit['limitations'])]
        case['measurements']=[{'category':cat,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for cat,name,count,values,limits in reports]
        case['visual_review']={'status':'reviewed','candidate_sha256':h,'reviewer':visual['reviewer'],'observations':visual['observations'][kind],'remaining_defects':[]}
        case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(path,case)
    path=ROOT/'art/sentinel/CURRENT_REVIEW.json';tracker=read(path)
    feedback=[{'date':'2026-10-04','candidate_sha256':'297ed7a984272cd9fbecb53faf203af9170b0d339c17fbe3c220c8ea2b0722d6','action':'Sentinel_Run_R40','author_words':'Running looks good, except that his right arm is up for some reason. Did you copy this from the Varangian?','status':'running_accepted_except_right_arm','scope':'Preserve R40 run body/legs/timing; correct raised right arm. No full action approval inferred.'},{'date':'2026-10-04','candidate_sha256':'297ed7a984272cd9fbecb53faf203af9170b0d339c17fbe3c220c8ea2b0722d6','action':'Sentinel_Walk_R40','author_words':'Walking is fine I suppose except he needs his back straighter and not to be looking down','status':'walking_accepted_except_back_and_gaze','scope':'Preserve footwork/cadence; correct walking spine/head. No full action approval inferred.'}]
    tracker.setdefault('prior_motion_feedback',[]).extend(f for f in feedback if f not in tracker['prior_motion_feedback'])
    for r in tracker['motion_reviews']:
        for f in feedback:
            if r.get('action')==f['action']:r['status']=f['status'];r['author_feedback']=f['author_words']
    tracker.update(current_candidate=scene.as_posix(),current_candidate_sha256=h,current_candidate_note='R41 lowers only running right arm; straighter walking back/forward gaze, with R40 hips/legs/time preserved. Awaiting corrected-loop author review.',status='pending_author_locomotion_correction_review',changed_actions=['Sentinel_Walk_R41','Sentinel_Run_R41'],walking_action='Sentinel_Walk_R41',running_action='Sentinel_Run_R41',animation_walk_preview=(MEDIA/'sentinel_walk_r41.gif').as_posix(),animation_run_preview=(MEDIA/'sentinel_run_r41.gif').as_posix(),preview=(OUT/'walk_fixed_views.jpg').as_posix(),whole_figure=(OUT/'run_fixed_views.jpg').as_posix(),side_preview=(OUT/'walk_right_0001.png').as_posix(),animation_front_preview=(MEDIA/'sentinel_walk_front_r41.gif').as_posix(),animation_side_preview=(MEDIA/'sentinel_walk_right_r41.gif').as_posix())
    tracker['next_review']={'actions':['walk','run'],'status':'ready_for_author_correction_review','review':'review/locomotion_r41','candidate_sha256':h}
    tracker['request']='Lower the excessive raised right arm during run; straighten the walking back and lift the downward gaze. Preserve the otherwise accepted motion, default Crossbowman walk and future faster-speed run.'
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action') not in ('Sentinel_Walk_R41','Sentinel_Run_R41')]
    for kind in ('walk','run'):
        tracker['motion_reviews'].append({'action':'Sentinel_'+kind.title()+'_R41','review':'review/locomotion_r41','candidate':scene.as_posix(),'candidate_sha256':h,'status':'pending_author_visual_review','duration_s':1.2 if kind=='walk' else .96,'contact_samples':129,'case':f'art/reference_workflow/cases/sentinel-{kind}-r41/case.json','scope':'Author-requested scoped R40 correction; all183 source actions and complete lower-body motion protected; no deployment.'})
    write(path,tracker);print('R41 evidence bound to',h)
if __name__=='__main__':main()
