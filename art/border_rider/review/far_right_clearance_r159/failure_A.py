"""Preserve self-rejected source and make the actual equipped failure explicit."""
import hashlib,json,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
row=json.loads((O/'build_A.json').read_bytes());a=json.loads((O/'saved_audit_A.json').read_bytes())
hits=[{'frame':p['frame'],**h} for p in a['contacts']['R159_Carried_Lance'] for h in p['hits'] if h['name']=='BR_R89_Display_BR_Bow'];assert len(hits)==40
scene=R/row['candidate'];assert sha(scene)==row['candidate_sha256']==a['source_sha256']
backup=Path('C:/CodexArtBackups/border-rider/far_right_clearance_r159');backup.mkdir(parents=True,exist_ok=True)
dest=backup/scene.name
if not dest.exists():shutil.copy2(scene,dest)
assert sha(dest)==sha(scene)
portable={k:v for k,v in row.items() if k!='original_material_fingerprints'};portable['original_material_names']=list(row['original_material_fingerprints']);portable['raw_receipt_sha256']=sha(O/'build_A.json')
(O/'build_A_portable.json').write_text(json.dumps(portable,indent=2)+'\n')
report={'status':'SELF-REJECTED shooting equipment clearance','source':row['candidate'],'source_sha256':sha(scene),'sample_count':477,'original_actors_preserved':True,'nine_body_horse_guards_pass':True,'bow_crossing_count':len(hits),'bow_crossings':hits,'finding':'Increasing only global rearward slide clears sleeves but puts the rigid shaft across the moving equipped bow. Body-only numeric carry pass is insufficient for shooting clearance.','cause':'The nine-part hard guard excludes the shooting bow; all-visible gear audit exposed it.','correction_plan':'One smooth whole-turn lateral slide in addition to rearward motion; keep saddle-side bearing fixed. Include actual equipped bow in complete saved hard guard. No per-frame selected alternate angles or actor edits.','native_diagnostic':'standing_aim_3_close_A.gif','backup':str(dest),'backup_sha256':sha(dest),'active_source':False,'installed':False}
(O/'FAILURE_A.json').write_text(json.dumps(report,indent=2)+'\n')
print('Preserved A failure:40 actual bow crossings, no promotion.')
