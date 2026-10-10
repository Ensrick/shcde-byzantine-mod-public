import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'))
import gear_kit as gk
out=Path('C:/CodexArtBackups/lord-varangian/idle_cloak_r18/inventory');out.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(660);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R16_Close_Back_Cloak'];ad=rig.animation_data
edges={}
for p in cape.data.polygons:
 for a,b in p.edge_keys:edges[tuple(sorted((a,b)))]=edges.get(tuple(sorted((a,b))),0)+1
v,t=gk.world_mesh(cape)
info=dict(source=bpy.data.filepath,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),timeline=[s.frame_start,s.frame_end],fps=s.render.fps,rig_action=ad.action.name if ad and ad.action else None,rig_action_range=list(ad.action.frame_range) if ad and ad.action else None,cape_vertices=len(cape.data.vertices),cape_faces=len(cape.data.polygons),cape_parent=[cape.parent.name if cape.parent else None,cape.parent_bone],modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in cape.modifiers],visible_bounds=[v.min(axis=0).tolist(),v.max(axis=0).tolist()],boundary_edges=sum(c==1 for c in edges.values()),objects=[o.name for o in s.objects if o.type=='MESH' and not o.hide_render])
info['bone_locations']={b.name:list(rig.matrix_world@b.head) for b in rig.pose.bones if b.name in ['spine_03','neck_01','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r']}
(out/'inventory.json').write_text(json.dumps(info,indent=2));print('## R18 inventory',json.dumps(info),flush=True)
