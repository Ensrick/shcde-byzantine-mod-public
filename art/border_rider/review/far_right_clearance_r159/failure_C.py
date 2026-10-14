"""Freeze actual C negative result before the next correction."""
import hashlib,json,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
row=json.loads((O/'build_C.json').read_bytes());a=json.loads((O/'saved_audit_C.json').read_bytes());hits=a['hard_lance_body_horse_hits']
assert len(hits)==4 and all(h['mesh']=='BR_R89_Display_BR_Bow' for h in hits)
scene=R/row['candidate'];assert sha(scene)==row['candidate_sha256']==a['source_sha256']
backup=Path('C:/CodexArtBackups/border-rider/far_right_clearance_r159');backup.mkdir(parents=True,exist_ok=True);dest=backup/scene.name
if not dest.exists():shutil.copy2(scene,dest)
assert sha(dest)==sha(scene)
portable={k:v for k,v in row.items() if k!='original_material_fingerprints'};portable['original_material_names']=list(row['original_material_fingerprints']);portable['raw_receipt_sha256']=sha(O/'build_C.json')
(O/'build_C_portable.json').write_text(json.dumps(portable,indent=2)+'\n')
(O/'FAILURE_C.json').write_text(json.dumps({'status':'SELF-REJECTED saved shooting clearance','candidate':row['candidate'],'candidate_sha256':sha(scene),'sample_count':477,'hard_hits':hits,'numeric_carry_pass':False,'original_actors_preserved':True,'cause':'The125-phase probe missed quarter phases751.25..752.0 between regular751/753. The reopened477-phase audit correctly refused C.','correction':'Increase continuous whole-turn lateral control slightly and run complete477-quarter pre-key AND saved guards, including actual equipped bow. Do not weaken the guard or change actor poses.','backup':str(dest),'backup_sha256':sha(dest),'active_source':False,'installed':False},indent=2)+'\n')
print('Frozen C negative source:4 actual bow contacts; source refused.')
