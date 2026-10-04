"""Bind both complete direct-aim corrections after numeric and pixel review."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];ART=ROOT/'art';REVIEW=HERE.parent
REQUEST="Good, instead of having the up and down shots go to the normal aim position and then aim down, why not go straight to that aim?"
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 tracker=ART/'sentinel/CURRENT_REVIEW.json';current=read(tracker);branches={};case_source_hash='333da0cd89be8bdd698c1440d6c9a5a73b14fa1df5ed6631774d009d3bc418c2'
 for direction in ['up','down']:
  d=REVIEW/f'direct_{direction}_r31';p=read(d/'preservation.json');candidate=d/(p['new_action']+'.blend');digest=sha(candidate)
  reports={n:read(d/(n+'.json')) for n in ['saved_scene_audit','scope_audit','audit','alignment_summary','media_audit','visual_review']}
  assert all(r['candidate_sha256']==digest for r in reports.values())
  native,scope,audit,arrow,visual=[reports[n] for n in ['saved_scene_audit','scope_audit','audit','alignment_summary','visual_review']]
  assert scope['bow_recipe_sha256']==current['approved_bow_deformation']['recipe_sha256']
  assert scope['source_sha256']==case_source_hash
  assert native['source_action_count']==172 and native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
  assert native['native_matrix_max_error']<2e-5 and audit['sample_count']==399 and audit['contacts_pass']
  assert audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5 and max(audit['planted_ankle_max_drift_m'].values())<1e-4
  assert audit['string_length_max_error_m']<1e-6 and audit['loaded_reverse_turn_max_rad']==0
  assert scope['unchanged_retrieval_max_error']<2e-5 and scope['unchanged_local_channels_except_three_spines_max_error']<2e-5
  assert scope['direct_timing']['accepted_full_draw_release_recovery_matrix_max_error']<2e-5 and scope['direct_timing']['accepted_props_max_error']<2e-5
  assert scope['closing_pose_max_error']<2e-5 and arrow['input_report_sha256']==sha(d/'audit.json')
  assert arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001 and not visual['remaining_defects']
  generic=read(d/'workbench_summary.json');assert generic['input_sha256']==digest and generic['source_file_unchanged'] and not generic['rotation_jump_review']['events']
  casepath=ART/f'reference_workflow/cases/sentinel-direct-{direction}-r31/case.json';case=read(casepath)
  previous=read(ART/'reference_workflow/cases/sentinel-downward-shot-r30/case.json')
  case['reference']=copy.deepcopy(previous['reference']);case['reference']['adaptation_plan']='Local preparation/timing correction from protected R29/R30 angled shots and their saved shared R27 draw. Historical original KayKit firearm audition remains rejected; no new retarget or new human motion claim.'
  case['human_reference']=copy.deepcopy(previous['human_reference']);case['human_reference']['access']='Historical R29/R30 reference context retained; no new article or photograph inspection this correction'
  case['allowed_changes']=['Progress connected three-spine pitch during raise/draw','Remove separate0.6s full-draw height adjustment','Synchronize complete body and dependent props with shorter action']
  case['protected_details']=['All172 native source actions and model/material/UV/weights/rest/mount data','Original retrieval, local arms/fingers/legs and source-mapped feet, bow-local draw, accepted recurve recipe','Exact prior full angled draw, release and recovery after0.6s time shift; no sprite export/install/game']
  case['candidate']={'path':rel(candidate),'sha256':digest,'equipment_recipe':{'path':'art/sentinel/review/recurve_unwind_r29/bow.py','sha256':sha(REVIEW/'recurve_unwind_r29/bow.py')}}
  views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v]) for v in ['close','front','left','right','rear','game']]+[('before_after_preparation.jpg',['quarter']),('diagnostic_no_shield.png',['quarter']),('aim_neighborhood.jpg',['front']),('release_neighborhood.jpg',['front']),('game_complete_pixel_zoom.jpg',['game'])]
  case['evidence']=[{'path':rel(d/'out'/name),'sha256':sha(d/'out'/name),'candidate_sha256':digest,'opened':True,'views':v,'phases':['preparation','drive','contact'] if name=='before_after_preparation.jpg' else ['contact'] if name=='diagnostic_no_shield.png' else ['preparation','drive'] if name=='aim_neighborhood.jpg' else ['contact','follow_through'] if name=='release_neighborhood.jpg' else case['required_phases']} for name,v in views]
  values={'saved_scene_audit':('protected_assets',native['samples'],{'source_actions':172,'native_matrix_max_error':native['native_matrix_max_error']}),'scope_audit':('motion_continuity',scope['native_samples'],{k:v for k,v in scope['direct_timing'].items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),'audit':('contact_geometry',audit['sample_count'],{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m']}),'alignment_summary':('contact_geometry',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})}
  case['measurements']=[{'category':cat,'status':'pass','sample_count':count,'values':val,'limitations':scope['limits'] if name=='scope_audit' else arrow['limits'] if name=='alignment_summary' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(d/(name+'.json')),'sha256':sha(d/(name+'.json'))}} for name,(cat,count,val) in values.items()]
  case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':visual['reviewer'],'observations':visual['observations'],'remaining_defects':visual['remaining_defects']};case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
  inputs=read(d/'review_inputs.json');inputs['helpers_sha256']={f.name:sha(f) for f in d.glob('*.py')};inputs['frozen_source_sha256']=scope['source_sha256'];inputs['bow_recipe_sha256']=scope['bow_recipe_sha256'];write(d/'review_inputs.json',inputs)
  folder=f'review/direct_{direction}_r31';branches[direction]={'review':folder,'candidate':folder+'/'+candidate.name,'candidate_sha256':digest,'action':p['new_action'],'status':'pending_author_visual_review','duration_s':audit['duration_s'],'contact_samples':audit['sample_count'],'scope_audit':folder+'/scope_audit.json'}
  current['motion_reviews']=[r for r in current['motion_reviews'] if r.get('review')!=folder]+[branches[direction]]
 current['latest_motion_feedback']={'author_words':REQUEST,'status':'preparation_changes_requested','scope':'R29 upward and R30 downward are retained checkpoints; author requests both prepare directly to their final aim','source_reviews':['review/recurve_unwind_r29','review/downward_shot_r30'],'work_commit':'de27c18f'}
 current.update(current_candidate=branches['up']['candidate'],current_candidate_sha256=branches['up']['candidate_sha256'],active_review='review/direct_up_r31',status='pending_author_direct_up_and_down_review',request=REQUEST,changed_actions=[v['action'] for v in branches.values()],current_candidate_note='Paired R31 direct up/down aiming preparation, removing level-then-tilt interval. Final angled draw/release/recovery preserved. Author review pending.',timing='Both complete native60fps actions200frames3.3167s; height reached during raise/draw,0.6s adjustment removed; carrier/game timing unverified.',shooting_timing='R31 direct up/down3.3167s; historical level/up/bow approvals retained separately.',preserved='Fresh native checks retain172 source actions and geometry/material/weights/UV/rest/mount data. Source local arms/fingers/legs, draw and accepted angled final/release/recovery checked.',direct_aim=branches)
 for key in ['preview','whole_figure','side_preview','arm_diagnostic']:current[key]='review/direct_up_r31/out/fixed_views_phases.jpg'
 for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','right')]:current[key]=f'review/direct_up_r31/sentinel_bow_{view}_r31.gif'
 current['downward_shooting']['author_review']='preparation_changes_requested'
 current.setdefault('upward_shooting',{})['direct_preparation_revision']='review/direct_up_r31'
 current['next_review']={'action':'direct_up_and_down_shooting','status':'ready_for_author_review','reviews':[v['review'] for v in branches.values()]};write(tracker,current)
 print('Both R31 candidates bound; prior approvals retained; new preparation pending author')
if __name__=='__main__':main()
