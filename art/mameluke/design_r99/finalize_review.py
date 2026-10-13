"""Collate executed evidence after complete native/media self-review."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
read=lambda n:json.loads((H/n).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
review=read('SELF_REVIEW.json');assert review['native_review_complete'] and review['author_review']=='pending'
scene=read('idle_scene_receipt.json');contacts=read('idle_contacts.json');arms=read('arm_contacts.json');reg=read('control_regression.json')
assert len(scene['captured_checks'])==len(scene['reopened_checks'])==289
assert len(contacts['checks'])==37 and not contacts['failed'] and not arms['new_contact_failures']
assert reg['approved_source_unchanged'] and len(reg['new_actual_production'])==9
assert sha(scene['scene'])==scene['scene_sha256']
palette=read('appearance_binding_receipt.json');assert len(palette['checks'])==10
render=read('idle_loop_render_receipt.json');assert len(render['images'])==144
for row in render['images']:assert sha(row['path'])==row['sha256']
for name in ['queue_fit_v3.json','queue_proofs.json','queue_loops.json']:
 q=read(name);assert q['current']=='complete' and all(r['exit_code']==0 for r in q['completed'])
media=read('media_receipt.json');assert len(media['clips'])==1
clip=media['clips'][0];assert clip['source_phases']==72 and clip['review_duration_ms']==3600 and clip['decoded_phase_timeline_verified'];assert sha(clip['gif'])==clip['sha256']
receipt={'date':'2026-10-12','state':'READY FOR AUTHOR NATIVE REVIEW: scale-mail attentive saber idle only','appearance_source_sha256':scene['approved_scale_source_sha256'],'motion_source':scene['motion_source'],'native_scene':scene['scene'],'native_scene_sha256':scene['scene_sha256'],'captured_half_phases':289,'saved_reopened_half_phases':289,'shield_contact_phases':37,'actual_forearm_chest_phases':37,'protected_original_data':scene['original_rig_rest_geometry_material_image_action_signatures'],'finish_binding_checks':10,'proof_native_images':20,'complete_loop_native_images':144,'media':clip,'self_review':review,'dependencies':read('native_dependencies_receipt.json'),'recipe_sha256':{p.name:sha(p) for p in H.glob('*.py')},'author_review':'pending','installed':False,'remaining':'Lance and remaining fitted-scale actions/loadouts, all five solid horse coats, complete eight-facing team/appearance/gallery and independent mounted-bow checks before sprite/game integration.'}
(H/'review_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('Executed R99 native, contact, appearance and decoded full-loop evidence collated.')
