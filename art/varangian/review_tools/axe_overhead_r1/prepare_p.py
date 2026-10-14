"""Retain failed cluster translation; native per-vertex coordinate search."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/fit_o';F.mkdir(parents=True,exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'fit_o.py']+[O/n for n in ['fit_o.log','fit_o.err','fit_o_worker.json','saved_probe_m.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_WHOLE_TRIANGLE_TRANSLATION','cause':'Translating the entire implicated cluster cannot remove all neighboring pairs. Saved/prekey/native updated matrices agree; four pairs only at35.','correction':'Independent involved-vertex native coordinate search; same source motion/25mm cap, full129-pose final verification.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'fit_o.py').read_text();a=s.index("F=O/'failures/fit_n'");z=s.index("b=json.loads",a);s=s[:a]+s[z:]
a=s.index('directions=');z=s.index('assert len(deltas)<=150',a)
s=s[:a]+'''directions=[Vector(v).normalized() for v in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(-1,-1,0),(-1,1,0),(-1,0,1),(-1,0,-1),(0,-1,1),(0,1,1)]]
score=lambda:sum(contacts(f)[0] for f in [34,34.5,35,35.5,36])
current=score();selected=[]
for iteration in range(8):
 if current==0:break
 snapshot={i:key.data[i].co.copy() for i in ids};choice=None;bestscore=current
 for amount in [.00025,.0005,.001,.002,.003,.004,.006,.008]:
  for i in ids:
   for direction in directions:
    for k in ids:key.data[k].co=snapshot[k]
    key.data[i].co=snapshot[i]+transforms[i]@(direction*amount);ob.data.update();value=score();trace.append({'iteration':iteration,'vertex':i,'amount':amount,'direction':list(direction),'pairs_at_neighbor_phases':value})
    if value<bestscore:choice=(i,key.data[i].co.copy(),amount,direction.copy());bestscore=value
    if value==0:break
   if bestscore==0:break
  if bestscore==0:break
 for k in ids:key.data[k].co=snapshot[k]
 assert choice,('No improving native vertex correction',current)
 i,position,amount,direction=choice;key.data[i].co=position;ob.data.update();current=bestscore;selected.append({'vertex':i,'amount':amount,'direction':list(direction),'remaining_pairs':current});print('NATIVE_VERTEX_CLEARANCE',iteration,current,i,amount,flush=True)
else:raise RuntimeError('Native vertex correction did not converge')
for i in ids:deltas[i]=key.data[i].co-base.data[i].co
'''+s[z:]
s=s.replace('candidate_o.blend','candidate_p.blend').replace('fitting_o.json','fitting_p.json').replace('build_receipt_o.json','build_receipt_p.json').replace("'selected_adjustment_m':best[0],'selected_direction':list(best[1])", "'selected_vertex_corrections':selected").replace("print('NATIVE_LOCAL_O_CLEARED',best[0],list(best[1]),len(deltas),maxdisp,flush=True)","print('NATIVE_LOCAL_P_CLEARED',selected,len(deltas),maxdisp,flush=True)")
(H/'fit_p.py').write_text(s)
for a,b in [('check_o','check_p'),('proof_o','proof_p'),('render_o','render_p'),('package_o','package_p'),('encode_o','encode_p'),('kinematics_o','kinematics_p')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_o.json','build_receipt_p.json').replace('manifest_o.json','manifest_p.json').replace('proof_o','proof_p').replace('proof_receipt_o','proof_receipt_p').replace('PHASE_VISUAL_O','PHASE_VISUAL_P').replace('frames_o','frames_p').replace('render_receipt_o','render_receipt_p').replace('video_inputs_o','video_inputs_p').replace('_o_bank_','_p_bank_').replace('media_receipt_o','media_receipt_p').replace('_{view}_o.mp4','_{view}_p.mp4').replace('video_receipt_o','video_receipt_p').replace('kinematics_o.json','kinematics_p.json');(H/(b+'.py')).write_text(s)
print('FAILED_CLUSTER_O_FROZEN_NATIVE_VERTEX_P_READY')
