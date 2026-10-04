"""Bind verified saved downward branch; preserve exact level approval history."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];ART=ROOT/'art'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
    candidate=HERE/'Sentinel_Downward_Bow_R30.blend';digest=sha(candidate)
    reports={n:read(HERE/(n+'.json')) for n in ['saved_scene_audit','scope_audit','audit','alignment_summary','media_audit','visual_review']}
    assert all(r['candidate_sha256']==digest for r in reports.values())
    native=reports['saved_scene_audit'];scope=reports['scope_audit'];audit=reports['audit'];arrow=reports['alignment_summary'];visual=reports['visual_review']
    assert native['source_action_count']==171 and native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
    assert native['native_matrix_max_error']<2e-5 and audit['sample_count']==471 and audit['contacts_pass']
    assert audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5 and max(audit['planted_ankle_max_drift_m'].values())<1e-4
    assert audit['string_length_max_error_m']<1e-6 and scope['shared_draw_max_error']<2e-5 and scope['unchanged_local_channels_except_three_spines_max_error']<2e-5
    assert scope['closing_pose_max_error']<2e-5 and arrow['input_report_sha256']==sha(HERE/'audit.json')
    assert arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001 and visual['remaining_defects']==[]
    generic=read(HERE/'workbench_summary.json')
    assert generic['input_sha256']==digest and generic['source_file_unchanged'] and not generic['rotation_jump_review']['events']
    casepath=ART/'reference_workflow/cases/sentinel-downward-shot-r30/case.json';case=read(casepath)
    previous=read(ART/'reference_workflow/cases/sentinel-recurve-unwind-r29/case.json')
    case['reference']=previous['reference']
    case['reference']['adaptation_plan']='Bounded downward branch using approved saved R27 level action within frozen approved R29 scene and its accepted recurve recipe. Historical KayKit firearm audition remains rejected; no new retarget. Re-read primary World Archery torso/waist guidance for both up/down aim. Previously inspected static photograph is historical context, not a complete downward human motion or timing reference.'
    case['human_reference']={'creator':'Andrea Vasquez / World Archery','title':'7 tips for winning at field archery','date':'2017-08-04','url':'https://www.worldarchery.sport/news/150522/7-tips-winning-field-archery','image_url':'https://www.worldarchery.sport/sites/default/files/styles/full_desktop/public/news/images/body/wga17_a17_6742-xl.jpg.webp?itok=_feA8iot','inspected_date':'2026-10-03','access':'Primary article re-read this turn; historical hidden-browser photograph inspection' ,'observed':'Inclined torso and connected shoulder/bow/draw-hand assembly with face anchor','limits':'Historical static modern recurve photograph, cropped lower legs; no new downward pixels or complete downward human motion, hidden-depth, timing or historical release certification.'}
    case['allowed_changes']=['Insert complete full-draw downward aiming transition','Connected distributed three-spine bend with dependent rigid bow/arrow/nock transform','Synchronized time mapping and easing back through recovery']
    case['protected_details']=['All171 source actions, original mesh/material/UV/weight/rest/mount data','Approved shared level retrieval/draw, pelvis/legs/footwork and local arms/fingers; accepted R29 recurve recipe, appearance and fixed string/segment lengths','No sprite export/installation; author level approval retained separately']
    case['candidate']={'path':rel(candidate),'sha256':digest,'equipment_recipe':{'path':'art/sentinel/review/recurve_unwind_r29/bow.py','sha256':sha(HERE.parent/'recurve_unwind_r29/bow.py')}}
    views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v]) for v in ['close','front','left','right','rear','game']]+[('before_after_aim.jpg',['quarter']),('diagnostic_no_shield_0001.png',['quarter']),('aim_neighborhood.jpg',['front']),('release_neighborhood.jpg',['front']),('game_complete_pixel_zoom.jpg',['game'])]
    case['evidence']=[{'path':rel(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':v,'phases':['contact'] if name in ('before_after_aim.jpg','diagnostic_no_shield_0001.png','aim_neighborhood.jpg') else ['contact','follow_through'] if name=='release_neighborhood.jpg' else case['required_phases']} for name,v in views]
    values={'saved_scene_audit':('protected_assets',native['samples'],{'source_actions':171,'native_matrix_max_error':native['native_matrix_max_error']}),
      'scope_audit':('motion_continuity',scope['native_samples'],{'shared_draw_max_error':scope['shared_draw_max_error'],'protected_local_max_error':scope['unchanged_local_channels_except_three_spines_max_error'],'closing_pose_max_error':scope['closing_pose_max_error'],'pitch_added_deg':scope['pitch_added_deg']}),
      'audit':('contact_geometry',audit['sample_count'],{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m']}),
      'alignment_summary':('contact_geometry',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})}
    case['measurements']=[{'category':category,'status':'pass','sample_count':count,'values':val,'limitations':scope['limits'] if name=='scope_audit' else arrow['limits'] if name=='alignment_summary' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for name,(category,count,val) in values.items()]
    case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':visual['reviewer'],'observations':visual['observations'],'remaining_defects':visual['remaining_defects']}
    case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
    tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker)
    assert d['approved_upward_shooting']['candidate_sha256']==scope['source_sha256'];assert d['approved_level_shooting']['candidate_sha256']==scope['level_source_scene_sha256'];assert scope['bow_recipe_sha256']==d['approved_bow_deformation']['recipe_sha256'];assert audit['loaded_reverse_turn_max_rad']==0
    folder='review/downward_shot_r30'
    d.update(current_candidate=folder+'/'+candidate.name,current_candidate_sha256=digest,active_review=folder,status='pending_author_downward_shooting_review',request='Good, it works. Begin the next animation',changed_actions=['Sentinel_Downward_Bow_R30'],current_candidate_note='Complete downward branch from saved approved level action inside accepted R29 scene. Accepted recurve recipe retained; source retrieval/draw/feet/local arms/fingers preserved. Author downward approval pending.',remaining_fit=audit['limitations'],preserved='Fresh native reopen retains all171 prior actions and model/material/UV/weight/rest/mount data. Original level draw/footwork/local arms/fingers and bow-local nock compared against saved R27 action inside R29 source.',timing='R30 native60fps,236 frames,3.9167s;0.6s downward aiming transition. Complete30fps sampled review; game/carrier timing pending.',shooting_timing='R30 downward review3.9167s; historical approved levelR27 and upward/bowR29 retained; carrier timing unverified.')
    for key in ['preview','whole_figure','side_preview','arm_diagnostic']:d[key]=folder+'/out/fixed_views_phases.jpg'
    for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','right')]:d[key]=folder+f'/sentinel_bow_{view}_r30.gif'
    d['motion_reviews']=[r for r in d['motion_reviews'] if r.get('review')!=folder]+[{'action':'Sentinel_Downward_Bow_R30','review':folder,'status':'pending_author_visual_review','scope':'Complete downward aiming branch preserving accepted level draw/footwork/local arms/fingers and R29 bow deformation','native_samples':236,'contact_samples':471,'duration_s':audit['duration_s'],'source_sha256':scope['source_sha256'],'candidate_sha256':digest,'bow_recipe_sha256':scope['bow_recipe_sha256']}]
    d['downward_shooting']={'review':folder,'source_sha256':scope['source_sha256'],'candidate_sha256':digest,'author_review':'pending','scope_audit':folder+'/scope_audit.json','contacts':folder+'/audit.json','visual_review':folder+'/visual_review.json'}
    d['next_review']={'action':'downward_shooting','status':'ready_for_author_review','review':folder,'then':'remaining Sentinel animations, one at a time','basis':'Explicit R29 acceptance with historical R27 level stance/draw approval; shooting requirements queue','queue_source':'review/shot_r16/SHOOTING_REQUIREMENTS.md'};write(tracker,d)
    inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['frozen_source_sha256']=scope['source_sha256'];inputs['bow_recipe_sha256']=scope['bow_recipe_sha256'];inputs['diagnostics']=[n+'.json' for n in reports];write(HERE/'review_inputs.json',inputs)
    print('R30 complete downward review bound to',digest)
if __name__=='__main__':main()
