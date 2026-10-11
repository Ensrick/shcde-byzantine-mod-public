"""Read-only complete head/neck posture audit against original CC0 sources."""
from pathlib import Path
import bpy,json,numpy as np,math,hashlib
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text())
sources={'r92':S['scene'],'r89':S['assembly']['source_scene'],'shared':str(R/'art/shared_humanoid/shared_humanoid.blend'),'original_cc0':str(R/'art/shared_humanoid/assets/Superhero_Male_FullBody.gltf')}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def arr(m):return np.array(m).tolist()
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();ids=sorted({i for p in m.polygons for i in p.vertices});v=np.array([o.matrix_world@m.vertices[i].co for i in ids]);e.to_mesh_clear();return dict(used=len(ids),bounds=[v.min(0).tolist(),v.max(0).tolist()],centroid=v.mean(0).tolist(),matrix=arr(o.matrix_world),groups=[x.name for x in o.vertex_groups],modifiers=[dict(name=x.name,type=x.type,vertex_group=getattr(x,'vertex_group',None),armature=getattr(getattr(x,'object',None),'name',None)) for x in o.modifiers])
rows={}
for key,p in sources.items():
 if key=='original_cc0':
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=p)
 else:bpy.ops.wm.open_mainfile(filepath=p)
 s=bpy.context.scene
 if key in ['r89','r92']:s.frame_set(1)
 bpy.context.view_layer.update();r=bpy.data.objects.get('Mameluke_R92_Cataphract_Assembly_Rig' if key=='r92' else 'Shared_Humanoid_CC0_Rig') or next(o for o in s.objects if o.type=='ARMATURE')
 bones={}
 for n in ['pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r']:
  b=r.pose.bones[n];d=(r.matrix_world.to_3x3()@(b.tail-b.head)).normalized();bones[n]=dict(world_head=list(r.matrix_world@b.head),world_tail=list(r.matrix_world@b.tail),up_axis=list(d),sagittal_forward_degrees=math.degrees(math.atan2(-d.y,d.z)),length=b.length,rest=arr(b.bone.matrix_local),basis=arr(b.matrix_basis),world=arr(r.matrix_world@b.matrix),parent=b.parent.name if b.parent else None)
 meshes={o.name:mesh(o) for o in s.objects if o.type=='MESH' and (o.name in ['CC0_Head_Only','CC0_Eyes','Male_Peasant_Body','Mameluke_R88_Cataphract_R83_Full_Original_Torso'] or key=='original_cc0')}
 rows[key]=dict(path=p,sha256=sha(p),frame=s.frame_current,rig=r.name,rig_world=arr(r.matrix_world),bones=bones,meshes=meshes)
 print('## audit',key,json.dumps({n:{k:x[k] for k in ['world_head','world_tail','sagittal_forward_degrees','length']} for n,x in bones.items()}),flush=True)
(H/'source_audit.json').write_text(json.dumps(rows,indent=2))
