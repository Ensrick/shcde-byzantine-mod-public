"""Separate coherent rear-clearance candidate; failed A scene/receipts stay immutable."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent
probe=json.loads((O/'rear_clearance_probe_B.json').read_bytes());trial=next(x for x in probe['trials'] if x['upper_shift_xy_m']==[.08,.08]);assert trial['hard_hits']==0
selection={'4':{'offset_xy_m':[.08,.08],'weight':'sin squared over full valid shot; zero at entry/recovery','probe':'rear_clearance_probe_B.json','probe_sha256':hashlib.sha256((O/'rear_clearance_probe_B.json').read_bytes()).hexdigest(),'scope':'Read-only'+str(probe['sample_count'])+'phase diagnostic clears observed horse plus all10 hard targets; full saved477 verification required.'}}
left=O/'rear_clearance_probe_5_B.json'
if left.exists():
    value=json.loads(left.read_bytes());assert next(t for t in value['trials'] if t['upper_shift_xy_m']==[.08,.08])['hard_hits']==0
    selection['5']={'offset_xy_m':[.08,.08],'weight':'sin squared over full valid shot; zero at entry/recovery','probe':left.name,'probe_sha256':hashlib.sha256(left.read_bytes()).hexdigest(),'scope':'Exact47 original horse crossings reproduced RED; zero10-part hard hits at failed poses plus full-action sentinel poses. Full saved477 required.'}
p=O/'clearance_selections.json'
if p.exists():
    old=json.loads(p.read_bytes());old.update(selection);selection=old
p.write_text(json.dumps(selection,indent=2)+'\n')
text=(O/'native_action.py').read_text();text=text.replace("case=json.loads((O/'inputs.json').read_bytes())['bank'][INDEX];","case=json.loads((O/'inputs.json').read_bytes())['bank'][INDEX];clearance=json.loads((O/'clearance_selections.json').read_bytes())[str(INDEX)];")
old='axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-low[2])/axis[2]);'
new="axis/=np.linalg.norm(axis);upper=bearing+axis*((1.965-bearing[2])/axis[2]);shift=np.r_[clearance['offset_xy_m'],0.]*math.sin(math.pi*(j*.5)/119)**2;axis=upper+shift-bearing;axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-low[2])/axis[2]);"
assert text.count(old)==1;text=text.replace(old,new).replace('_R162A.blend','_R162B.blend').replace("'raw_source_'+str(INDEX)+'.json'","'raw_source_'+str(INDEX)+'_B.json'").replace("'source_'+str(INDEX)+'.json'","'source_'+str(INDEX)+'_B.json'").replace("'audit_'+str(INDEX)+'.json'","'audit_'+str(INDEX)+'_B.json'").replace("'captured_gear_'+str(INDEX)+'.npz'","'captured_gear_'+str(INDEX)+'_B.npz'")
text=text.replace("'actor_preservation':True,'source_review'","'clearance':clearance,'actor_preservation':True,'source_review'")
(O/'native_action_B.py').write_text(text);print('Prepared separate rear B recipe with one smooth8cm/8cm guide displacement.')
