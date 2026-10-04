"""Inventory a private frozen Cataphract; never resave the donor."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
source=HERE/'_source/cataphract_frozen.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get();out=[]
for o in bpy.context.scene.objects:
 if o.type not in ('MESH','ARMATURE'):continue
 rec={'name':o.name,'type':o.type,'visible':not o.hide_render,'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'matrix':list(map(list,o.matrix_world))}
 if o.type=='MESH':
  ev=o.evaluated_get(dg);mesh=ev.to_mesh();points=[ev.matrix_world@v.co for v in mesh.vertices]
  if points:rec['bounds']=[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]
  ev.to_mesh_clear();rec['vertices']=len(o.data.vertices);rec['faces']=len(o.data.polygons);rec['materials']=[m.name if m else None for m in o.data.materials];rec['modifiers']=[(m.name,m.type,m.show_render) for m in o.modifiers]
  if 'Varangian_Torso' in o.name:
   rec['material_regions']=[{'slot':i,'name':m.name,'faces':sum(p.material_index==i for p in o.data.polygons),'bounds':[[min((o.matrix_world@o.data.vertices[j].co)[k] for p in o.data.polygons if p.material_index==i for j in p.vertices) for k in range(3)],[max((o.matrix_world@o.data.vertices[j].co)[k] for p in o.data.polygons if p.material_index==i for j in p.vertices) for k in range(3)]]} for i,m in enumerate(o.data.materials) if any(p.material_index==i for p in o.data.polygons)]
 else:rec['pose_bones']={b.name:{'head':list(o.matrix_world@b.head),'tail':list(o.matrix_world@b.tail)} for b in o.pose.bones if any(s in b.name.lower() for s in ['head','spine','chest','pelvis','hand','neck'])}
 out.append(rec)
(HERE/'_work/inventory.json').write_text(json.dumps(out,indent=2))
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Baseline');gk.aim_camera(cam,Vector((0,0,1.55)),Vector((-.8,.65,-.35)).normalized(),2.8)
gk.render_png(cam,HERE/'review/baseline.png',(700,800))
print('## inventoried',len(out),'objects',flush=True)
