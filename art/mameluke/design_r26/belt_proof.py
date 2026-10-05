import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
m=json.loads((H.parent/'design_r25/manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['candidate']);cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R26 waist fitting proof');gk.aim_camera(cam,Vector((0,-.34,1.64)),Vector((-.6,1,-.06)).normalized(),.48);out=H/'review';out.mkdir(exist_ok=True)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o.name.startswith('Mameluke_Original_Round_'):o.hide_render=True
liner=bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'];material=bpy.data.materials.new('Temporary mail liner identification');material.use_nodes=True;nt=material.node_tree;em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(1,.001,.001,1);nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs['Surface']);liner.material_slots[0].link='OBJECT';liner.material_slots[0].material=material;gk.render_png(cam,out/'mail_identification.png',(700,650))
co,tris=gk.world_mesh(liner);record={'liner':liner.name,'evaluated_coordinates':co.tolist(),'source_sha256':m['candidate_sha256'],'proof':'Unsaved red material on actual 24-vertex front mail slit liner; no source edit'}
(H/'liner_probe.json').write_text(json.dumps(record,indent=2));print('## liner proof',json.dumps(record),flush=True)
