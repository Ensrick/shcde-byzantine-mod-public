"""Freeze the completed native review and its actual local checks."""
import json,hashlib,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':Path(p).relative_to(ROOT).as_posix(),'sha256':sha(p)}
case=json.loads((H/'case.json').read_text());fit=json.loads((OUT/'fit_checks.json').read_text());saved=json.loads((OUT/'saved_checks.json').read_text());contact=json.loads((OUT/'contact_regression.json').read_text());media=json.loads((OUT/'review_media.json').read_text());visual=json.loads((OUT/'visual_review.json').read_text())
assert saved['passed'] and fit['surface_passed'] and not contact['baseline']['close_back_contact'] and contact['candidate']['close_back_contact'] and visual['complete_loop_inspected']
source=ROOT/case['source'];candidate=ROOT/fit['candidate']['path'];assert sha(source)==case['source_sha256'] and sha(candidate)==fit['candidate']['sha256']
for row in media['outputs']+media['overview_pages']:assert sha(ROOT/row['path'])==row['sha256']
assert all((ROOT/row['path']).stat().st_size<5*1024*1024 for row in media['outputs'])
render=json.loads((OUT/'loop/render_manifest.json').read_text());assert render['status']=='complete' and render['native_image_count']==291 and render['source_sha256']==sha(candidate)
inputs=[pin(source),pin(candidate),pin(ROOT/'art/shared_motions/banks/dig_r47_approved.json')]
for key in ('production_recipe','sprite_config','cycle_path','render_script'):
 p=ROOT/render[key];hash_key='cycle_sha256' if key=='cycle_path' else key+'_sha256';assert sha(p)==render[hash_key];inputs.append(pin(p))
inputs.append(pin(ROOT/'art/sentinel/game_ready_r66/render.py'))
base=subprocess.check_output(['git','-C',str(ROOT),'log','-1','--format=%H','--',source.relative_to(ROOT).as_posix()],text=True).strip()
manifest={'schema':'byzantine_review_manifest/1','unit':'sentinel','round':'dig_back_shield_r79','state':'PROPOSED','renderer':'cycles-atlas','author_facing':True,'date':'2026-10-09','base_commit':base,'inputs':inputs,'tools':{'blender':'4.4.0','scripts':[pin(H/n) for n in ('build_fit.py','verify_saved.py','contact_regression.py','render_review.py','assemble_review.py','finish_review.py')]},'gates':{'approved_motion_preserved':{'samples':769,'bones':65,'body_error_max':saved['body_error_max'],'shovel_dirt_error_max':saved['shovel_dirt_error_max'],'passed':True},'all_mesh_uv_material_slots_weights_preserved':{'passed':saved['all_mesh_uv_material_slot_weight_hashes_equal']},'equipped_shield_crossings':{'samples':len(fit['surface_samples']),'maximum':max(r['shield_equipped_crossings'] for r in fit['surface_samples']),'passed':fit['surface_passed']},'actual_back_contact':{'baseline_red':not contact['baseline']['close_back_contact'],'candidate_maximum_m':contact['candidate']['maximum_m'],'tolerance_m':.01,'passed':contact['candidate']['close_back_contact']},'complete_native_review':{'sampled_times':97,'views':3,'native_images':291,'gif_frames':96,'duration_s':3.2,'agent_pixel_review':visual['complete_loop_inspected'],'author_approved':False}},'media':media['outputs']+[pin(OUT/'before_after.png'),pin(OUT/'close_fit/close_board.png')],'checks':[pin(OUT/n) for n in ('fit_checks.json','saved_checks.json','contact_regression.json','visual_review.json','review_media.json','loop/render_manifest.json')],'rounds_on_same_defect':1,'verdict':None,'installed':False,'scope':'Existing shield rigid mount and dig bow visibility only; R47 body motion unchanged. Reverse fill, variant/facing banks, export and game QA remain open.'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');assert (H/'manifest.json').stat().st_size<50000
print('R79_REVIEW_MANIFEST_PASS',sha(candidate),len(media['overview_pages']))
