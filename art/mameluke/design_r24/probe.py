import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
src=Path('D:/CodexArt/shcde-mameluke-design/turban_source/source/8a4c73f89cca4961bb954f3d64e4c349.fbx');bpy.ops.import_scene.fbx(filepath=str(src));obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];record=[]
for o in obs:
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];record.append({'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'bounds':[[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]],'materials':[s.material.name if s.material else None for s in o.material_slots]})
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2
for o in obs:
 mat=bpy.data.materials.new('Turban shape inspection');mat.diffuse_color=(.6,.5,.36,1);mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.6,.5,.36,1);o.data.materials.clear();o.data.materials.append(mat)
pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box];lo=Vector([min(p[k] for p in pts) for k in range(3)]);hi=Vector([max(p[k] for p in pts) for k in range(3)]);center=(lo+hi)/2;cam=gk.ensure_camera('Turban donor probe');out=H/'review';out.mkdir(exist_ok=True)
for label,d in [('quarter',(-.6,1,-.5)),('side',(-1,0,-.1)),('top',(0,.1,-1))]:gk.aim_camera(cam,center,Vector(d).normalized(),max(hi-lo)*1.4);gk.render_png(cam,out/f'donor_{label}.png',(600,600))
(H/'donor_probe.json').write_text(json.dumps({'source':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'meshes':record},indent=2));print('## donor probe',json.dumps(record),flush=True)
# Inventory target helmet/head in the unchanged newest candidate.
m=json.loads((H.parent/'design_r23/manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['candidate']);rec=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and any(x in o.name.lower() for x in ['helmet','helm','head','nasal','eagle']):
  pts=[o.matrix_world@Vector(c) for c in o.bound_box];rec.append({'name':o.name,'visible':not o.hide_render,'vertices':len(o.data.vertices),'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'bounds':[[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]]})
frame=json.loads((H.parent/'design_r13/probe.json').read_text())['head_frame']
(H/'target_probe.json').write_text(json.dumps({'objects':rec,'head_matrix':frame,'source_sha256':m['candidate_sha256'],'frame_source':'R13 verified head frame; R23 pose unchanged'},indent=2));print('## target',json.dumps(rec),flush=True)
