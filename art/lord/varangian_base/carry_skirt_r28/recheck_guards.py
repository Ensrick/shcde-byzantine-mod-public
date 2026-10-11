"""Check additional native lock/order sealing added after the full geometry audit."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(Path(__file__).parent),str(repo/'art/lord/varangian_base/arm_reset_r26')]
from clavicle_guard import check_clavicles
from guard import source_guard
p=Path(bpy.data.filepath);s=bpy.context.scene;rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
for f in np.arange(240,360.01,.5):
 s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();result=check_clavicles(rig,profile)
s.frame_set(240);bpy.context.view_layer.update();source_guard(rig,arm,reset)
tests=[]
def reject(label,change,restore):
 change()
 try:
  check_clavicles(rig,profile);raise RuntimeError('Unsafe edit passed: '+label)
 except AssertionError:tests.append(dict(probe=label,rejected=True))
 finally:restore()
 check_clavicles(rig,profile)
q=rig.pose.bones['Lord_R28_Clavicle_l'];old=tuple(q.lock_rotation)
reject('Unlock forbidden clavicle axis',lambda:setattr(q,'lock_rotation',(False,False,True)),lambda:setattr(q,'lock_rotation',old))
c=q.constraints['R28 sealed clavicle protraction'];old=c.euler_order
reject('Change sealed Euler order',lambda:setattr(c,'euler_order','ZYX'),lambda:setattr(c,'euler_order',old))
(out/'recheck.json').write_text(json.dumps(dict(candidate=str(p),candidate_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),native_checks=241,clavicle_guard=result,rejection_tests=tests,guard_recipe_sha256=hashlib.sha256((Path(__file__).parent/'clavicle_guard.py').read_bytes()).hexdigest(),scope='Additional native axis locks/Euler order sealing; full geometry/source preservation evidence remains audit_v3.'),indent=2))
print('## R28 additional guard seal PASS',flush=True)
