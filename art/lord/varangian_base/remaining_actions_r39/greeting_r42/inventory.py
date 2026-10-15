"""Native read-only current-model and human-source anatomy; no scene saved."""
import hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/arm_reset_r26')]
import anim_cookbook as ac
from guard import source_guard
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
case=json.loads((OWN/'CASE.json').read_text(encoding='utf-8'))
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
source=Path(bpy.data.filepath);assert sha(source)==case['source_sha256']
scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text(encoding='utf-8'))
source_guard(arms,bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],reset)
def pose(rig):
 return {p.name:dict(head=list(rig.matrix_world@p.head),tail=list(rig.matrix_world@p.tail),
    matrix=[list(x) for x in p.matrix],basis=[list(x) for x in p.matrix_basis],
    rest=[list(x) for x in rig.data.bones[p.name].matrix_local],parent=p.parent.name if p.parent else None,
    mode=p.rotation_mode,quaternion=list(p.rotation_quaternion),euler=list(p.rotation_euler)) for p in rig.pose.bones}
rigs={rig.name:dict(world=[list(x) for x in rig.matrix_world],bones=pose(rig)) for rig in (body,arms)}
objects={}
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 objects[ob.name]=dict(visible=not(ob.hide_render or ob.hide_viewport or ob.hide_get()),
    bbox_world=[list(ob.matrix_world@__import__('mathutils').Vector(v)) for v in ob.bound_box],
    modifiers=[dict(name=m.name,type=m.type,object=m.object.name if m.type=='ARMATURE' and m.object else None) for m in ob.modifiers],
    parent=ob.parent.name if ob.parent else None,parent_bone=ob.parent_bone,
    vertices=len(ob.data.vertices),materials=[m.name if m else None for m in ob.data.materials])
initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions)
donor_path=REPO/case['human_source'];assert sha(donor_path)==case['human_source_sha256']
scene.render.fps=30;bpy.ops.import_scene.gltf(filepath=str(donor_path))
donor=next(o for o in bpy.data.objects if o not in initial_objects and o.type=='ARMATURE')
action=next(a for a in bpy.data.actions if a not in initial_actions and a.name.startswith(case['donor_clip']))
ac.play(donor,action);f0,f1=map(float,action.frame_range);assert abs(f0)<1e-5 and abs(f1-88)<1e-4
samples={}
for frame in (0,11,22,33,44,55,66,77,88):
 scene.frame_set(frame);bpy.context.view_layer.update();samples[str(frame)]=pose(donor)
result=dict(status='READ_ONLY_NATIVE_CURRENT_SOURCE_AND_HUMAN_DONOR',source_sha256=sha(source),source_guard='PASS original R26',
 source_rigs=rigs,source_meshes=objects,donor=dict(scene=case['human_source'],sha256=sha(donor_path),action=action.name,
    frame_range=[f0,f1],fps=30,world=[list(x) for x in donor.matrix_world],samples=samples),source_saved=False,
 limits='Native read-only anatomy/control inventory. No new action, contact validation, cloth or visual acceptance.')
(out/'INVENTORY.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert sha(source)==case['source_sha256'];print('R42_INVENTORY_COMPLETE',out/'INVENTORY.json',flush=True)
