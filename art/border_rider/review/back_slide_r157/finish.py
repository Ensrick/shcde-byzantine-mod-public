"""Freeze inspected C review with verified backup and portable receipt summaries."""
import json,hashlib,shutil,re,zipfile
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3];old=R/'art/border_rider/review/soft_sling_shot_r156'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
row=json.loads((O/'build_C.json').read_bytes());a=json.loads((O/'saved_audit_C.json').read_bytes());scene=R/row['candidate'];assert sha(scene)==row['candidate_sha256']==a['source_sha256'];assert a['numeric_carry_pass'] and a['sample_count']==477 and a['original_preservation'];assert a['largest_sample_axis_step_deg']<1.0;assert a['largest_nearest_torso_back_centerline_gap_m']<.06
backup=Path('C:/CodexArtBackups/border-rider/back_slide_r157');backup.mkdir(parents=True,exist_ok=True);dest=backup/scene.name
if not dest.exists():shutil.copy2(scene,dest)
assert sha(scene)==sha(dest)
media=[]
for kind in ('full','close'):
 p=O/('forward_shoot_'+kind+'_C.gif');im=Image.open(p);assert im.n_frames==40;media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frames':40})
 for view in ('right','rear','front_quarter'):
  p=O/('forward_'+view+'_'+kind+'_decoded_C.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
p=O/'forward_shoot_close_phases_C.jpg';media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
native=json.loads((O/'native_render_C.json').read_bytes());assert native['source_sha256']==sha(scene) and len(native['frames'])==240
for p in native['frames']:assert sha(O/p['file'])==p['sha256']
contact_names={k:sorted(set(h['name'] for frame in v for h in frame['hits'])) for k,v in a['contacts'].items()}
manifest={'round':'R157C','status':'Complete forward back-slide source preview; author verdict pending','candidate':row['candidate'],'candidate_sha256':sha(scene),'protected_source':row['source'],'protected_source_sha256':row['source_sha256'],'backup':str(dest),'backup_sha256':sha(dest),'valid_frame_range':[691,810],'pose_count':120,'quarter_phase_count':477,'source_reset_sentinel_excluded':True,'numeric_carry_pass':True,'original_preservation':True,'largest_quarter_axis_step_deg':a['largest_sample_axis_step_deg'],'largest_nearest_torso_centerline_gap_m':a['largest_nearest_torso_back_centerline_gap_m'],'strict_contact_pass':a['strict_contact_pass'],'contacts':contact_names,'media':media,'audit_sha256':sha(O/'saved_audit_C.json'),'active_source':False,'installed':False,'free_native_physics':False,'scope':'One complete stationary forward shot. Torso-only back contact, fixed actual RIGHT saddle-side bearing; extra shaft pivots along flank. All original actors and animation records preserved.','remaining':['Author source verdict','Recorded cloth/gear contacts','Other aims/riding/independent clocks/coats/shields/facings/layers/joins/export/runtime/install/live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
(O/'SELF_REVIEW.json').write_text(json.dumps({'scope':'Complete native standing-forward shot, valid120 poses','views_opened':['right','rear','front_quarter'],'full_and_close_40_frame_sheets_opened':True,'phase_sheet_opened':True,'body_horse_lance_crossings':len(a['hard_lance_body_horse_hits']),'quarter_phase_count':477,'numeric_carry_pass':True,'strict_contacts':a['strict_contact_pass'],'author_verdict':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
# Raw live image-path fingerprints/error logs remain locally preserved. Commit
# hashes and portable summaries, not host-personal paths. A fresh builder/audit
# recreates complete raw receipts for the caller's own environment.
private=re.compile(r'Users[\\/]+[A-Za-z]+[\\/]')
excluded=[]
for folder in (old,O):
 for p in list(folder.iterdir()):
  if p.is_file() and p.suffix in ('.json','.txt') and private.search(p.read_text(errors='replace')):
   excluded.append(p.relative_to(R).as_posix())
   if p.suffix=='.json':
    data=json.loads(p.read_bytes());summary={k:v for k,v in data.items() if k!='original_material_fingerprints'};summary['original_material_names']=list(data.get('original_material_fingerprints',{}));summary['raw_receipt_sha256']=sha(p);summary['raw_receipt_local_only']=p.name;summary['original_fingerprint_counts']={k:len(data[k]) for k in ('original_mesh_fingerprints','original_host_fingerprints','original_material_fingerprints','original_action_fingerprints') if k in data};assert not private.search(json.dumps(summary)),'Personal paths outside material snapshot require explicit redaction'
    (p.with_name(p.stem+'_portable.json')).write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
   else:
    t=p.read_text(errors='replace');t=re.sub(r'[A-Za-z]:[\\/]Users[\\/]+[^\\/\r\n]+','<profile>',t);p.with_name(p.stem+'_sanitized.txt').write_text(t,encoding='utf-8')
 for name in ('build_A.json','build_B.json','build_C.json'):
  p=folder/name
  if p.exists() and p.relative_to(R).as_posix() not in excluded:continue
 ignore=folder/'.gitignore';lines=ignore.read_text().splitlines()
 for path in excluded:
  if Path(path).parent.as_posix()==folder.relative_to(R).as_posix() and Path(path).name not in lines:lines.append(Path(path).name)
 ignore.write_text('\n'.join(lines)+'\n',encoding='utf-8')
receipt_archive=backup/'raw-preservation-receipts.zip'
with zipfile.ZipFile(receipt_archive,'w',zipfile.ZIP_DEFLATED) as z:
 for f in excluded:z.write(R/f,f)
(O/'PORTABLE_EVIDENCE.json').write_text(json.dumps({'raw_local_only':excluded,'raw_backup':str(receipt_archive),'raw_backup_sha256':sha(receipt_archive),'reason':'Preserve full original live-path fingerprints locally while committing portable summaries. Native source scenes, scripts, audits and shown media remain the reproducible source evidence.'},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'source_saved':True,'backup_verified':True,'native_media':240,'phases':477,'axis_step_deg':a['largest_sample_axis_step_deg'],'back_gap_m':a['largest_nearest_torso_back_centerline_gap_m'],'contacts':contact_names,'installed':False}))
