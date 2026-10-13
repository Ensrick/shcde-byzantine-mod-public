import json,hashlib,shutil
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3]
from streaming_hash import install_streaming_sha
class HashAPI:pass
hash_api=HashAPI();install_streaming_sha(hash_api);sha=hash_api.sha
load=lambda p:json.loads(p.read_bytes())
row=load(O/'build_B.json');audit=load(O/'saved_audit_B.json');scene=R/row['candidate'];source=R/row['source'];assert sha(scene)==row['candidate_sha256']==audit['source_sha256'];assert sha(source)==row['source_sha256'];assert audit['numeric_carry_pass'],'Do not deliver a body-crossing candidate';assert audit['original_preservation'] and audit['sample_count']==481;assert len(row['motion'])==241
assert all(sha(R/p)==h for p,h in load(O/'POSITION_APPROVAL.json')['evidence'].items())
folder=Path('C:/CodexArtBackups/border-rider/soft_sling_shot_r156');folder.mkdir(parents=True,exist_ok=True);backup=folder/scene.name
if backup.exists():assert sha(backup)==sha(scene)
else:shutil.copy2(scene,backup)
assert sha(backup)==sha(scene)
media=[]
for kind in ('full','close'):
 p=O/('forward_shoot_'+kind+'_B.gif');im=Image.open(p);assert im.n_frames==40;media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frames':40,'duration_ms':4000})
 for view in ('right','rear','front_quarter'):
  p=O/('forward_'+view+'_'+kind+'_decoded_B.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
p=O/'forward_shoot_close_phases_B.jpg';media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
native=load(O/'native_render_B.json');assert native['source_sha256']==sha(scene) and len(native['frames'])==240
for m in native['frames']:assert sha(O/m['file'])==m['sha256']
manifest={'round':'R156','status':'Forward shooting source preview; author verdict pending','source':row['candidate'],'source_sha256':sha(scene),'protected_source':row['source'],'protected_source_sha256':sha(source),'approved_static_source':row['approved_static_source'],'approved_static_source_sha256':row['approved_static_source_sha256'],'backup':str(backup),'backup_sha256':sha(backup),'audit':'saved_audit_B.json','audit_sha256':sha(O/'saved_audit_B.json'),'media':media,'raw_gear_cache_sha256':sha(O/'_work/captured_gear_B.npz'),'reference_cache_sha256':sha(O/'_work/approved_sling_reference_B.npz'),'original_preservation':True,'original_cape_visible':True,'numeric_carry_pass':audit['numeric_carry_pass'],'strict_contact_pass':audit['strict_contact_pass'],'native_leather_physics':False,'active_source':False,'installed':False,'exported':False,'remaining':['Author complete forward shot/sling verdict','Any recorded contacts or interpolation defects','Other aims/moving independent clocks/variants/layers/facings/joins/export/runtime/install/live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
(O/'SELF_REVIEW.json').write_text(json.dumps({'scope':'Complete standing-forward shooting clock only','native_views_opened':['right','rear','front_quarter'],'decoded_frames_per_view':40,'whole_and_close_sheets_opened':True,'close_phase_sheet_opened':True,'sample_count':481,'numeric_carry_pass':audit['numeric_carry_pass'],'strict_contacts':audit['strict_contact_pass'],'author_verdict':'pending','installed':False,'not_proven':'Free physical drape, other aims/riding/clocks/variants/export/runtime/live game.'},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'source_saved':True,'native_images':240,'audit_phases':251,'numeric_carry_pass':audit['numeric_carry_pass'],'strict_contact_pass':audit['strict_contact_pass'],'backup_verified':True,'installed':False}))
