"""Unsaved baseline toe-region proof under production lighting."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H/'probe.json').read_text());p=Path(m['source']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));ob=bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2']
parts={a['id']:set(a['vertices']) for a in m['meshes'][ob.name]['parts']};ids=parts[18]|parts[20]|parts[66]|parts[68];selected={i for i in ids if ob.data.vertices[i].co.y<-.035}
mark=bpy.data.materials.new('Review selected toe ends');mark.use_nodes=True;bs=next(n for n in mark.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.8,.002,.002,1);ob.data.materials.append(mark);slot=len(ob.data.materials)-1
count=0
for f in ob.data.polygons:
 if all(i in ids for i in f.vertices) and any(i in selected for i in f.vertices):f.material_index=slot;count+=1
assert len(selected)>20 and count>30
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Boot_Region_Proof');gk.aim_camera(cam,Vector((.405,-.27,.82)),Vector((-1,.65,-.16)).normalized(),.63);out=H/'review';out.mkdir(exist_ok=True);gk.render_png(cam,out/'toe_region_proof.png',(750,750))
(H/'toe_selection.json').write_text(json.dumps({'shoe_and_sole_parts':[18,20,66,68],'eligible_vertices':sorted(ids),'selected_vertices':sorted(selected),'proof_faces':count,'toe_start_source_y':-.035,'forward':'-Y verified against actual ball_l/ball_r rest axes','up':'+Z in source shoe mesh','scope':'Only the forefoot of actual visible BG shoes and soles; heel/ankle/greaves/stirrups excluded.'},indent=2));print('## boot selection',len(selected),count,flush=True)
