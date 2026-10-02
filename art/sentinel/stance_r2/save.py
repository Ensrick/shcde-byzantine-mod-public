import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,carry
report=json.loads((HERE/'standing.json').read_text());contract=json.loads((HERE/'edit_contract.json').read_text());assert c.sha(c.CANDIDATE)==contract['baseline_sha256']
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));source_actions=c.action_digest();geometry={o.name:c.digest(c.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'}
rig=bpy.data.objects[c.RIG];carry.b1.ac.play(rig,bpy.data.actions['Sentinel_Standing_Rest']);bpy.context.scene.frame_set(12)
base={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones};rig.animation_data.action=None
for n,m in report['basis'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
bpy.context.view_layer.update()
assert all(max(abs(rig.pose.bones[n].matrix_basis[a][b]-m[a][b]) for a in range(4) for b in range(4))<2e-6 for n,m in base.items() if n not in report['basis'])
keys={}
for pb in rig.pose.bones:
    path=f'pose.bones["{pb.name}"]'
    for attr,values in [('rotation_quaternion',pb.rotation_quaternion),('location',pb.location),('scale',pb.scale)]:
        for j,v in enumerate(values):keys[(path+'.'+attr,j)]=[1,float(v),2,float(v)]
study=carry.b1.ac.write_keys('Sentinel_Standing_Carry_R2_Study',rig,keys);study.use_fake_user=True
library=HERE/'standing_action.blend';bpy.data.libraries.write(str(library),{study},fake_user=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));assert c.action_digest()==source_actions
with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.actions=['Sentinel_Standing_Carry_R2_Study']
action=dst.actions[0];action.use_fake_user=True;carry.b1.ac.play(bpy.data.objects[c.RIG],action);bpy.context.scene.frame_set(1)
assert all(c.digest(c.mesh_state(bpy.data.objects[n]))==v for n,v in geometry.items())
candidate=HERE/'Sentinel_Standing_Carry_R2.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
manifest={'source':str(c.CANDIDATE),'source_sha256':c.sha(c.CANDIDATE),'candidate':str(candidate),'candidate_sha256':c.sha(candidate),'action':action.name,'source_pose':'Sentinel_Standing_Rest frame 12','changed_bones':list(report['basis']),'reference':report['source_reference'],'anatomy':report['anatomy'],'status':'static standing study pending author review; R1 walk/run rejected; no sprite export or install','scope':'Complete arm and clavicle rotations only. The standing body/head/legs, original fingers and all stored scene geometry/materials/actions are preserved. Two equal keys form a static proof, not a new idle animation.'}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved static standing study',candidate,flush=True)
