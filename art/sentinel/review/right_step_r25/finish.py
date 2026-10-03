"""Bind the exact verified R25 candidate to scoped author history and review case."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];ROOT=ART.parent
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
    native=read(HERE/'saved_scene_audit.json');audit=read(HERE/'audit.json');media=read(HERE/'media_audit.json');scope=read(HERE/'scope_audit.json');pres=read(HERE/'preservation.json');visual=read(HERE/'visual_review.json');arrow=read(HERE/'alignment_summary.json');support=read(HERE/'support_audit.json')
    candidate=HERE/'Sentinel_Right_Step_Bow_R25.blend';digest=sha(candidate)
    assert all(x['candidate_sha256']==digest for x in (native,audit,media,scope,pres,visual,arrow,support))
    assert audit['contacts_pass'] and audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5
    assert max(audit['planted_ankle_max_drift_m'].values())<1e-4
    assert audit['string_length_max_error_m']<1e-6 and native['source_action_count']==166
    assert native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved'] and visual['remaining_defects']==[]
    assert scope['unchanged_all_bow_arrow_nock_loaded_phase_controls_max_error']<2e-5
    assert arrow['input_report_sha256']==sha(HERE/'audit.json') and arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001
    tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker);words="That's good, but I think we need him to move the right leg back instead of the left leg forward, only shifting his left leg as necessary not to twist it"
    history=d.setdefault('author_verdict_history',[]);previous=d.get('last_author_verdict')
    if previous and previous not in history:history.append(previous)
    verdict={'date':'2026-10-03','candidate':'review/step_arrow_r24/Sentinel_Step_Arrow_R24.blend','candidate_sha256':pres['source_sha256'],'author_words':words,'scope':'Favorable R24 response; replace forward left step with rearward right step and minimal necessary left pivot. Retain arrow placement and complete smooth shot; no broad other-action approval inferred.','status':'step_revision_requested'}
    d['last_author_verdict']=verdict;d['latest_motion_feedback']={'date':'2026-10-03','review':'review/step_arrow_r24','author_quote':words,'status':'step_revision_requested','replacement_work':'review/right_step_r25','scope':verdict['scope']}
    d['step_arrow_refinement']['author_review']='favorable_response_right_step_revision_requested';root='review/right_step_r25'
    d.update({'current_candidate':root+'/'+candidate.name,'current_candidate_sha256':digest,'current_candidate_note':'R25 right foot steps backward; left foot stays near start with a small shift/pivot. Supported full legs and dependent pelvis translation; corrected arrow placement and smooth complete shot retained. Author review pending.',
              'request':words,'changed_actions':['Sentinel_Right_Step_Bow_R25'],'active_review':root,'status':'pending_author_visual_review','remaining_fit':audit['limitations'],
              'preserved':'Fresh R25 native reopen preserves clean meshes/materials/UVs/weights/rest/mounts and all166 prior actions. Actual saved comparison protects arm/hand/finger/torso local channels and all bow/arrow/nock/timing controls. Appearance and separately tracked shield decisions retained; downloaded equipment remains RAM-only.',
              'timing':f"R25 native60fps, {native['samples']} samples, {audit['duration_s']:.3f}s; native30fps review media with audited GIF cadence. Game timing pending.",'shooting_timing':f"R25 review duration {audit['duration_s']:.3f}s; game timing unverified."})
    for key in ('preview','whole_figure','side_preview','arm_diagnostic'):d[key]=root+'/out/fixed_views_phases.jpg'
    for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','right')]:d[key]=root+f'/sentinel_bow_{view}_r25.gif'
    for row in d['motion_reviews']:
        if row['review']=='review/step_arrow_r24':row.update({'status':'author_favorable_response_right_step_revision_requested','replacement':root})
    d['motion_reviews']=[r for r in d['motion_reviews'] if r['review']!=root]
    d['motion_reviews'].append({'action':'Sentinel_Right_Step_Bow_R25','review':root,'status':'pending_author_visual_review','scope':'Rearward right step, small left pivot/shift and supported complete legs; protected upper-body/arrow channels and shot timing','native_samples':native['samples'],'contact_samples':audit['sample_count'],'duration_s':audit['duration_s'],'sampled_unwanted_arm_surface_pairs':audit['arm_crossings_total'],'sampled_contained_points':audit['contained_total'],'sampled_bow_string_pairs':audit['prop_crossings_total'],'sampled_placement_arrow_pairs':audit['arrow_crossings_total'],'native_matrix_max_error':native['native_matrix_max_error'],'up_down':'Other heights, carrier conversion and installation pending.'})
    d['right_step_refinement']={'review':root,'candidate_sha256':digest,'source_sha256':pres['source_sha256'],'scope_audit':root+'/scope_audit.json','contacts':root+'/audit.json','native_preservation':root+'/saved_scene_audit.json','visual_review':root+'/visual_review.json','author_review':'pending'};write(tracker,d)
    casepath=ART/'reference_workflow/cases/sentinel-right-step-r25/case.json';case=read(casepath)
    case['candidate']={'path':rel(candidate),'sha256':digest};case['allowed_changes']=['Rearward right-foot step with minimal left-foot shift and pivot','Both complete leg support solves and dependent common pelvis/upper-body/prop translation']
    case['protected_details']=['All clean geometry/materials/UVs/weights/rest/mounts and166 earlier actions','Arm/hand/finger/torso local channels and bow/arrow/nock/phase controls; current appearance and shield-pattern decisions','Complete action including recovery; fixed string/limb mechanics; no game export/install']
    case['reference']=read(ART/'reference_workflow/cases/sentinel-step-arrow-r24/case.json')['reference'];case['reference']['adaptation_plan']='Prior R23 sampled firearm-source audition rejected as archery donors. R25 preserves complete current R24 shot and corrects foot support only; prior inspected human phase photographs remain phase evidence, not new transition timing or donor transfer.'
    views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{view}_complete.jpg',['quarter' if view=='close' else view]) for view in ('close','front','left','right','rear')]
    case['evidence']=[{'path':rel(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':angles,'phases':case['required_phases']} for name,angles in views]
    case['measurements']=[]
    for category,name,count,values in [('protected_assets','saved_scene_audit.json',native['samples'],{'source_actions':166,'native_matrix_max_error':native['native_matrix_max_error']}),
        ('motion_continuity','scope_audit.json',scope['native_samples'],{'unchanged_upper_local_max_error':scope['unchanged_non_leg_non_pelvis_local_channels_max_error'],'right_step_travel_m':scope['step_comparison']['R25']['step_travel_m']['r'],'left_shift_m':scope['step_comparison']['R25']['step_travel_m']['l']}),
        ('contact_geometry','audit.json',audit['sample_count'],{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m']}),
        ('contact_geometry','alignment_summary.json',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})]:
        case['measurements'].append({'category':category,'status':'pass','sample_count':count,'values':values,'limitations':arrow['limits'] if name=='alignment_summary.json' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(HERE/name),'sha256':sha(HERE/name)}})
    case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':'Codex agent; author review pending','observations':visual['observations'],'remaining_defects':visual['remaining_defects']};case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
    inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['frozen_r24_recipe_sha256']=sha(HERE.parent/'step_arrow_r24/motion.py');inputs['diagnostics']=['saved_scene_audit.json','scope_audit.json','support_audit.json','audit.json','alignment_summary.json','media_audit.json','visual_review.json','workbench_summary.json'];write(HERE/'review_inputs.json',inputs)
    print('R25 scoped current review recorded',digest)
if __name__=='__main__':main()
