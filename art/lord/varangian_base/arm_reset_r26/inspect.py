"""Compare actual failed equipped arm against the untouched Quaternius donor."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);assert sha(source)=='ae491780a446ff7c42036d4e226b63dd3d2e06679306fc8a855e78d49bf49860'
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arm=bpy.data.objects['Male_Peasant_Arms']
def weights(o):
 names={g.index:g.name for g in o.vertex_groups};return [{names[g.group]:g.weight for g in v.groups if g.weight>1e-8} for v in o.data.vertices]
def bone(b):return dict(rest=[list(r) for r in b.bone.matrix_local],pose=[list(r) for r in b.matrix],basis=[list(r) for r in b.matrix_basis],parent=b.parent.name if b.parent else None,rotation_mode=b.rotation_mode,euler=list(b.rotation_euler),constraints=[dict(name=c.name,type=c.type,influence=c.influence,mute=c.mute,min=[getattr(c,'min_'+a,None) for a in 'xyz'],max=[getattr(c,'max_'+a,None) for a in 'xyz']) for c in b.constraints])
names=[n for n in rig.pose.bones.keys() if n.startswith(('upperarm','lowerarm','hand','clavicle','VG_ANAT_ARM','thumb','index','middle','ring','pinky'))]
cur=dict(source=str(source),sha256=sha(source),rig_world=[list(r) for r in rig.matrix_world],arm_world=[list(r) for r in arm.matrix_world],vertices=len(arm.data.vertices),weights=weights(arm),bones={n:bone(rig.pose.bones[n]) for n in names},modifiers=[dict(name=m.name,type=m.type,volume=getattr(m,'use_deform_preserve_volume',None)) for m in arm.modifiers])
existing=set(bpy.data.objects);asset=repo/'art/shared_humanoid/assets/Male_Peasant.gltf';bpy.ops.import_scene.gltf(filepath=str(asset));new=[o for o in bpy.data.objects if o not in existing];donor=next(o for o in new if o.type=='MESH' and o.name.startswith('Male_Peasant_Arms'));drig=next(o for o in new if o.type=='ARMATURE')
orig=dict(asset=str(asset),hashes={p.name:sha(p) for p in [asset,asset.with_suffix('.bin'),asset.parent/'LICENSE_Outfits.txt']},vertices=len(donor.data.vertices),rig_world=[list(r) for r in drig.matrix_world],arm_world=[list(r) for r in donor.matrix_world],weights=weights(donor),bones={n:bone(drig.pose.bones[n]) for n in names if n in drig.pose.bones})
a=np.array([v.co for v in arm.data.vertices]);b=np.array([v.co for v in donor.data.vertices]);comparison=dict(vertices_match=a.shape==b.shape,raw_coordinate_error=float(np.abs(a-b).max()) if a.shape==b.shape else None,weight_changed_vertices=sum(x!=y for x,y in zip(cur['weights'],orig['weights'])),raw_topology_match=[list(p.vertices) for p in arm.data.polygons]==[list(p.vertices) for p in donor.data.polygons],hand_rest_diffs={n:float(np.abs(np.array(cur['bones'][n]['rest'])-np.array(orig['bones'][n]['rest'])).max()) for n in ['upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']})
(out/'inventory.json').write_text(json.dumps(dict(current=cur,donor=orig,comparison=comparison),indent=2));print('## R26 original-donor comparison',json.dumps(comparison),flush=True)
for side in ['l','r']:
 pb=rig.pose.bones;print('## R26 wrist',side,json.dumps({n:cur['bones'][n] for n in ['VG_ANAT_ARM_'+side.upper()+'_End','VG_ANAT_ARM_'+side.upper()+'_EndDriver']}),flush=True)
