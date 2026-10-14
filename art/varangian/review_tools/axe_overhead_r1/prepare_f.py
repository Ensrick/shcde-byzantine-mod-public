"""Keep failed E; separate body strength from continuous arm path and clear sleeve."""
import shutil,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/build_e';F.mkdir(parents=True,exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'build_e.py',H/'shape_probe_e.py']+[O/n for n in ['candidate_e.blend','prekey_e.json','build_receipt_e.json','build_e.log','build_e.err','build_e_worker.json','shape_probe_e.json','shape_probe_e.log','shape_probe_e.err','shape_probe_e_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_E_PRESERVED','causes':['Body strength factor also attenuated arm targets after windup, causing target discontinuity at26.','Insufficient outboard elbow clearance for actual mixed garment surface, despite bone clearance.','Actual original R4 key tests show disabling existing fitting worsens source/recovery contact; no blind key removal.'],'correction':'Keep same frozen E profile; separate body weight from arm target weight. Keep clavicle/neck/head source-local; whole-body hip/spine drive. Dynamic outboard elbow margin derived from actual garment, original fist/wrist/mesh untouched.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'build_e.py').read_text().replace('candidate_e.blend','candidate_f.blend').replace('prekey_e.json','prekey_f.json').replace('build_receipt_e.json','build_receipt_f.json').replace('overhead R1 E','overhead R1 F')
s=s.replace("body_names=['pelvis','spine_01','spine_02','spine_03','clavicle_r','neck_01','Head']","body_names=['pelvis','spine_01','spine_02']")
s=s.replace('weight=enter*leave*.65','weight=enter*leave').replace('Quaternion().slerp(dq,weight)','Quaternion().slerp(dq,weight*.45)')
s=s.replace('5000*max(0.,.065-outward)','5000*max(0.,(.0835+.045*smooth(t/10)*(1-smooth((t-48)/16)))-outward)')
(H/'build_f.py').write_text(s)
for a,b in [('check_e','check_f'),('proof_e','proof_f')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_e.json','build_receipt_f.json').replace('prekey_e.json','prekey_f.json').replace('manifest_e.json','manifest_f.json').replace("proof_e'","proof_f'").replace('proof_receipt_e.json','proof_receipt_f.json');(H/(b+'.py')).write_text(s)
print('FAILED_E_PRESERVED_CONTINUOUS_F_READY')
