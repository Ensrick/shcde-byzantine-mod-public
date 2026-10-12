"""Collate actual execution evidence after visual review; no approval inference."""
from pathlib import Path
import json,hashlib,datetime
H=Path(__file__).resolve().parent
def sha(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(name):return json.loads((H/name).read_text())
review=read('SELF_REVIEW.json')
assert review['native_review_complete'] and review['author_review']=='pending'
media=read('media_receipt.json');rows=[]
for kind,phases,count in [('idle',289,144),('walk',65,64)]:
 scene=read(kind+'_scene_receipt.json');contacts=read(kind+'_contacts.json');render=read(kind+'_loop_render_receipt.json')
 assert len(scene['captured_checks'])==len(scene['reopened_checks'])==phases
 assert sha(scene['scene'])==scene['scene_sha256']==render['scene_sha256']==contacts['scene_sha256']
 assert not contacts['failed'] and len(render['images'])==count
 assert {r['view'] for r in render['images']}=={'game','side'}
 rows.append({'action':kind,'scene':scene['scene'],'scene_sha256':scene['scene_sha256'],'capture_replay_samples_each':phases,'visible_contact_samples':len(contacts['checks']),'native_loop_images':count,'fps':scene['fps'],'period_seconds':scene['period_seconds'],'original_source_signatures_preserved':scene['original_rig_rest_geometry_material_image_action_signatures'],'maximum_reopened_surface_error_m':max(max(r['actual_head_surface_error_m'],r['actual_torso_surface_error_m']) for r in scene['reopened_checks']),'maximum_finger_limb_basis_error':max(r['saved_audit']['unchanged_limb_finger_basis_error'] for r in scene['reopened_checks']),'maximum_loop_surface_seam_m':max(scene['loop_seams_m'].values()),'review_sampling_note':'Idle20fps, walk40fps; native source40fps. GIF centisecond durations alternate20/30ms for walk, preserving800ms cycle.'})
appearance=read('appearance_binding_receipt.json');assert len(appearance['checks'])==20
assert all(c['decoded_phase_timeline_verified'] for c in media['clips'])
source=json.loads((H.parent/'design_r97/scene_receipt.json').read_text())
assert sha(source['scene'])==source['scene_sha256']
report={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'Codex self-review; no independent or author verdict inferred','approved_scale_source_unchanged':source['scene_sha256'],'actions':rows,'actual_appearance_binding_checks':len(appearance['checks']),'actual_probe_images_inspected':18,'actual_loop_images_inspected':sum(r['native_loop_images'] for r in rows),'media':media,'visual_review':review,'recipe_sha256':{str(p.relative_to(H)):sha(p) for p in sorted(H.rglob('*.py')) if '_work' not in p.relative_to(H).parts},'state':'READY FOR AUTHOR NATIVE REVIEW: saber relaxed idle and slow walk only','author_review':'pending','installed':False,'remaining':'All other fitted-scale actions/loadouts, full eight-facing teams/horse/appearance gallery, independent mounted-bow aim/gait/layer gates, sprites/runtime/game acceptance.'}
(H/'review_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps({'state':report['state'],'images':report['actual_probe_images_inspected']+report['actual_loop_images_inspected'],'appearances':report['actual_appearance_binding_checks']},indent=2))
