"""Read-only saved collar and bounded original-asset preservation audit."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path('C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2');candidate=Path(bpy.data.filepath)
source=Path('C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1/Lord_Cloak_Drape_R16.blend')
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def array_hash(items,field,n,dtype=np.float32):
 a=np.empty(n,dtype=dtype);items.foreach_get(field,a);return hashlib.sha256(a.tobytes()).hexdigest()
def snapshot():
 bpy.context.scene.frame_set(660);bpy.context.view_layer.update();result={};actions={}
 for o in bpy.context.scene.objects:
  if o.type not in ['MESH','ARMATURE']:continue
  item={'world':cp.matrix(o.matrix_world),'hide_render':o.hide_render,'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'materials':[s.material.name if s.material else None for s in o.material_slots]}
  if o.type=='MESH':
   item['raw']=array_hash(o.data.vertices,'co',len(o.data.vertices)*3)
   item['topology']=array_hash(o.data.loops,'vertex_index',len(o.data.loops),np.int32)
   item['weights']=digest([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices])
   item['uv']={u.name:array_hash(u.data,'uv',len(u.data)*2) for u in o.data.uv_layers}
   if not o.hide_render:
    v,t=gk.world_mesh(o);item['display']=hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
  else:
   item['rest']=digest({b.name:cp.matrix(b.matrix_local) for b in o.data.bones})
   item['pose']=digest({b.name:cp.matrix(b.matrix) for b in o.pose.bones})
  result[o.name]=item
 for a in bpy.data.actions:
  actions[a.name]=digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)])
 return result,actions
candidate_assets,candidate_actions=snapshot()
guard=bpy.data.objects['Lord_R17_Neck_and_Upper_Chest_Guard'];v,t=gk.world_mesh(guard);tree=BVHTree.FromPolygons(v,t,all_triangles=True)
assert np.isfinite(v).all()
self_pairs=[(int(a),int(b)) for a,b in tree.overlap(tree) if a<b and not set(t[a])&set(t[b])]
assert not self_pairs,('Self crossing',len(self_pairs))
contacts={}
for name in ['CC0_Head_Only','Varangian_Armour_Throat','Male_Peasant_Body','Varangian_Armour_Torso','Lord_R14_Lamellar_Torso','Lord_R16_Close_Back_Cloak','Lord_Helmet_Cylinder.001','Chest clasp disk','Chest clasp inset','Chest clasp boss']:
 q,f=gk.world_mesh(bpy.data.objects[name]);count=len(tree.overlap(BVHTree.FromPolygons(q,f,all_triangles=True)))
 if count:contacts[name]=count
bpy.ops.wm.open_mainfile(filepath=str(source));source_assets,source_actions=snapshot()
differences=[name for name,s in source_assets.items() if candidate_assets.get(name)!=s]
assert not differences,('Original asset preservation failed',differences)
assert candidate_actions==source_actions,'Original actions changed'
result=dict(status='PROPOSED',source_sha256=cp.sha_file(source),candidate_sha256=cp.sha_file(candidate),reference_frame=660,original_objects_preserved=len(source_assets),original_actions_preserved=len(source_actions),original_displayed_meshes_preserved=sum('display' in x for x in source_assets.values()),collar_self_crossings=len(self_pairs),collar_surface_pairs=contacts,limitations=['Static reference-pose audit only; original geometry/UVs/weights/attachments/actions preserved.','Surface-pair counts include layered joins; not an all-contact or all-animation pass.','Existing collar/cloak/helmet seam contacts require action-specific fit/cloth review before sprites.','No sprites/export/game installation.'])
(out/'saved_audit.json').write_text(json.dumps(result,indent=2));print('## R17 saved audit',json.dumps(result),flush=True)
