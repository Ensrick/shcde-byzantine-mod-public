"""Preserve failed lateral fitting; use actual paired chest-face normals."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/fit_k';F.mkdir(parents=True,exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'fit_k.py']+[O/n for n in ['fit_k.log','fit_k.err','fit_k_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_LATERAL_FIT_K_NO_SCENE_SAVED','failure':'Forty native0.5mm lateral fitting rounds still leave surface pairs; fixed lateral direction is not a general contact normal.','preserved_input':'failures/build_i/candidate_i.blend','correction':'Same150-vertex/25mm bounds; use actual paired chest-face normals oriented outboard, accumulated only on involved sleeve vertices. Preserve candidateI and unchanged bone/fist/source key payload.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'fit_k.py').read_text().replace('candidate_k.blend','candidate_l.blend').replace('fitting_k.json','fitting_l.json').replace('build_receipt_k.json','build_receipt_l.json')
s=s.replace('return pairs,tris,v','return pairs,tris,v,body').replace('pairs,tris,world=crossings()','pairs,tris,world,body=crossings()')
old="ids=sorted({i for a,z in pairs for i in tris[a]});out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized()"
new="""ids=sorted({i for a,z in pairs for i in tris[a]});out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized();directions={i:Vector() for i in ids}
  for a,z in pairs:
   q=body[z];normal=(world[q[1]]-world[q[0]]).cross(world[q[2]]-world[q[0]]).normalized()
   if normal.dot(out)<0:normal=-normal
   for i in tris[a]:directions[i]+=normal"""
assert old in s;s=s.replace(old,new).replace('native.to_3x3().inverted()@(out*.0005)','native.to_3x3().inverted()@(directions[i].normalized()*.0005)')
s=s.replace(' if not count:break'," print('SURFACE_NORMAL_FIT',iteration,count,len(deltas),flush=True)\n if not count:break")
(H/'fit_l.py').write_text(s)
for a,b in [('check_k','check_l'),('proof_k','proof_l'),('render_k','render_l'),('package_k','package_l'),('encode_k','encode_l')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_k.json','build_receipt_l.json').replace('manifest_k.json','manifest_l.json').replace('proof_k','proof_l').replace('proof_receipt_k','proof_receipt_l').replace('PHASE_VISUAL_K','PHASE_VISUAL_L').replace('frames_k','frames_l').replace('render_receipt_k','render_receipt_l').replace('video_inputs_k','video_inputs_l').replace('_k_bank_','_l_bank_').replace('media_receipt_k','media_receipt_l').replace('_{view}_k.mp4','_{view}_l.mp4').replace('video_receipt_k','video_receipt_l');(H/(b+'.py')).write_text(s)
s=(H/'kinematics.py').read_text().replace('manifest_k.json','manifest_l.json').replace('kinematics_k.json','kinematics_l.json');(H/'kinematics_l.py').write_text(s)
print('FAILED_LATERAL_K_FROZEN_ACTUAL_NORMAL_L_READY')
