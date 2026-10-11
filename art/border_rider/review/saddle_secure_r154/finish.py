"""Bind selected native sources, actual audits and media; never promote/install."""
import hashlib,json,shutil
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
def write(name,value):(O/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
backup=Path('C:/CodexArtBackups/border-rider/saddle_secure_r154');backup.mkdir(parents=True,exist_ok=True)
rows=[]
for aim,trial in ((0,'I'),(3,'G'),(4,'G')):
 ident='standing_aim_'+str(aim);build=load(O/(ident+'_build_'+trial+'.json'));scene=R/build['candidate'];original=R/build['source'];audit=load(O/(ident+'_saved_audit_'+trial+'.json'))
 assert sha(scene)==build['candidate_sha256'] and sha(original)==build['source_sha256']
 assert audit['source_sha256']==sha(scene) and audit['original_preservation'] and audit['sample_count']==251
 assert audit['secured_mount_numeric_pass'] and not audit['contact_pass']
 dest=backup/scene.name
 if dest.exists():assert sha(dest)==sha(scene)
 else:shutil.copy2(scene,dest)
 assert sha(dest)==sha(scene)
 cape=O/'_work'/('native_cape_'+ident+'.npz');suffix='_I' if trial=='I' else ''
 names=[ident+'_secured'+suffix+'.gif',ident+'_secured_detail'+suffix+'.gif',ident+'_secured_close'+suffix+'.jpg']
 for view in ('right','rear','front_quarter'):
  names.extend([ident+'_'+view+'_decoded'+suffix+'.jpg',ident+'_'+view+'_detail_decoded'+suffix+'.jpg'])
 media=[]
 for name in names:
  p=O/name;im=Image.open(p);record={'file':p.relative_to(R).as_posix(),'sha256':sha(p),'size':list(im.size)}
  if p.suffix=='.gif':assert im.n_frames==40;record.update(frames=40,duration_ms=100,total_ms=4000)
  media.append(record)
 for kind in ('full','detail'):
  receipt=load(O/(ident+'_render_'+trial+'_'+kind+'.json'));assert receipt['source_sha256']==sha(scene) and len(receipt['frames'])==120
  for f in receipt['frames']:assert sha(O/f['file'])==f['sha256']
 contact=load(O/(ident+'_cape_contact.json'))
 rows.append({'aim':ident,'trial':trial,'source':build['candidate'],'source_sha256':sha(scene),'protected_source':build['source'],'protected_source_sha256':sha(original),'backup':str(dest),'backup_sha256':sha(dest),'build_receipt':ident+'_build_'+trial+'.json','build_receipt_sha256':sha(O/(ident+'_build_'+trial+'.json')),'audit':ident+'_saved_audit_'+trial+'.json','audit_sha256':sha(O/(ident+'_saved_audit_'+trial+'.json')),'native_cape_cache':cape.relative_to(R).as_posix(),'native_cape_cache_sha256':sha(cape),'native_cape_seam_m':contact['native_seam_m'],'checks':{'samples':251,'original_meshes':audit['original_meshes'],'original_materials':audit['original_materials'],'original_actions':audit['original_actions'],'evaluated_pose_checks':audit['evaluated_pose_checks'],'anchor_error_m':audit['max_saddle_anchor_error_m'],'rigidity_error_m':audit['rigidity_error_m'],'largest_half_frame_axis_step_deg':audit['largest_half_frame_axis_step_deg'],'contact_samples_by_part':{n:len(v) for n,v in audit['contacts'].items()},'new_cape_gear_contact_samples':len(audit['new_cape_gear_contacts']),'secured_mount_numeric_pass':True,'strict_contact_pass':False},'media':media})
write('review_manifest.json',{'round':'R154','status':'PROTOTYPE - strict contacts/settling fail, author review pending','request':['Too, loose. It\'s not secured. The butt of the spear should be on the saddle.','Get it closer in'],'scope':'Three separate stationary shooting source copies only','active_source':False,'installed':False,'exported':False,'rows':rows,'render_config_sha256':sha(O/'render_config.json'),'source_actor_preservation':True,'original_cape_data_preserved':True,'original_cape_visibility_replaced':True,'native_cape_physics':True,'leather_native_physics':False,'coupled_rigid_pole_physics':False,'forward_collider_replay_binding_complete':False,'remaining':['Strict band/cape/pole gear contacts','Native cape loop settling','Exact forward cached pole collider provenance','Author source review','Other shots, independent moving clocks, variants/layers/facings/export/runtime/install/live QA']})
write('SELF_REVIEW.json',{'round':'R154','selected':[{k:r[k] for k in ('aim','trial','source_sha256','checks')} for r in rows],'visual_review':'Selected three-angle complete40-frame close sheets and four-phase close sheets opened; whole framing checked. Native 3D pixels only, gray backing/labels in composition. Closer fixed saddle support evident; band/cape contact and settling defects remain. No author verdict assumed.','internal_rejection':'Forward H quick band row projection caused shoulder kinks. I replaces only this band using full coherent surface fitting; H source/media/audit retained.','strict_contact_pass':False,'installable':False,'anatomy_edit':False,'original_fist_geometry_preserved':True})
write('FAILED_REVIEW.json',{'round':'R154','rejected_source_round':'R153','frozen_rejection':'AUTHOR_REJECTION.json','failures':[{'trial':'A-E sparse proofs','finding':'Sparse poses do not certify complete action; geometry probes retained.'},{'trial':'F full fitting','finding':'No unobstructed pole direction at early phases; original captured cape crosses saddle region. diagnose_blockage.py records actual meshes, not a guessed origin.'},{'trial':'G0','finding':'Runner480s timeout during full band refit after native cape cache was saved. Cache retained; no G0 scene falsely reported as saved.'},{'trial':'H0','finding':'Fast whole-row band projection left visible right-shoulder kinks; rejected, preserved. I performs coherent full band refit.'},{'trial':'First G material audit','finding':'False mismatch from tuple/list JSON serialization; repaired by reading live original materials first and comparing saved receipt canonically. Original material acceptance unchanged.'},{'trial':'Selected I0/G3/G4','finding':'Saved-source strict contacts fail, native cape end-first seams166-210mm, forward cached pole collider arrays not bound. Numeric saddle/rigidity pass is not promotion.'}],'next':'Inventory exact intersecting triangles and native loop-boundary samples; correct new gear/cape without changing protected fists/body or reducing audit gates. Bind forward actual pole collider arrays before any physics-certified continuation.','logs_preserved_in':'art/varangian/_scratch/logs/br_r154_*','installed':False})
print(json.dumps({'rows':len(rows),'samples':sum(r['checks']['samples'] for r in rows),'media':sum(len(r['media']) for r in rows),'backups_verified':True,'strict_contacts':False}))
