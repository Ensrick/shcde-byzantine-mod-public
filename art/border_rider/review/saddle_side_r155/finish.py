import hashlib,json,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
row=read(O/'static_fitting_A.json');audit=read(O/'saved_static_audit.json');source=R/row['source'];scene=R/row['candidate']
assert sha(source)==row['source_sha256'] and sha(scene)==row['candidate_sha256']==audit['exact_source_sha256']
assert audit['original_preservation'] and not audit['R154_lower_shaft_baseline_pass'] and audit['R155_right_side_lower_shaft_test_pass']
assert all(sha(R/p)==h for p,h in read(O/'AUTHOR_REJECTION.json')['evidence'].items())
for media in row['native_renders']:assert sha(O/media['file'])==media['sha256']
folder=Path('C:/CodexArtBackups/border-rider/saddle_side_r155');folder.mkdir(parents=True,exist_ok=True);backup=folder/scene.name
if backup.exists():assert sha(backup)==sha(scene)
else:shutil.copy2(scene,backup)
assert sha(backup)==sha(scene)
manifest={'round':'R155','status':'STATIC source placement only; author review pending','scope':'Right saddle-side lower shaft, no invented socket/ties; original R147 actors/cape unchanged','source':row['candidate'],'source_sha256':sha(scene),'protected_source':row['source'],'protected_source_sha256':sha(source),'backup':str(backup),'backup_sha256':sha(backup),'audit':'saved_static_audit.json','audit_sha256':sha(O/'saved_static_audit.json'),'media':{n:sha(O/n) for n in ('saddle_side_close.jpg','saddle_side_full.jpg')},'static_frame':691,'original_preservation':True,'original_cape_visible':True,'strict_contact_pass':audit['strict_contact_pass'],'author_review':'pending','active_source':False,'installed':False,'exported':False,'remaining':['Author static-position verdict','Complete turn/shooting/riding/cloth/variant coverage after that verdict','Original open export/runtime/install/live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
(O/'SELF_REVIEW.json').write_text(json.dumps({'scope':'Native static frame691 only','angles_opened':['right','rear','front_quarter','back_right'],'whole_and_close_views_opened':True,'original_actor_fists_materials_cape_preserved':True,'socket_or_saddle_ties_present':False,'strict_contacts':row['visible_contacts'],'author_verdict':'pending','animation_review':False,'installed':False},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'static_position_baseline_red':True,'candidate_local_position_pass':True,'strict_contacts':audit['strict_contact_pass'],'backup_verified':True,'installed':False}))
