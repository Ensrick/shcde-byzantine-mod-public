"""Reload new variants; protect current rig and review blue-team masks/art."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/hoplite_teardrop_r38';sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk,render_sprites as rs
rec=json.loads((OUT/'manifest.json').read_text());source=R/rec['source'];assert c.sha(source)==rec['source_sha256']
art=json.loads((OUT/'artwork_receipt.json').read_text())
assert all(c.sha(R/p)==h for p,h in art['sources'].items())
def surface_geometry(ob):
 return c.digest({'co':[list(v.co) for v in ob.data.vertices],'polygons':[(list(p.vertices),p.material_index) for p in ob.data.polygons],'weights':[[[g.group,g.weight] for g in v.groups] for v in ob.data.vertices],'normals':[list(n.vector) for n in ob.data.corner_normals]})
bpy.ops.wm.open_mainfile(filepath=str(source));exclude={'Cataphract_Variant_Board','Cataphract_Variant_Paint'}
active_uv={n:bpy.data.objects[n].data.uv_layers.active.name for n in exclude}
geometry={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in exclude};states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o.name not in exclude};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};mats={m.name:c.material_hash(m) for m in bpy.data.materials};checks=[];blue_views=[]
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
for v in rec['variants']:
 path=R/v['candidate'];assert c.sha(path)==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
 assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in geometry.items())
 assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
 assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
 assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items() if n in bpy.data.materials)
 assert all(surface_geometry(bpy.data.objects[n])==h for n,h in v['board_paint_geometry_hashes'].items())
 for name,layers in v['old_uv_hashes'].items():
  assert all(c.digest([list(d.uv) for d in bpy.data.objects[name].data.uv_layers[u].data])==h for u,h in layers.items())
  assert bpy.data.objects[name].data.uv_layers.active.name==active_uv[name],('Original active UV changed',name,bpy.data.objects[name].data.uv_layers.active.name,active_uv[name])
 paint=bpy.data.objects['Cataphract_Variant_Paint'];board=bpy.data.objects['Cataphract_Variant_Board']
 if v['pattern']!='plain':
  mat=paint.material_slots[0].material;assert not mat.get('team_colour') and mat.get('team_mask_preserve_alpha');assert any(n.type=='BSDF_TRANSPARENT' for n in mat.node_tree.nodes)
  im=mat.node_tree.nodes['R38_Fixed_Hoplite_Artwork'].image;assert hashlib.sha256(im.packed_file.data).hexdigest()==c.sha(OUT/'artwork'/(v['pattern']+'.png'))
 checks.append({'pattern':v['pattern'],'rider_horse_rig_equipment_exact':True,'original_materials_and_uv_layers_exact':True,'fixed_alpha_paint_and_packed_art_checked':v['pattern']!='plain'})
 for o in bpy.context.scene.objects:
  if o.type=='MESH' and o not in [board,paint]:o.hide_render=True
 for slot in board.material_slots:
  m=slot.material
  if m and m.get('team_colour'):m.node_tree.nodes['tint'].inputs[7].default_value=(*(.56*(.24+.76*t)**2.2 for t in (.109,.29,.80)),1)
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R38_Blue_Proof');center=bpy.data.objects['Cataphract_Shield'].matrix_world@Vector((.4332,-.0063,.11275342));gk.aim_camera(cam,center,(-.94,.34,-.08),1.53)
 image=OUT/(v['pattern']+'_blue.png');gk.render_png(cam,image,(480,640));blue_views.append({'pattern':v['pattern'],'path':str(image.relative_to(R)),'sha256':c.sha(image)});print('## blue proof',v['pattern'],flush=True)
(OUT/'verified.json').write_text(json.dumps({'checks':checks,'blue_views':blue_views,'scope':'Static saved source preservation, alpha-mask shader wiring and packed artwork. Not complete-action or game acceptance.'},indent=2))
