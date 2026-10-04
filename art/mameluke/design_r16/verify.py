"""Independent saved-scene scope and corrected-fist verification."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[2];MAIN=R.parent/'shcde-byzantine-mod'
sys.path[:0]=[str(R/'art/tools'),str(H.parent/'design_r15')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());handname=m['hand_object'];ids=set(m['restored_hand_vertices']);weightids=set(m['weights_mask_region_vertices'])
source=Path(m['source']);candidate=Path(m['candidate']);cat=Path(m['cataphract_reference'])
for p,key in [(source,'source_sha256'),(candidate,'candidate_sha256'),(cat,'cataphract_reference_sha256')]:assert sha(p)==m[key]
probe=json.loads((H/'probe.json').read_text());prepared=Path(probe['shield']['prepared']);assert sha(prepared)==probe['shield']['prepared_sha256']
bpy.ops.wm.open_mainfile(filepath=str(prepared));source_shield_geometry=pv.geometry_snapshot()
def weights(ob):return [{ob.vertex_groups[x.group].name:x.weight for x in v.groups} for v in ob.data.vertices]
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update();geo=pv.geometry_snapshot();poses=pv.poses();worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};mat={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};states={o.name:(o.hide_render,o.hide_viewport) for o in bpy.context.scene.objects}
hand=bpy.data.objects[handname];co=[v.co.copy() for v in hand.data.vertices];w=weights(hand);uv=[(l.name,[x.uv[:] for x in l.data]) for l in hand.data.uv_layers];faces=[tuple(x.vertices) for x in hand.data.polygons];rest={b.name:b.matrix_local.copy() for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].data.bones}
retired_local={n:(bpy.data.objects[n].matrix_basis.copy(),bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,bpy.data.objects[n].parent_bone) for n in m['retired_shield_parent_dependency']}
bpy.ops.wm.open_mainfile(filepath=str(cat));ref=bpy.data.objects[handname];refco=[v.co.copy() for v in ref.data.vertices];refw=weights(ref);refposes={b.name:b.matrix_basis.copy() for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones}
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();after=pv.geometry_snapshot();hand=bpy.data.objects[handname];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];afterw=weights(hand)
for n,h in geo.items():
 if n!=handname:assert after[n]==h,n
for i in range(len(co)):
 expected=refco[i] if i in ids else co[i];assert (hand.data.vertices[i].co-expected).length<1e-8,i
 assert afterw[i]==(refw[i] if i in weightids else w[i]),i
assert uv==[(l.name,[x.uv[:] for x in l.data]) for l in hand.data.uv_layers]
assert faces==[tuple(x.vertices) for x in hand.data.polygons]
for n,bones in poses.items():
 for bn,old in bones.items():
  expected=refposes[bn] if n==rig.name and bn in m['allowed_pose_bones'] else Matrix(old)
  assert gk.matrix_error(bpy.data.objects[n].pose.bones[bn].matrix_basis,expected)<1e-6,(n,bn)
for b in rig.data.bones:assert gk.matrix_error(b.matrix_local,rest[b.name])<1e-6,b.name
drift={n:gk.matrix_error(bpy.data.objects[n].matrix_world,x) for n,x in worlds.items() if gk.matrix_error(bpy.data.objects[n].matrix_world,x)>=1e-6}
print('## original world drift',drift,flush=True)
assert set(drift)<=set(m['retired_shield_parent_dependency']),drift
for n,(basis,parent,bone) in retired_local.items():
 o=bpy.data.objects[n];assert gk.matrix_error(o.matrix_basis,basis)<1e-6 and (o.parent.name if o.parent else None)==parent and o.parent_bone==bone,n
for n,x in mat.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==x,n
for n,x in states.items():assert (bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport)==((True,True) if n in m['old_shield_hidden'] else x),n
for n in m['shield_parts']:
 ob=bpy.data.objects[n];assert ob.parent==rig and ob.parent_type=='BONE' and ob.parent_bone=='hand_l';assert not ob.hide_render
 source_name=n[len('Mameluke_Original_Round_'):-len('_R16')];assert after[n]==source_shield_geometry[source_name],n
 for slot in ob.material_slots:
  bs=next(n for n in slot.material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');assert bs.inputs['Alpha'].default_value==1
angle=math.degrees((rig.pose.bones['lowerarm_l'].tail-rig.pose.bones['lowerarm_l'].head).angle(rig.pose.bones['hand_l'].tail-rig.pose.bones['hand_l'].head));assert angle<5
out={'candidate_sha256':m['candidate_sha256'],'other_original_mesh_uv_weights_preserved':len(geo)-1,'original_hand_topology_and_uv_preserved':True,'restored_vertices_equal_cataphract':len(ids),'restored_weights_mask_vertices':len(weightids),'all_other_hand_vertices_weights_exact':True,'source_rig_rest_and_other_poses_preserved':True,'forearm_hand_axis_deg':angle,'original_object_transforms_materials_preserved':True,'source_shield_bound_to_native_hand':True,'coverage':'Saved static candidate scope. Not complete actions or contact-free grip certification; author visual review pending.'}
(H/'verified.json').write_text(json.dumps(out,indent=2));print('## independent reopen checks',out,flush=True)
out['original_object_transforms_materials_preserved']='All unrelated worlds and all original material slots exact; retired shield chain local bases/parents exact'
out['retired_hidden_shield_inherited_world_drift']=drift
out['four_donor_shield_meshes_topology_uv_weights_exact']=True
(H/'verified.json').write_text(json.dumps(out,indent=2))
