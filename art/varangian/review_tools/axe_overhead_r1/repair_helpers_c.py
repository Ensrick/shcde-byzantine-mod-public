"""Preserve failed test harness, repair stale RNA handle and bank extension."""
import json,hashlib,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/helper_c';F.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'prepare_c.py',H/'guard_saved_c.py']+[O/n for n in ['guard_saved_c.blend','guard_saved_c.log','guard_saved_c.err','guard_saved_c_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'failures':['Evidence annotation used png glob; actual original banks are jpg. Failed B had already been preserved.','Saved regression attempted to read rig.name from invalid old Blender RNA after reopening scene; no motion candidate authored.'],'files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'guard_saved_c.py').read_text().replace("rig=bpy.data.objects[rig.name]","rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']").replace("guard_saved_c.blend","guard_saved_d.blend").replace("guard_saved_c.json","guard_saved_d.json")
(H/'guard_saved_d.py').write_text(s)
b=json.loads((H/'REFERENCE_INPUTS_B.json').read_text());sheets=sorted((O/'human_reference_c').glob('*.jpg'));assert len(sheets)==12
(H/'REFERENCE_B_VISUAL.json').write_text(json.dumps({'state':'COMPLETE_ORIGINAL_HUMAN_FRAME_BANKS_INSPECTED','source':b['source'],'source_sha256':b['source_sha256'],'opened_banks':{p.relative_to(R).as_posix():sha(p) for p in sheets},'coverage':'All49 original native frames front/right/quarter in12 original-pixel banks opened before compaction.','observations':['Descending cross-body strike with braced legs, torso/shoulder drive and complete recovery.'],'limits':['Stylized unarmed source; qualitative timing/body reference, not exact equipped overhead axe donor.']},indent=2)+'\n')
# New full candidate uses actual inventoried donor poses, not reconstructed FK.
s=(H/'build_b.py').read_text().replace('migrate_b as migrate','migrate_c as migrate').replace("candidate_b.blend","candidate_c.blend").replace("ATTACK_PROFILE.json","ATTACK_PROFILE_C.json").replace('arm.validate(rig,profile,g)','migrate.validate(rig,profile,g)').replace("prekey_b.json","prekey_c.json").replace("build_receipt_b.json","build_receipt_c.json").replace('overhead R1 B','overhead R1 C')
a=s.index(' # Original same-rest FK');b=s.index('\n return out,pose',a)
s=s[:a]+''' pose={}
 for n in donor[a]['pose']:
  la,qa,sa=Matrix(donor[a]['pose'][n]).decompose();lb,qb,sb=Matrix(donor[b]['pose'][n]).decompose();qb.make_compatible(qa);pose[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))'''+s[b:]
s=s.replace('800*(m[\'HandDriver\'][:3,3]-wrist),15*(m[\'weapon\'][:3,2]-axis),3*(u-upper),100*max(0.,.035-outward)', '300*(m[\'HandDriver\'][:3,3]-wrist),30*(m[\'weapon\'][:3,2]-axis),3*(u-upper),5000*max(0.,.055-outward)')
# Independent seed branch at each frame avoids the previous inaccessible pole.
s=s.replace('fitted,cost=model.fit(residual,armstart,100)', '''solutions=[model.fit(residual,seed,100) for seed in [armstart,initial,np.array([1.6,-.5,0.,math.radians(55),0.])]]
  fitted,cost=min(solutions,key=lambda z:z[1])''')
(H/'build_c.py').write_text(s)
print('HELPERS_C_PRESERVED_AND_REPAIRED')
