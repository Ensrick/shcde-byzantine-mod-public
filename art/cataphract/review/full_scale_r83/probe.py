from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
p=R/'art/cataphract/review/shield_elbow_r81/_work/Cataphract_Shield_Elbow_R81_Static.blend'
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
bones={b.name:{'head':list(b.head_local),'tail':list(b.tail_local),'pose_head':list(rig.pose.bones[b.name].head),'pose_tail':list(rig.pose.bones[b.name].tail)} for b in rig.data.bones if not any(s in b.name for s in ['index','middle','ring','pinky','thumb'])}
objects={}
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 if any(s in o.name for s in ['Helmet','Helm','Mail','Plume','Glov','Male_Peasant']):
  vv=[o.matrix_world@v.co for v in o.data.vertices];v,t=gk.world_mesh(o)
  objects[o.name]={'visible':not o.hide_render,'parent':getattr(o.parent,'name',None),'parent_bone':o.parent_bone,'raw_bounds':[[min(x[i] for x in vv) for i in range(3)],[max(x[i] for x in vv) for i in range(3)]],'world_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()],'modifiers':[(m.name,m.type) for m in o.modifiers],'groups':[g.name for g in o.vertex_groups]}
(H/'anatomy_probe.json').write_text(json.dumps({'bones':bones,'objects':objects},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'bones':bones,'objects':objects}),flush=True)
