from pathlib import Path
import sys,json,importlib.util,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import pose as p
spec=importlib.util.spec_from_file_location('r106_contacts',H/'contacts.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
x=p.open_source();original=json.loads((H/'arm_fit.json').read_text(encoding='utf-8'));base=np.array(original['native_guarded_arm']);scope=c.install_cuff_scope();rows=[];valid=[]
for ex,ez in [(20,12),(18,12),(16,12),(14,12),(12,12),(16,10),(14,10),(12,10),(10,10)]:
 v=base.copy();v[5]=ex;v[6]=ez;p.edit(x,1,0,v);cuff=c.cuff_contacts(scope);saber=c.saber_contacts(x)
 row={'end_deg':[ex,ez],'cuff':cuff,'saber':saber,'hand':list((x['r'].matrix_world@x['r'].pose.bones['hand_r'].matrix).translation),'tip':list(x['w'].matrix_world@x['localtip'])};row['clear']=cuff[c.f.CUFF]['crossings']==0 and all(z['intentional_original_hand_grip'] for z in saber);rows.append(row)
 if row['clear']:valid.append((float(np.linalg.norm(v-base)),v.copy()))
 print('## bounded wrist clearance',json.dumps(row),flush=True)
c.remove_cuff_scope(scope);(H/'wrist_refinement.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');assert valid,'No safe wrist correction, do not promote'
chosen=min(valid,key=lambda z:z[0])[1];record={**original,'native_guarded_arm':chosen.tolist(),'final_correction':'Closest lower wrist deviation retaining zero metal-cuff/full-hand and saber/visible-body surface intersections at neutral phase; complete loop still requires saved/reopen checks.','refinement':'wrist_refinement.json'}
(H/'arm_fit_final.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
